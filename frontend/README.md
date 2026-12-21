# frontend

Das React-Frontend von [futurecoder](https://github.com/alexmojaki/futurecoder) (MIT, © 2020 Alex
Hall). Der Upstream setzt es mit Create React App auf und passt es über craco an; **hier baut es
seit dem 18.11.2026 Vite** (`vite.config.js`, Begründung in
Abhängigkeitsabbau, Stufe B). Diese Datei enthielt die
Standardvorlage von Create React App; sie steht beim
[Upstream](https://github.com/alexmojaki/futurecoder/blob/main/frontend/README.md) und in der
Historie.

**`npm start` allein genügt hier nicht.** Der Entwicklungsserver braucht Dateien, die erst der
Python-Teil erzeugt (`chapters.json`, `pages.json`, `python_core.tar`, die Übersetzung), und
Pyodide muss unter `public/pyodide/` liegen. Der Weg ist `scripts/eidl_build.sh` im
Wurzelverzeichnis; einen gebauten Baum sieht man am besten so an:

```bash
EIDL_CSP="$(cat deploy/csp.txt)" python3 eidl/e2e/serve.py 8765 dist     # → http://127.0.0.1:8765/course/
```

Was hier von uns ist (Einzelheiten in [`../README.md`](../README.md#was-wo-liegt)):

| Datei | Änderung |
|---|---|
| `src/Worker.js` | Pyodide aus dem eigenen Bündel statt vom CDN; `PARALLEL=0`, `DEV=PYTHON`; entzieht `caches`, `indexedDB`, `Worker`, `SharedWorker`, bevor Studierendencode läuft |
| `src/service-worker.js` | liefert aus einem Cache nur aus, was aus dem Netz kam (Herkunft am `type`, nicht an den Kopfzeilen) |
| `src/languages.js` | kein stiller Rückfall auf die Firebase-Konfiguration von futurecoder.io mehr; das Modul wirft, wenn Firebase an ist und die Konfiguration fehlt |
| `src/eidl/Moderation.js` | die Ansicht `?mod=1` für Korrekturen am Aufgabentext ohne Build |
| `src/App.js`, `src/book/store.js`, `src/TableOfContents.js`, `src/css/main.scss` | Oberfläche: Banner der Vorschau, Navigation, EiDL-Farben |
| `public/` | Logo, Favicons, `manifest.json`, `index.html` |

Die drei ersten Zeilen haben je eine Probe, die fehlschlägt, wenn man sie zurückdreht:
`eidl/e2e/precache.js`, `eidl/e2e/kein_firebase.js`, `eidl/grader_proben/firebase_aus.py`.
