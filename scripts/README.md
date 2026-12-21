# Skripte

Alles aus dem Wurzelverzeichnis des Repos aufrufen (`scripts/eidl_build.sh`, nicht `./eidl_build.sh`).

## Was hier benutzt wird

| Skript | Aufgabe |
|---|---|
| **`eidl_build.sh`** | der Build. Installiert mit `uv`, generiert, testet, baut das Frontend, prüft jede Aufgabe in echtem Pyodide und stellt `dist/` zusammen. `SKIP_TESTS=1` lässt pytest und den Pyodide-Lauf weg. `EIDL_LANG=en` baut dieselbe Software englisch |
| `pruefe_firebase.py` | zwei Seiten. **Vor dem Build:** bricht ab, wenn Firebase nicht aus ist, wenn der stille Rückfall in `languages.js` zurückkommt, wenn eine Workflow-Datei an dieser Prüfung vorbei baut, wenn die drei Aliasse aus `vite.config.js` fehlen oder nicht an `if (umgebung.REACT_APP_DISABLE_FIREBASE) {` davor hängen (bis zum 18.11.2026: `craco.config.js` und `process.env`), wenn `firebase_aus.js` einen benutzten `firebase.<name>` nicht bereitstellt oder wenn `HeaderLoginInfo.jsx` nicht mehr mit `if (disableLogin) return null;` abbricht. Löst die Umgebung so auf, wie der Build es tut (Shell schlägt `.env`-Datei — bei CRA über `process.env`, bei Vite über `loadEnv`). **Nach dem Build** (`pruefe_firebase.py frontend/course`): kein Modul aus sieben gesperrten Paketpfaden und keine von neun SDK-Spuren im Bundle. Seit dem 17.11.2026 (§N) auf beiden Seiten zusätzlich die **Kennungen** fremder Firebase-Projekte — zehn Muster (Schlüssel, Messkennung, App-Kennung, fünf Hostarten und die zwei Projektnamen selbst), gesucht in den Codezeilen des Quelltexts und in **jeder ausgelieferten Textdatei**, ausgewählt über die Endung und nicht über den Dateinamen: `.js`, `.mjs`, `.map`, `.json`, `.html`, `.css`, `.txt`. Dass hier bis zum Abend des 17.11. nur `main.*.js` und die Karte daneben standen, war die Lücke, durch die `service-worker.js` zwei Deploys lang den Vorschau-Host des Upstreams getragen hat (§N.1). Dazu: keine der vier Firebase-Hosting-Dateien des Upstreams im Repo |
| `pruefe_sentry.py` | prüft den Ersatz für Sentry: vor dem Build, dass jedes benutzte `Sentry.<name>` in `frontend/src/sentry_aus.jsx` exportiert ist und dass `vite.config.js` den Namen umleitet; nach dem Build (`pruefe_sentry.py frontend/course`), dass im Bundle kein Modul aus `@sentry/` und kein `sentry.io` mehr steht; dazu, dass `sentry_sdk` (seit dem 21.12.2026 keine Abhängigkeit mehr) weder in `core_imports.txt` noch im Tar liegt |
| `pruefe_tar_reproduzierbar.py` | prüft Eintrag für Eintrag, dass im `python_core.tar` kein Zeitstempel und kein Besitzer des Bauenden steht und keine PAX-Zusatzkopfzeile mit `mtime` — zweimal im Build, am generierten Tar und am Tar im gebauten Baum (16.11.2026, §H des Abhängigkeitsplans) |
| **`pruefe_buendel.py`** | liest die Quelltextkarte des gebauten Bündels, sperrt vier Muster (`react-beautiful-dnd`, `axios`, den `lodash`-Index, den Ikonen-Index) und druckt die **Aufstellung nach Paketen** — die Messung, die §C und §O ausgelöst hat. Die Sperrliste trotz entfernter Pakete, weil `lodash` eine Abhängigkeit bleibt (die Einzelimporte kommen daraus) und sein 533-kB-Index ohne die Umleitung still zurückkäme. Läuft zweimal im Build (17.11.2026, §O) |
| **`pruefe_baum.py`** | zählt den Auslieferungsbaum gegen eine **Erlaubnisliste** ab (17.11.2026, §O): 17 Zeilen, jede mit einem Grund, und was nicht darauf steht, bricht den Build. Entstanden an einem Befund, den keine andere Prüfung finden konnte — unter `course/birdseye/` lagen 47 Dateien mit 2 025 020 Byte (jQuery, jstree, Bootstrap, highlight.js, Underscore, zwei Webfont-Familien), keine davon in `LIZENZEN.txt`, für einen Knopf, der fest aus ist. Läuft zweimal im Build, am gebauten Frontend und am fertigen `dist/` |
| **`pruefe_tar_namen.py`** | die Gegenrichtung zum Tar-Filter (17.11.2026, §D): `pygments` und `markdown` laden einen Teil ihrer Module über einen **Namen** (`get_style_by_name("monokai")`, `extensions=["markdown.extensions.tables"]`), und von diesen Verzeichnissen liegt nur im Tar, was gebraucht wird. Dieses Skript liest die nachgeschlagenen Namen aus den Python-Dateien **im Tar** — auch aus `snoop` und `stack_data`, die `pygments_style="monokai"` als Vorgabe tragen — und bricht ab, wenn eines der Module fehlt. Läuft zweimal im Build, am generierten und am ausgelieferten Tar. Zwei Gegenproben am Tag seiner Entstehung rot (ein eingesetzter Stil, eine eingesetzte Erweiterung) |
| `erzeuge_lizenzen.py` | sammelt die Lizenz-Volltexte der ausgelieferten Python-Pakete nach `dist/LIZENZEN.txt`, dazu die Hinweisdateien des JavaScript-Bündels. Die Paketliste liest es aus dem **ausgelieferten** Tar und ordnet jedes Oberverzeichnis über `RECORD`/`top_level.txt` einer Verteilung zu. Bringt ein Paket keinen Text mit, bricht es ab und verlangt eine Entscheidung in `deploy/lizenztexte/` — Volltext von Hand (mit Herkunft im Kopf) oder begründete Ausnahme. Deckt auch die Python-Laufzeit unter `dist/course/pyodide/` ab: jede Datei dort trägt ihren Text selbst (die Archive werden dafür aufgemacht) oder wird von einer `# deckt:`-Zeile genannt |
| `pruefe_lizenzen.py` | die Zusage dazu, nach dem Build am ausgelieferten Baum: jedes fremde Paket aus dem Tar hat seinen Volltext zeichengenau in `dist/LIZENZEN.txt`, der Text trägt ein Lizenz-Erkennungsmerkmal, kein Abschnitt gehört zu einem anderen Build, und Startseite wie Impressum verlinken die Datei. Dasselbe für jede Datei unter `dist/course/pyodide/` — eine neu ausgelieferte Datei ohne zuständigen Text bricht ab, und eine `# deckt:`-Angabe, die nichts mehr trifft, ebenso. Läuft gegen das wirklich Ausgelieferte, nicht gegen eine Aufzählung (16.11.2026, §I) |
| `fetch_pyodide_packages.sh` | holt Pyodide und die Pakete nach `frontend/public/pyodide/`, Fassung und sha256 aus `frontend/node_modules/pyodide`. Deshalb muss `npm ci` vorher gelaufen sein |
| `generate_eidl_felder.py` | `eidl_felder.json`: Felder je Aufgabe für die Moderationsansicht `?mod=1` |
| `generate_static_files.py` | vom Upstream, von uns geändert: baut `python_core.tar` (der Ordner `core` plus Bibliotheken) und die JSON-Dateien für das Frontend. `FIX_CORE_IMPORTS=1` schreibt `core_imports.txt` neu — ohne das bricht es ab, wenn sich der Satz an Python-Abhängigkeiten geändert hat. `eidl_build.sh` setzt die Variable, schaltet den Riegel damit aus und holt ihn hinterher mit einem `diff` auf die gesicherte Datei zurück (16.11.2026) |

