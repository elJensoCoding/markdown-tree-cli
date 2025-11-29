# markdown-tree-cli

Ein interaktives, Typer-basiertes CLI-Tool, das die Struktur eines Ordners als **Markdown-Baum** generiert.  
Ideal zur Projektdokumentation, für READMEs oder zur Übersicht nach Refactorings.

Der Fokus liegt auf:
- intuitiver **interaktiver Nutzung**
- sauberem, übersichtlichem **Markdown-Baum**  
- optionaler **.gitignore-Filterung**
- optionaler **Git-basierten Sichtbarkeit** (`git ls-files`)
- flexiblen eigenen **Glob-Excludes**

---

## 🚀 Features

- **Interaktive CLI** (kein komplizierter Parameterkram)
- **Ordner enden mit `/`**, Root steht oben
- Ausgabe als **Markdown-Codeblock**
- Drei Filter-Modi:
  - `none` → nur eigene Excludes
  - `gitignore` → `.gitignore` im Projektroot wird beachtet
  - `git` → echte Git-Sicht (`git ls-files --exclude-standard`)
- eigene Glob-Excludes beliebig oft definierbar
- optional Ausgabe in Datei
- kompatibel mit Windows, macOS & Linux

---

## 📦 Installation (lokal als Entwicklungswerkzeug)

In ein beliebiges Projekt klonen oder kopieren:

```bash
python -m venv venv
venv\Scripts\activate     # Windows
# source venv/bin/activate  # Linux/Mac

pip install -e .
```

Danach steht der Befehl zur Verfügung:

```bash
markdown-tree
```

---

## 🧭 Nutzung

Start einfach das Tool:

```bash
markdown-tree
```

Dann wirst du interaktiv durch folgende Schritte geführt:

1. **Root-Folder**  
   → Standard: `.`

2. **Filter-Modus**
   ```
   none      : nur eigene Glob-Excludes
   gitignore : .gitignore im Root auswerten
   git       : Git-Sicht (git ls-files --exclude-standard)
   ```

3. **Glob-Excludes definieren**  
   (z. B. `*.log`, `*.pyc`, `dist`, `*/node_modules/*`)

4. **Ausgabedatei**  
   (leer lassen → Ausgabe im Terminal)

---

## 📄 Beispiel-Ablauf

```
Root-Folder [.]: .
Filter-Modus:
  - none
  - gitignore
  - git
Mode [none]: git
✔ Git-Filter aktiv – 128 nicht ignorierte Dateien berücksichtigt.
Ein weiteres Glob-Pattern zum Ausschließen hinzufügen? [y/N]: y
Glob-Pattern (z.B. '*.pyc' oder '*/node_modules/*'): *.log
➕ Pattern hinzugefügt: *.log
Ein weiteres Glob-Pattern zum Ausschließen hinzufügen? [y/N]: n
Output-Datei (leer lassen für Ausgabe im Terminal) []:
```

### Ausgabe:

```markdown
mein-projekt/
├── src/
│   ├── app.py
│   └── utils/
│       └── helper.py
└── README.md
```

---

## 🧠 Filter-Modi im Detail

### **Mode: `none`**
- Es werden **alle Dateien/Ordner** angezeigt
- ... außer denen, die du über Glob-Exclude ausschließt

---

### **Mode: `gitignore`**
- `.gitignore` im gewählten Root-Ordner wird berücksichtigt
- `pathspec` mit `gitwildmatch` → entspricht Git-Verhalten
- ideal, wenn du oft ein „dokumentationsfreundliches“ Listing willst

---

### **Mode: `git`**
Verwendet:

```
git ls-files --cached --others --exclude-standard
```

Das bedeutet:
- es erscheinen **nur Dateien, die Git nicht ignoriert**
- ignorierte Ordner (z. B. `venv/`, `.cache/`, `node_modules/`) verschwinden komplett
- `.git/` erscheint nie
- perfekte Sicht für README-Bäume in Repos

---

## 📝 Beispieldefinition eigener Patterns

Glob-Excludes funktionieren wie `fnmatch`:

| Pattern                     | Effekt                                  |
|----------------------------|-------------------------------------------|
| `*.pyc`                    | alle `.pyc` Dateien ausblenden            |
| `__pycache__`              | Ordner mit genau diesem Namen ausblenden  |
| `*/node_modules/*`         | alle Node-Modules egal wo                 |
| `dist`                     | oberste `dist/`-Ordner                    |
| `*.log`                    | Logfiles ausblenden                       |

---

## ✔️ Tipps

- Für Doku-Strukturen in Repos ist **Mode `git`** meist die beste Wahl.  
- Für technische Blicke auf alles außer Build-Müll: **`gitignore`**.  
- Für vollständige Bäume (z. B. Code-Reviews oder Diagnosen): **`none`**.

---

## 📚 Lizenz

MIT (frei nutz- und anpassbar)
