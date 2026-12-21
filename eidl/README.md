# EiDL-Übungsplattform: Korpus und Werkzeuge

Aufgabenkorpus und Werkzeuge für die interaktive Übungsplattform zur Vorlesung
„Einführung in Deep Learning“ (`code.konradvoelkel.com`, Futurecoder-Fork, Pyodide).

Gerechnet wird mit PyTorch: im Browser mit dem WebAssembly-Rad `torch-2.13.0+pyodide314.0.2.r7`
von mmtftr/pyodide-pytorch (festgenagelt in `scripts/fetch_pyodide_packages.sh`), lokal mit dem
CPU-Rad aus `pyproject.toml`. Die Prüfung, die zählt, ist `pyodide/test_core_tar.mjs`:
jede Musterlösung in Pyodide mit dem Rad, das die Studierenden bekommen.

| Datei | Inhalt |
|---|---|
| `eidl_corpus/` | Der Korpus als Python: je Aufgabe Metadaten, NumPy-Referenz, PyTorch-Musterlösung, Texte |
| `eidl_corpus/quellen.py` | Inventar der Quellaufgaben (Blätter 0–5, Skript-Übungen, Notebooks) → Coding-Steps |
| `test_korpus.py` | Rechnet jede Musterlösung (oder fremde Lösungen) mit PyTorch gegen ihren Grader |
| `make_katalog.py` | Erzeugt eine Übersichtstabelle aller Aufgaben aus dem Korpus und `ergebnisse/torch_referenz.json` (lokal, nicht im Repository) |
| `patch_korpus.py` | Schreibt Textänderungen aus `?mod=1` in die Korpusquellen (mit Diff, Abgleich und Nachmessen) |
| `pyodide/test_core_tar.mjs` | Prüft das gebaute `python_core`-Tar in Pyodide (jeder Step mit Musterlösung) |
| `e2e/` | Testserver mit COOP/COEP und Playwright-Proben der gebauten App |
| `grader_proben/` | Messungen zu Grader, Sicherheit, Moderation und Lieferkette ([`grader_proben/README.md`](grader_proben/README.md)) |
| `ergebnisse/` | Log und JSON des letzten Laufs von `test_korpus.py` |

## Ausführen

Aus dem Repo-Wurzelverzeichnis, mit dem venv, das `scripts/eidl_build.sh` anlegt (dort liegt auch
das lokale PyTorch):

```bash
.venv/bin/python eidl/test_korpus.py                                   # alle Musterlösungen
.venv/bin/python eidl/test_korpus.py --json eidl/ergebnisse/torch_referenz.json > eidl/ergebnisse/torch_referenz.log
.venv/bin/python eidl/make_katalog.py ZIEL.md                          # Übersichtstabelle, lokal

# Fremde Lösungen (ORDNER/<id>.py) statt der Musterlösungen:
.venv/bin/python eidl/test_korpus.py --loesungen ORDNER

# Die Aufgaben als Buch (Markdown, HTML; mit --pdf auch PDF über Playwright/NODE_PATH) nach eidl/aufgabenbuch/:
.venv/bin/python scripts/aufgabenbuch.py --pdf

# Im echten Pyodide (WASM) unter Node, nach dem Build:
node eidl/pyodide/test_core_tar.mjs
```

## Neue Aufgabe anlegen

```python
T(id="1.17", welt=W, titel="…", quelle="Blatt 6, Aufgabe 2", lernziel="…", ops=["…"], signatur="x: (n,) -> y: (n,)",
  skript="Kapitel 5 „Tensoren“, Abschnitt „…“",       # wird zum Link ins Skript
  aufgabe="Die Frage, zwei bis vier Sätze, Anrede Sie.",
  vorlage="# was fehlt\ny = ...\nprint(y)",             # steht im Editor; jede Lücke ist `...`
  hinweise=["Ein Denkanstoß.", "Fast die Lösung: `y = torch.tanh(x)`."],
  aufloesung="Was man daraus mitnimmt, mit den gerechneten Zahlen.",
  setup=lambda r: dict(x=r.normal(size=5)),          # deterministische Eingaben (NumPy), liegen als Tensor bereit
  ref=lambda d: dict(y=np.tanh(d["x"])),               # Erwartung, unabhängig in NumPy
  torch="# was fehlt\ny = torch.tanh(x)\nprint(y)",      # Musterlösung: das Gerüst mit gefüllten Lücken
  hinweiskette=True)

`scripts/pruefe_aufgabentexte.py` prüft danach unter anderem, dass das Gerüst scheitert und die
Musterlösung besteht.
```