## Was vom Upstream liegt und hier nicht läuft

`generate_steps.py` ist ein Hilfsmittel des Upstream zum Schreiben von Kursinhalten und hier unbenutzt.

**Am 21.12.2026 gelöscht**, mit dem Umstieg auf uv: `build.sh`, `install_deps.sh`, `generate.sh` und
`ci_test.sh`. Alle vier riefen poetry auf und liefen hier nicht.

**Am 17.11.2026 gelöscht:** `deploy.sh` und `deploy_preview.sh`. Beide lieferten mit
`firebase --project futurecoder-io` in das Hosting-Projekt des Upstreams aus, `deploy.sh`
zusätzlich mit `git push origin HEAD --tags`. In dieser Tabelle stand bis dahin, sie lieferten
„per rsync" aus — das tut [`../deploy/deploy.sh`](../deploy/deploy.sh), ein anderes Skript in einem
anderen Verzeichnis. Die beiden Namen so zu verwechseln war der schlechteste Teil des Befunds:
die Dokumentation erklärte einen geladenen Auslieferungsweg in ein fremdes Projekt zu unserem
eigenen. Unsere Auslieferung ist dieses Skript —
**`DRY_RUN` wirkt dort, sobald es gesetzt ist**, auch `DRY_RUN=0`. `pruefe_firebase.py` bricht ab,
wenn eines der beiden Skripte zurückkommt (§N des Abhängigkeitsplans).

