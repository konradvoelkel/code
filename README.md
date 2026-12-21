# EiDL interaktiv

Interaktive Programmieraufgaben zur Vorlesung **„Einführung in Deep Learning"** (Konrad Völkel,
HHU Düsseldorf): 115 Aufgaben in elf Kapiteln, im Browser, ohne Server, ohne Konto, ohne Anmeldung.
Live unter **[code.konradvoelkel.com](https://code.konradvoelkel.com)** — derzeit als Vorschau
(`noindex`, Banner, `robots.txt` sperrt alles), solange `STAGING=1` in `deploy/site.env` steht.

Studierende schreiben PyTorch, und es rechnet PyTorch: das WebAssembly-Rad 2.13 von
[pyodide-pytorch](https://github.com/mmtftr/pyodide-pytorch) in [Pyodide](https://pyodide.org/)
(CPython als WebAssembly), festgenagelt in `scripts/fetch_pyodide_packages.sh`. Die Lernumgebung selbst ist
[futurecoder](https://github.com/alexmojaki/futurecoder) von Alex Hall — siehe
[Herkunft](#herkunft-futurecoder).

## Loslegen

Voraussetzungen: `uv`, Python 3.14, Node ≥ 22.17 mit npm, beim **Bauen** Netz zu PyPI, npm, GitHub
und `cdn.jsdelivr.net`. Die ausgelieferte Seite lädt zur Laufzeit nichts von dort.

```bash
git clone https://github.com/konradvoelkel/code && cd code
scripts/eidl_build.sh          # ~15 min: generieren, pytest, Frontend, alle Aufgaben in echtem Pyodide
```

Erwartet im Log: `pruefe_firebase: Firebase ist aus …`, `pruefe_sentry: 8 benutzte
Sentry-Namen …`, `vite v7 building for production`,
`488 passed`, `116/116 bestanden`
(Stand 27.11.2026), dazu
`pruefe_tar_namen: 8 nachgeschlagene Module …` vor und nach dem Frontend-Build, nach
dem Frontend-Build noch einmal `pruefe_firebase:` und `pruefe_sentry:`, diesmal mit dem Zusatz
`im Bundle kein Modul aus …`, am Ende `dist/ fertig`. `pruefe_sentry:` endet in jedem Lauf mit
`kein sentry_sdk im Python-Teil`. Lokal ansehen, mit den
Kopfzeilen der Produktion:

```bash
EIDL_CSP="$(cat deploy/csp.txt)" python3 eidl/e2e/serve.py 8765 dist     # → http://127.0.0.1:8765/eidl/
```

Die Python-Abhängigkeiten verwaltet [uv](https://docs.astral.sh/uv/): `pyproject.toml` nennt sie,
`uv.lock` hält die Fassungen mit sha256-Summen, und der Build installiert mit `uv sync --locked`.
Eine Fassung heben: `uv lock -P NAME`. Welche Browser unterstützt werden: [`AGENTS.md`](AGENTS.md). Ausliefern:
[`deploy/deploy.sh`](deploy/deploy.sh). Mitarbeiten:
[`how_to_contribute.md`](how_to_contribute.md).

## Was wo liegt

**Unser:**

| Pfad | Inhalt |
|---|---|
| [`eidl/`](eidl/README.md) | Aufgabenkorpus, Berichte, Proben, Browser-Tests. Das Herz des Projekts |
| `core/chapters/c00…c11_*.py` | die elf Welten plus Einführung: Aufgabentexte, Musterlösungen, Prüfungen |
| `core/eidl_steps.py` | die Aufgabentypen (`ref`-Orakel gegen NumPy, eigene `check`-Prüfungen) |
| `deploy/` | `deploy.sh` (rsync), `csp.txt`, Impressum und Datenschutz |
| `scripts/eidl_build.sh` | der Build, der wirklich benutzt wird |
| `pyproject.toml`, `uv.lock` | Abhängigkeiten mit sha256-Summen |
| `scripts/pruefe_firebase.py` | bricht den Build ab, wenn Firebase nicht aus ist — seit dem 16.11.2026 auch, wenn das SDK wieder im Bundle liegt, und seit dem 17.11.2026, wenn eine Kennung eines fremden Firebase-Projekts im Quelltext oder in **irgendeiner ausgelieferten Textdatei** steht: zehn Muster über alle `.js`, `.map`, `.json`, `.html`, `.css` und `.txt` des Ausgabebaums, Quelltextkarten und `service-worker.js` eingeschlossen. Dass vorher nur `main.*.js` gelesen wurde, war genau die Lücke (§N.1) |
| `frontend/src/firebase_aus.js`, `frontend/src/firebaseui_aus.jsx` | Firebase und die Anmeldeflächen gar nicht mitliefern: `vite.config.js` leitet `firebase/app`, `firebase/auth` und `react-firebaseui/StyledFirebaseAuth` darauf um. 178 Module und 466 kB weniger. Seit dem 17.11.2026 sind **beide Pakete auch aus `package.json`** (`react-firebaseui` in §M, `firebase` danach): ein Build mit eingeschaltetem Firebase löst seitdem nicht mehr auf, statt von einer Prüfung verboten zu werden — 75 Pakete weniger im Lock, acht npm-Befunde weniger, am Ausgelieferten kein Byte anders |
| `frontend/src/collapsible_aus.jsx`, `frontend/src/toggle_aus.jsx` | die letzten zwei Sperren gegen React 19 (18.11.2026, §Q): `react-collapsible` (unberührt seit 2022) und `react-toggle` (seit 2023) erklären `react` nur bis 18. Ersatz sind zwei eigene Komponenten mit **nachgebautem** Markup — `css/main.scss` hängt an `.card__trigger` und `&.is-open` —, dazu 45 Zeilen eigenes CSS statt der 141 des Pakets. Seitdem läuft React 19.3.1 |
| `frontend/src/dnd_aus.jsx`, `frontend/src/axios_klein.js`, `frontend/src/lodash_klein.js` | drei weitere Umleitungen, nach demselben Muster und aus demselben Grund (17.11.2026, §O): `react-beautiful-dnd` (235 kB für eine Aufgabenform, die kein Schritt benutzt — zugleich eine der drei Sperren gegen React 19), `axios` (191 kB für einen GET auf die eigene Herkunft; zwei der drei Aufrufstellen sind toter Code) und der `lodash`-Index (533 kB für elf Funktionen). Zusammen mit den Einzelimporten der Ikonen: **44 % weniger Quelltext im Bündel**, gzip von 366 921 auf 304 346 Byte |
| `scripts/pruefe_sentry.py`, `frontend/src/sentry_aus.jsx` | Sentry ohne DSN gar nicht mitliefern: ein Ersatzmodul mit denselben Namen, und eine Prüfung vor und nach dem Build. `sentry_sdk` auf der Python-Seite ist seit dem 21.12.2026 keine Abhängigkeit mehr, und die Prüfung hält es aus dem `python_core.tar` heraus; `eidl/e2e/interner_fehler.js` löst einen internen Fehler absichtlich aus, weil genau dieser Weg einmal daran hing |
| `scripts/generate_eidl_felder.py` | Felder je Aufgabe für die Moderationsansicht (`?mod=1`) |
| `translations/ui_de.json`, `translations/build_locale.py` | deutsche Oberfläche, ohne Eingriff in den Quelltext |
| `frontend/src/eidl/`, `eidl/logo/` | Moderationsansicht, Logo und Favicons |

**Vom Upstream, von uns geändert** (20 Dateien): `core/checker.py`, `core/text.py`,
`scripts/generate_static_files.py`, `frontend/src/Worker.js`, `frontend/src/service-worker.js`,
`frontend/src/languages.js`, `App.js`, `book/store.js`, `TableOfContents.js`, `css/main.scss`,
`vite.config.js` (bis zum 18.11.2026 `craco.config.js`), `index.html`, `manifest.json`, die Icons, `english_terms.json`,
`core_imports.txt`, `.gitignore`, `pyproject.toml` (inzwischen für uv; `poetry.lock` ist durch `uv.lock` ersetzt), diese README.

**Vom Upstream, unbenutzt im Baum:** `homepage/` (1,9 MB, die Startseite von futurecoder.io — unsere
kommt aus `deploy/texte/`), `images/` und `videos/` (Bilder des Upstream-README),
`database.rules.json` (Firebase ist aus, siehe unten),
`translations/locales/` für acht weitere Sprachen, `frontend/README.md` (Create-React-App-Vorlage).
Das bleibt absichtlich liegen: es ist MIT-lizenziert, stört nicht, und ein Vergleich mit dem Upstream
wird dadurch nicht schwerer. Gelöscht sind nur die Dinge, die aktiv schaden würden — die zwölf
englischen Kapitel (`c01_the_shell.py` … `c12_dictionaries.py`), weil sonst der Kurs zwei Inhalte
hätte, `.github/` (siehe unten) und seit dem 17.11.2026 die Auslieferung des Upstreams nach
Firebase Hosting: `firebase.json` und `.firebaserc` (darin `futurecoder-io` als Vorgabeprojekt und
`dist` als Inhalt) sowie `scripts/deploy.sh` und `scripts/deploy_preview.sh`, die dasselbe Projekt
selbst nennen und die beiden Dateien gar nicht brauchen. Ein `firebase deploy` in diesem
Verzeichnis hätte unsere Seite in das Hosting-Projekt des Upstreams geschoben; `deploy.sh` hätte
außerdem Release-Tags gepusht. Von den Firebase-Dateien bleibt nur `database.rules.json` liegen —
die nennt kein Projekt, sondern beschreibt Zugriffsregeln, die dieser Fork nicht benutzt. Unsere
Auslieferung ist `deploy/deploy.sh` (rsync) und das Ansible-Depot.

## Herkunft: futurecoder

Dieses Repo beruht auf **[futurecoder](https://github.com/alexmojaki/futurecoder)** von Alex Hall,
eingespielt am 10.11.2026 beim Stand
[`def491c`](https://github.com/alexmojaki/futurecoder/commit/def491c) (16.03.2026), mit
**vollständiger Historie**: `git log` enthält alle Commits des Upstream und seiner Beitragenden.
Unser Anteil darüber: 153 Dateien, +29 608/−50 341 Zeilen.

GitHub-technisch ist dies **kein Fork** (`gh repo view` sagt `isFork: false`, `parent: null`), es
gibt also auch kein `upstream`-Remote. Wer mit dem Upstream zusammenführen will, legt es selbst an:

```bash
git remote add upstream https://github.com/alexmojaki/futurecoder
git fetch upstream
```

Dabei kommen sechs Dinge von selbst zurück, die hier mit Absicht anders sind — jedes hat eine
Prüfung, die den Build abbricht, statt eines guten Vorsatzes:

1. **Der stille Firebase-Rückfall** in `frontend/src/languages.js`: jede Sprache ohne eigene
   Konfiguration erbte die von futurecoder.io und hätte Studierende anonym dort angemeldet.
   `scripts/pruefe_firebase.py` bricht ab, wenn diese Zeile wieder dasteht.
2. **Die Kennungen der fremden Firebase-Projekte** in derselben Datei und die
   Staging-Konfiguration in `frontend/src/book/store.js`: acht Web-API-Schlüssel, sieben
   Google-Analytics-Kennungen, 16 Nennungen fremder Hosts und zweimal vier Nennungen der
   Projektnamen selbst, ohne SDK untätig und trotzdem ausgeliefert. Am 17.11.2026 gelöscht;
   `pruefe_firebase.py` sucht sie im Quelltext und in jeder ausgelieferten Textdatei.
3. **Die Hosts des Upstreams in den Caching-Regeln** (`frontend/src/service-worker.js`): sechs
   Bedingungen für zwei CDNs, die Vorschau-Kanäle des Upstream-Hostings und dessen Domain, keine
   davon erreichbar — und von keiner Prüfung gelesen, weil die nur `main.*.js` kannte. Am
   17.11.2026 auf die eigene Herkunft zusammengezogen (§N.1); zwei der Bedingungen waren
   außerdem falsch gebaut (`endsWith` auf dem Hostnamen, `includes('localhost')`).
4. **Die Auslieferung nach Firebase Hosting** (`firebase.json`, `.firebaserc`,
   `scripts/deploy.sh`, `scripts/deploy_preview.sh`): siehe oben — sie hätte in ein fremdes
   Projekt ausgeliefert. `pruefe_firebase.py` bricht ab, wenn eine der vier Dateien wieder im
   Repo liegt.
5. **Der Upstream-CI** in `.github/workflows/workflow.yml`: er baut mit
   `REACT_APP_FIREBASE_STAGING=1` und deployt nach Firebase Hosting. Am 15.11.2026 gelöscht;
   `pruefe_firebase.py` meldet jede Workflow-Datei, die so etwas tut.
6. **Die Fähigkeiten im Pyodide-Worker** (`frontend/src/Worker.js`): Studierendencode kommt über
   `js.eval` an `caches` und könnte den Precache der Seite überschreiben.
   `eidl/e2e/precache.js` misst das im Browser.

Firebase ist in dieser Auslieferung vollständig aus (`REACT_APP_DISABLE_FIREBASE=1`): kein Konto,
keine anonyme Anmeldung, kein Fortschritt auf fremden Servern. Der Fortschritt liegt lokal im
Browser. Gemessen hat das die Sicherheitsprüfung vom 15.11.2026; `eidl/e2e/kein_firebase.js` prüft
es bei jedem Lauf.

**Beitragen nach oben?** Derzeit nichts Sinnvolles: fast alles hier ist entweder EiDL-spezifisch
(Korpus, PyTorch im Worker, deutsche Oberfläche) oder eine Entscheidung, die für futurecoder.io falsch wäre
(Firebase aus, kein CDN, eigener Build). Was grundsätzlich taugliche Kandidaten wären, steht in
[`how_to_contribute.md`](how_to_contribute.md#was-nach-oben-gehen-könnte).

## Lizenzen

Vier Schichten, die auseinandergehalten werden müssen:

| Was | Lizenz |
|---|---|
| **Software des Upstream** (alles, was von futurecoder stammt) | MIT, © 2020 Alex Hall — [`LICENSE.txt`](LICENSE.txt), unverändert |
| **Unsere Änderungen und Ergänzungen am Code** | MIT, © 2026 Konrad Völkel — dieselbe Lizenz, damit die Datei­grenze keine Lizenzgrenze ist |
| **Aufgabentexte, Musterlösungen, Hinweise, der Korpus** | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.de), © 2026 Konrad Völkel — abgeleitet aus dem Skript „Einführung in Deep Learning", das unter derselben Lizenz steht; [`eidl/eidl_corpus/LICENSE.md`](eidl/eidl_corpus/LICENSE.md) |
| **Fremde Software, die mit ausgeliefert wird** | siehe Tabelle unten |

Die dritte Zeile ist der unangenehme Fall: in `core/chapters/c*.py` und `eidl/eidl_corpus/` stehen
Text und Code in **derselben Datei**. Gemeint ist: die Aufgabentexte, Hinweise und erklärenden
Abschnitte sind CC BY-SA 4.0, das Gerüst drumherum (Klassen, Prüffunktionen, Hilfsmittel) ist MIT.
Wer die Aufgaben weiterverwendet, nennt Konrad Völkel und gibt sie unter derselben Lizenz weiter;
wer nur die Software nimmt, ist bei MIT.

Mit der Seite ausgeliefert wird fremde Software:

| Bestandteil | Lizenz | Wo im Baum |
|---|---|---|
| [Pyodide](https://pyodide.org/) 314.0.8 (CPython 3.14.2 als WASM) | MPL 2.0 | `dist/eidl/pyodide/` |
| CPython-Standardbibliothek darin | PSF | `python_stdlib.zip` |
| [PyTorch](https://pytorch.org/) 2.13.0, gebaut von [pyodide-pytorch](https://github.com/mmtftr/pyodide-pytorch) | BSD-3-Clause | Rad in `dist/eidl/pyodide/` |
| [NumPy](https://numpy.org/) 2.4.6, SymPy 1.14.0 (BSD-3-Clause), mpmath 1.4.1 (BSD-3-Clause), typing-extensions 4.15.0 (PSF) | BSD-3-Clause bzw. wie angegeben | Räder in `dist/eidl/pyodide/` |
| birdseye, snoop, executing, pure_eval, stack_data, cheap_repr, littleutils, pyflakes, astcheck, python_runner, friendly-traceback | MIT | in `python_core.tar` |
| **asttokens 3.0.0** | **Apache 2.0** | in `python_core.tar` |
| Pygments 2.21.0 (BSD-2-Clause), Markdown 3.11.3 (BSD-3-Clause) | BSD | in `python_core.tar` |
| BetterErrorMessages 0.4 ([DidYouMean-Python](https://github.com/SylvainDe/DidYouMean-Python)) | MIT laut Projekt; das Paket selbst nennt im `METADATA` keine Lizenz | in `python_core.tar` |
| React 19, Redux, Ace, Comlink, Workbox und die übrigen npm-Pakete | überwiegend MIT, einige BSD/ISC | gebündelt; die Hinweise extrahiert webpack nach `dist/eidl/static/js/main.*.js.LICENSE.txt` |
| [Space Grotesk](https://github.com/floriankarsten/space-grotesk) (Anzeigeschrift, nur Überschriften) | OFL 1.1 | `dist/eidl/schrift/` |
| Iris-Datensatz (Aufgaben in Welt 4 und 8) | CC BY 4.0, UCI Machine Learning Repository | im Korpus |

Die Zeilen sind am 15.11.2026 aus den `dist-info`-Metadaten der Build-venv abgelesen, nicht
abgeschrieben: `asttokens` steht unter **Apache 2.0** und nicht, wie man beim Rest der Familie um
`executing` herum vermutet, unter MIT. `sentry-sdk` stand hier bis zum 16.11.2026 mit in der
MIT-Zeile; seit Stufe G des Abhängigkeitsabbaus liegt es nicht mehr im Tar, seit dem 21.12.2026
ist es auch keine Abhängigkeit mehr.

Welche Pakete wirklich ins Tar wandern, steht in `core/core_imports.txt`, und der Build bricht ab,
wenn sich der Satz ändert. Der Riegel des Upstreams tat das nur, solange niemand
`FIX_CORE_IMPORTS=1` setzte — `scripts/eidl_build.sh` setzt es aber und
schrieb die Datei damit jeden Lauf stillschweigend neu. Seit dem 16.11.2026 sichert der Build sie
vorher und vergleicht sie hinterher; weicht sie ab, bricht er mit dem `diff` ab. Die Liste
beschreibt, was im Browser der Studierenden läuft, also ist eine Änderung daran eine Entscheidung
und keine Nebenwirkung.

Dieselbe Aufstellung in kurz, für Besucherinnen und Besucher der Seite, steht im
[Impressum](deploy/texte/impressum.md) — das ist der Ort, an dem sie rechtlich zählt: ausgeliefert
wird die Seite, nicht dieses Repository.

**Die Volltexte liegen seit dem 16.11.2026 unter `/LIZENZEN.txt` und sind live.** Vorher waren
*Lizenztexte* nur für das npm-Bündel ausgeliefert (`main.*.js.LICENSE.txt`); das ausgelieferte
`python_core.tar` hatte **486 Einträge aus 16 fremden Paketen und keine einzige Lizenzdatei** — der
Filter in `scripts/generate_static_files.py` packt die Paketverzeichnisse, die Lizenzdateien liegen
bei Rädern aber in `<paket>-<fassung>.dist-info/`, und das wandert nicht mit. Damit fehlten die
Hinweise, die MIT („shall be included in all copies"), BSD und Apache 2.0 verlangen.

Gelöst ist es nicht im Tar, sondern daneben: `scripts/erzeuge_lizenzen.py` sammelt die Volltexte
beim Bauen nach `dist/LIZENZEN.txt` (85 845 Byte im gebauten Baum; live stehen noch 85 295),
Startseite und Impressum
verlinken die Datei, und `scripts/pruefe_lizenzen.py` bricht den Build ab, wenn ein ausgelieferter
Bestandteil darin keinen Lizenztext hat. Die Liste liest beides aus dem Baum — die Pakete aus dem
ausgelieferten Tar, die Laufzeitdateien aus `dist/eidl/pyodide/` —, nicht aus einer Aufzählung.
Die dreizehn absichtlichen Brüche, mit denen diese Prüfung etwas bedeutet, zählt der Kopf von
`scripts/pruefe_lizenzen.py` auf.

**Dass die Texte daneben bleiben und nicht zusätzlich ins Tar wandern, ist am 17.11.2026
entschieden** (§I): sie liegen dort, wo ein Mensch sie findet, das Tar behält seinen Namen, und
niemand lädt es dafür neu (heute 5 683 200 Byte). Die gesammelte Datei folgt dabei von selbst dem,
was ausgeliefert wird: 84 383 Byte am 16.11.2026, dann 85 295, weil erst ein Python-Paket (§K) und
dann React 18 (§M) andere Lizenzhinweise mitbrachten, und jetzt 85 845, weil `markdown` und
`pygments` angehoben sind (§D). Drei Sprünge, kein Eingriff in die Datei.

Drei Pakete bringen ihren Lizenztext nicht selbst mit; deren Texte sind am 16.11.2026 aus den
Projektarchiven geholt und liegen mit Herkunftsangabe in [`deploy/lizenztexte/`](deploy/lizenztexte/):
**BetterErrorMessages** (MIT, „Copyright (c) 2014 Sylvain" — der Hinweis im Archiv lautet anders als
das Autorenfeld des Pakets), **Pyodide** (MPL 2.0, Tag `0.26.4`) und die
**CPython-Standardbibliothek** (PSF, Tag `v3.12.1`). Die SQLite-Bibliothek in `_sqlite3.so` ist
Public Domain und hat keinen Text.

Dabei kam ein Widerspruch heraus, der für diese Seite zählt: das mitgelieferte
`dist/eidl/pyodide/package.json` nennt als Lizenz `Apache-2.0`, Pyodide steht aber unter MPL 2.0 —
am Projektarchiv nachgesehen, von zwei Sitzungen unabhängig. Die Angabe oben in dieser Tabelle
stimmt also; falsch ist das Feld in den Metadaten, die wir unverändert weitergeben. Es dem
Pyodide-Projekt zu melden, ist am 16.11.2026 entschieden worden: nur notieren, keine Meldung.

## Doku

| Datei | Inhalt |
|---|---|
| [`eidl/README.md`](eidl/README.md) | Einstieg in den EiDL-Teil: Korpus, Werkzeuge |
| [`eidl/grader_proben/README.md`](eidl/grader_proben/README.md) | alle Proben und was sie messen |
| [`scripts/README.md`](scripts/README.md) | welches Skript wofür da ist — und welche vom Upstream hier nicht laufen |

Berichte, Audits, die offenen Punkte und das Änderungsprotokoll sind Arbeitsnotizen und gehören nicht
zum Repository. Kommentare nennen den Durchgang, aus dem eine Regel stammt („erstes SEO-Audit,
Befund 13“, „Abhängigkeitsabbau, Stufe G“), und sagen den Grund selbst.

Das README des Upstream mit Screenshots, Video und der Beschreibung des ursprünglichen
Python-Anfängerkurses steht
[dort](https://github.com/alexmojaki/futurecoder/blob/main/README.md); es stand bis zum 15.11.2026
auch hier und ist in der Historie dieser Datei nachzulesen.
