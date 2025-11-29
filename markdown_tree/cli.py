from __future__ import annotations

import fnmatch
import subprocess
from pathlib import Path
from typing import List, Optional, Set

import pathspec
import typer


def load_gitignore_spec(root: Path) -> Optional[pathspec.PathSpec]:
    """Lädt die .gitignore im angegebenen Root-Ordner (falls vorhanden)."""
    gitignore_file = root / ".gitignore"
    if not gitignore_file.is_file():
        return None

    lines = gitignore_file.read_text(encoding="utf-8").splitlines()
    # gitwildmatch entspricht dem Verhalten von .gitignore
    return pathspec.PathSpec.from_lines("gitwildmatch", lines)


def collect_git_allowed_paths(root: Path) -> Optional[Set[Path]]:
    """
    Nutzt `git ls-files --cached --others --exclude-standard`, um alle
    nicht-ignorierten Dateien zu bekommen (tracked + untracked, aber nicht ignoriert).
    """
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None

    allowed: Set[Path] = set()
    for line in result.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        allowed.add((root / line).resolve())
    return allowed


def fmt_name(path: Path) -> str:
    """Formatiert Dateinamen; Ordner enden mit '/'."""
    return path.name + "/" if path.is_dir() else path.name


def is_excluded(
    path: Path,
    patterns: List[str],
    gitignore_spec: Optional[pathspec.PathSpec],
    root: Path,
    git_allowed: Optional[Set[Path]],
) -> bool:
    """
    Entscheidet, ob ein Pfad ausgeschlossen werden soll – basierend auf:
    - git_allowed (Git-Modus)
    - .gitignore (gitignore-Modus)
    - eigenen Glob-Patterns
    """
    # 1) Git-Modus: nur Dateien/Ordner zulassen, die in git_allowed liegen
    if git_allowed is not None:
        if path.is_file():
            if path.resolve() not in git_allowed:
                return True
        else:
            # Directory: nur anzeigen, wenn irgendein erlaubter Pfad darunter liegt
            has_child = any(
                p == path.resolve() or p.is_relative_to(path.resolve())
                for p in git_allowed
            )
            if not has_child:
                return True

    # 2) Glob-Patterns
    if any(
        fnmatch.fnmatch(path.name, p) or fnmatch.fnmatch(str(path), p)
        for p in patterns
    ):
        return True

    # 3) .gitignore-PathSpec (nur im "gitignore"-Modus gesetzt)
    if gitignore_spec is not None:
        try:
            rel = path.relative_to(root)
        except ValueError:
            return False
        rel_str = rel.as_posix()
        # kleine Hilfe: für Ordner auch mit trailing Slash testen
        candidates = [rel_str, rel_str + "/"] if path.is_dir() else [rel_str]
        return any(gitignore_spec.match_file(c) for c in candidates)

    return False


def build_tree(
    path: Path,
    prefix: str,
    excludes: List[str],
    gitignore_spec: Optional[pathspec.PathSpec],
    root: Path,
    git_allowed: Optional[Set[Path]],
) -> str:
    lines: List[str] = []
    entries = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))

    for i, entry in enumerate(entries):
        if is_excluded(entry, excludes, gitignore_spec, root, git_allowed):
            continue

        connector = "├── " if i < len(entries) - 1 else "└── "
        lines.append(f"{prefix}{connector}{fmt_name(entry)}")

        if entry.is_dir():
            next_prefix = prefix + ("│   " if i < len(entries) - 1 else "    ")
            subtree = build_tree(
                entry,
                next_prefix,
                excludes,
                gitignore_spec,
                root,
                git_allowed,
            )
            if subtree:
                lines.append(subtree)

    return "\n".join(lines)


def main() -> None:
    """Interaktiver Einstieg – wird von Typer aufgerufen."""

    # 1) Root-Folder
    path_str = typer.prompt("Root-Folder", default=".")
    root = Path(path_str).expanduser().resolve()

    if not root.is_dir():
        typer.echo(f"❌ Pfad ist kein Ordner: {root}")
        raise typer.Exit(code=1)

    # 2) Filter-Modus wählen
    typer.echo("Filter-Modus:")
    typer.echo("  - none      : nur eigene Glob-Excludes")
    typer.echo("  - gitignore : .gitignore im Root auswerten")
    typer.echo("  - git       : Git-Filter (git ls-files --exclude-standard)")
    mode = typer.prompt("Mode", default="none").strip().lower()

    if mode not in {"none", "gitignore", "git"}:
        typer.echo("❌ Ungültiger Mode. Erlaubt: none, gitignore, git")
        raise typer.Exit(code=1)

    gitignore_spec: Optional[pathspec.PathSpec] = None
    git_allowed: Optional[Set[Path]] = None

    if mode == "gitignore":
        gitignore_spec = load_gitignore_spec(root)
        if gitignore_spec is None:
            typer.echo("ℹ️ Keine .gitignore im Root gefunden – es werden nur eigene Excludes verwendet.")

    if mode == "git":
        git_allowed = collect_git_allowed_paths(root)
        if git_allowed is None:
            typer.echo("⚠️ Git-Filter konnte nicht ermittelt werden (kein Git-Repo oder git nicht verfügbar).")
            typer.echo("   Es wird ohne Git-Filter weitergemacht.")
        else:
            typer.echo(f"✔ Git-Filter aktiv – {len(git_allowed)} nicht ignorierte Dateien berücksichtigt.")

    # 3) Exclude-Patterns sammeln
    excludes: List[str] = []
    while typer.confirm("Ein weiteres Glob-Pattern zum Ausschließen hinzufügen?", default=False):
        pattern = typer.prompt("Glob-Pattern (z.B. '*.pyc' oder '*/node_modules/*')")
        pattern = pattern.strip()
        if pattern:
            excludes.append(pattern)
            typer.echo(f"➕ Pattern hinzugefügt: {pattern}")
        else:
            typer.echo("⚠️ Leeres Pattern ignoriert.")

    # 4) Optionale Ausgabedatei
    output_path_str = typer.prompt(
        "Output-Datei (leer lassen für Ausgabe im Terminal)",
        default="",
    ).strip()

    # 5) Baum bauen
    tree_str = root.name + "/\n" + build_tree(
        root,
        prefix="",
        excludes=excludes,
        gitignore_spec=gitignore_spec,
        root=root,
        git_allowed=git_allowed,
    )
    md_block = f"```markdown\n{tree_str}\n```"

    # 6) Ausgabe
    if output_path_str:
        out_path = Path(output_path_str).expanduser().resolve()
        out_path.write_text(md_block, encoding="utf-8")
        typer.echo(f"✔ Baum in Datei geschrieben: {out_path}")
    else:
        typer.echo(md_block)


def cli() -> None:
    """Entry-Point für den Console-Script-Eintrag."""
    typer.run(main)


if __name__ == "__main__":
    cli()