## Umgebungsvariablen

Die, die hier etwas tun:

- `FUTURECODER_LANGUAGE` / `REACT_APP_LANGUAGE` — die Sprache. `eidl_build.sh` setzt beide aus
  `EIDL_LANG` (Vorgabe `de`). Dass die Shell-Variable die `.env`-Datei schlägt, ist der Grund für
  `pruefe_firebase.py`.
- `REACT_APP_DISABLE_FIREBASE=1` — steht in `frontend/.env.production` und muss stehen bleiben.
- `REACT_APP_PRECACHE=1` — der Service Worker legt die Programmdateien im Browser ab, damit die
  Seite offline startet. Setzt `eidl_build.sh`; dass Studierendencode den Precache nicht
  überschreiben kann, prüft `eidl/e2e/precache.js` („Precache-Vergiftung“, Sicherheitsprüfung).
- `FIX_CORE_IMPORTS=1` — siehe `generate_static_files.py` oben.
- `FIX_TESTS=1` — schreibt `tests/golden_files/$FUTURECODER_LANGUAGE/test_transcript.json` neu.
  Danach den Diff ansehen, nicht blind übernehmen.
- `SKIP_TESTS`, `EIDL_LANG`, `DRY_RUN` — siehe Tabelle oben.
- `EIDL_CSP` — nur für `eidl/e2e/serve.py`: liefert die Testseite mit der CSP der Produktion aus.

Die, die der Upstream kennt und die hier nichts tun oder nichts dürfen: `REACT_APP_SENTRY_DSN`
(keine Fehlerberichte nach außen — gesetzt würde `vite.config.js` wieder das echte `@sentry/react` bauen, aber das Paket ist seit dem 17.11.2026 aus `package.json`, also löst der Name nicht mehr auf
ein; ohne die Variable kommt es aus `frontend/src/sentry_aus.jsx`, seit Stufe C des
Abhängigkeitsabbaus), `REACT_APP_DISABLE_LOGIN` (es gibt keinen Login),
`REACT_APP_FIREBASE_STAGING` und `REACT_APP_USE_FIREBASE_EMULATORS` (beide brechen den Build ab),
`FUTURECODER_LANGUAGES` (galt für `generate.sh` des Upstream).
