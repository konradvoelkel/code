#!/usr/bin/env bash
# EiDL-Build für code.konradvoelkel.com: erzeugt dist/ (statisch, ohne externe Requests zur Laufzeit).
#
#   scripts/eidl_build.sh            # Abhängigkeiten installieren, generieren, testen, bauen
#   SKIP_TESTS=1 scripts/eidl_build.sh
#
# Ergebnis: dist/index.html (Weiterleitung nach /eidl/) und dist/eidl/ (die App inkl. Pyodide, numpy, sqlite3).
set -euxo pipefail
cd "$(dirname "$0")/.."

# Sprache der Oberflaeche. `EIDL_LANG=en scripts/eidl_build.sh` liefert dieselbe Software englisch aus;
# uebersetzt wird ueber translations/ui_<sprache>.json, nicht im Quelltext (siehe translations/build_locale.py).
export FUTURECODER_LANGUAGE=${EIDL_LANG:-de}
export REACT_APP_LANGUAGE=$FUTURECODER_LANGUAGE

# Firebase muss aus sein, sonst wird hier nichts gebaut: ein Build ohne REACT_APP_DISABLE_FIREBASE
# meldet Studierende anonym bei futurecoder.io an und schreibt ihren Fortschritt dorthin -- das
# Gegenteil der Datenschutzerklaerung (Audit 13.11.2026). Die Pruefung loest die Umgebung so auf wie
# CRA (Shell schlaegt .env-Datei) und steht hier vorn, damit ein falscher Aufruf nach einer Sekunde
# abbricht und nicht nach zwoelf Minuten. Gemessen wird die *Eingabe*; dass die Ausgabe nichts zu
# Firebase schickt, misst eidl/e2e/kein_firebase.js im Browser.
python3 scripts/pruefe_firebase.py

# Sentry liegt ohne REACT_APP_SENTRY_DSN nur noch als Ersatzmodul im Bundle (craco.config.js leitet
# den Namen um). Das verschiebt ein Risiko in die Fehlerbehandlung: fehlt dort ein Name, den der
# Quelltext benutzt, bricht erst die Seite ab, und zwar wenn schon etwas schiefgegangen ist. Hier
# vorne die Namen, nach dem Build noch einmal das fertige Bundle.
python3 scripts/pruefe_sentry.py

# --- Python (core/) mit uv: alles aus uv.lock, PyTorch zum Bauen inbegriffen ---
# `uv sync` installiert nur Archive, deren sha256 in uv.lock steht, und entfernt, was nicht darin
# steht. `--locked` bricht ab, wenn pyproject.toml und uv.lock auseinanderlaufen, statt still neu
# aufzuloesen. Was hier installiert wird, landet im python_core-Tar und laeuft im Browser der
# Studierenden (Audit 13.11.2026, Befund "Lieferkette"). Die Git-Abhaengigkeit (birdseye) hat kein
# Archiv und damit keine Summe; sie haengt am vollstaendigen Commit. Gemessen wird das von
# eidl/grader_proben/lieferkette.py.
uv sync --locked --quiet -p 3.14

# --- Generieren: english.po, chapters.json, pages.json, python_core.tar ---
.venv/bin/python -m translations.generate_po_file
if [ "$FUTURECODER_LANGUAGE" != "en" ]; then
  .venv/bin/python -m translations.build_locale "$FUTURECODER_LANGUAGE"
fi
# `core/core_imports.txt` ist die Liste der Pakete, die in das python_core-Tar wandern -- also
# genau die Pakete, die im Browser der Studierenden laufen. Der Upstream meint sie als Riegel:
# ohne FIX_CORE_IMPORTS bricht generate_static_files bei Abweichung ab. Dieser Build setzt die
# Variable, schaltet den Riegel damit aus und schreibt die Datei neu --
# eine neu ausgelieferte Abhaengigkeit faellt dann nur noch in `git status` auf. Stufe B des
# Abhaengigkeitsplans ruht aber auf dem Satz "Bauwerkzeuge erreichen die Studierenden nicht";
# also wird die Datei hier vorher gesichert und hinterher verglichen. Das ist die Pruefung zu
# diesem Satz, und sie kann fehlschlagen. Aendert sich die Liste absichtlich, ist die neue Fassung
# einzuchecken -- und zu begruenden, was da jetzt mitfaehrt.
vorher_core_imports=$(mktemp)
cp core/core_imports.txt "$vorher_core_imports"
FIX_CORE_IMPORTS=1 .venv/bin/python -m scripts.generate_static_files
if ! diff -u "$vorher_core_imports" core/core_imports.txt; then
  echo "eidl_build: core/core_imports.txt hat sich geaendert -- die Pakete im python_core-Tar" >&2
  echo "  sind nicht mehr die eingecheckten. Oben steht, welche. Pruefen, ob das gewollt ist," >&2
  echo "  und die Datei dann einchecken; sie beschreibt, was im Browser der Studierenden laeuft." >&2
  rm -f "$vorher_core_imports"
  exit 1
fi
rm -f "$vorher_core_imports"
# Dasselbe Tar aus zwei Laeufen: das ist die Zusage, und sie kostet einen zweiten
# Generierungslauf (45 s) -- also gehoert sie in die Abnahme von Hand. Billig ist die Ursache:
# steht in keiner Kopfzeile mehr ein Zeitstempel oder Besitzer des Laufs, kann der Lauf das Tar
# auch nicht mehr veraendern. Das wird hier geprueft, Eintrag fuer Eintrag.
python3 scripts/pruefe_tar_reproduzierbar.py
# Und was gar nicht hineingehoert: die Testsuite eines Fremdpakets. `pyflakes/test/` waren 193 kB
# von 290 kB des Pakets, dazu markdown/test_tools.py -- 3,8 % des entpackten Tars, bei jeder
# Studierenden, von niemandem aufgerufen (§L). Der Filter zaehlt die Pfade ausdruecklich auf, diese
# Pruefung sucht breit und bricht ab, wenn ein neues Paket seine Tests mitbringt.
python3 scripts/pruefe_tar_testdateien.py
# Und die Gegenrichtung zum Filter: `pygments` und `markdown` laden einen Teil ihrer Module ueber
# einen *Namen* (`get_style_by_name("monokai")`, `extensions=["markdown.extensions.tables"]`), und
# seit dem 17.11.2026 liegt von diesen Verzeichnissen nur im Tar, was gebraucht wird (§D). Dieses
# Skript liest die Namen aus den Python-Dateien **im Tar** -- auch aus snoop und stack_data, die
# `pygments_style="monokai"` als Vorgabe tragen -- und bricht ab, wenn einer davon fehlt.
python3 scripts/pruefe_tar_namen.py
# Felder je Aufgabe fuer die Moderation (?mod=1). Muss vor dem Frontend-Build laufen:
# npm kopiert frontend/public/ in den Ausgabebaum.
.venv/bin/python -m scripts.generate_eidl_felder

if [ -z "${SKIP_TESTS:-}" ]; then
  # Reihenfolge wie im Upstream-CI (test_steps setzt die Sprache global).
  # `test_lint_meldungen.py` ist dazugekommen, weil `test_linting.py` je Meldungsart **einen** Fall
  # hat und der Korpus nur **eine** der sieben Arten ausloest (UnusedVariable, 162mal). Das war zu
  # wenig, um pyflakes 4.1.0 abzunehmen (Abhängigkeitsabbau §K).
  # `test_markdown_rendern.py` ebenso fuer markdown: 3.8.1 rendert **fett** in *kursiv* falsch,
  # und genau diese Form steht im Korpus. Der Test nagelt das gerenderte HTML fest, nicht die
  # Fassungsnummer (§D, "Nachgemessen am 17.11.2026"). Diese Zeile zaehlt die Dateien auf -- eine
  # neue Testdatei laeuft hier also erst, wenn sie hier steht.
  # `test_vorlage.py` haelt die Annahme fest, auf der `frontend/src/vorlage.js` ruht: die acht
  # Oberflaechentexte, die durch eine Vorlage laufen, benutzen nur `${name}` und keine
  # `<% %>`-Logik (Verschlankung Stufe 1, 18.11.2026).
  # `test_rueckmeldung.py` haelt fest, was eine Studierende beim Scheitern liest (Grader-Durchgang
  # 002, 19.11.2026): die Musterloesung loest keine Lint-Meldung aus, und keine Meldung nennt den
  # Erwartungswert -- ueber alle 113 Aufgaben. `test_luecken.py` (27.11.2026): eine Luecke aus dem
  # Geruest wird als Luecke gemeldet, in jedem Geruest, und in keiner Musterloesung steht eine.
  # `test_anrede.py` (27.11.2026): kein „du“ in Oberflaeche, Seiten, Aufgaben und Meldungen.
  .venv/bin/python -m pytest -q tests/test_linting.py tests/test_lint_meldungen.py \
    tests/test_markdown_rendern.py tests/test_vorlage.py tests/test_steps.py \
    tests/test_rueckmeldung.py tests/test_luecken.py tests/test_anrede.py
  # Die zaehlbaren Regeln fuer Aufgabentexte (Strang A, Runde 1, 19.11.2026): erzwungen fuer das
  # Geruest und fuer jede Aufgabe mit Hinweiskette, gemessen fuer den Rest. Bis dahin las keine
  # Pruefung einen Aufgabentext -- die goldenen Transkripte enthalten keinen.
  .venv/bin/python scripts/pruefe_aufgabentexte.py
fi

# --- Frontend ---
# npm zuerst: fetch_pyodide_packages.sh liest Fassung und sha256 aus frontend/node_modules/pyodide
cd frontend
# `npm ci` lief vorher nur, wenn node_modules ganz fehlte. Damit haette ein geaendertes
# package-lock.json (etwa nach einer Zusammenfuehrung mit dem Upstream) nie gegriffen: gebaut
# worden waere mit dem alten Baum, und zwar stillschweigend. Gemerkt wird darum die Summe des
# Locks, gegen die der Baum installiert wurde. Das sieht ein geaendertes Lock -- nicht einen von
# Hand veraenderten node_modules-Baum; dessen Integritaet prueft `npm ci` nur in dem Lauf, in dem
# es selbst installiert.
lock_summe=$(sha256sum package-lock.json | cut -d" " -f1)
if [ "$(cat node_modules/.eidl-package-lock-sha256 2>/dev/null)" != "$lock_summe" ]; then
  npm ci
  echo "$lock_summe" > node_modules/.eidl-package-lock-sha256
fi
cd ..
scripts/fetch_pyodide_packages.sh
# Die zwoelf Symbolpfade liegen seit dem 18.11.2026 als erzeugte Datei im Quelltext
# (`frontend/src/symbole.js`) statt als drei Pakete im Buendel. Hier wird geprueft, dass sie
# noch zu den installierten Paketen passt -- eine erzeugte Datei, die niemand nachprueft, ist
# eine abgeschriebene Datei.
python3 scripts/erzeuge_symbole.py --pruefen
cd frontend
REACT_APP_PRECACHE=1 REACT_APP_LANGUAGE=$REACT_APP_LANGUAGE CI=false npm run build
cd ..

# Jetzt die Ausgabe: im Bundle darf kein Modul aus @sentry/ und kein sentry.io stehen.
python3 scripts/pruefe_firebase.py frontend/eidl
python3 scripts/pruefe_sentry.py frontend/eidl
# Und noch einmal am Tar, das wirklich ausgeliefert wird: webpack kopiert es unter einem Namen mit
# Inhaltshash nach static/media/. Dass dort dieselbe Datei liegt wie in frontend/src, prueft sonst
# niemand.
python3 scripts/pruefe_tar_reproduzierbar.py frontend/eidl
python3 scripts/pruefe_tar_testdateien.py frontend/eidl
python3 scripts/pruefe_tar_namen.py frontend/eidl
# Und was sonst im Baum liegt: bis zum 17.11.2026 waren es 47 Dateien birdseye-Oberflaeche mit
# jQuery, jstree, Bootstrap, highlight.js, Underscore und zwei Webfont-Familien -- 2 025 020 Byte,
# keine davon in LIZENZEN.txt, und keine Pruefung sah dort hin (§O). Jetzt zaehlt eine Pruefung
# den Baum gegen eine Erlaubnisliste ab.
python3 scripts/pruefe_baum.py frontend/eidl
# Und woraus das Bundle besteht: `react-beautiful-dnd` und `axios` sind aus `package.json`, also
# loesen sie nicht mehr auf -- `lodash` bleibt aber eine Abhaengigkeit (die Einzelimporte kommen
# daraus), und ohne die Umleitung waere sein 533-kB-Index still wieder drin. Dagegen die Sperrliste
# hier, dazu die Aufstellung nach Paketen, die §C und §O ueberhaupt ausgeloest hat (§O).
python3 scripts/pruefe_buendel.py frontend/eidl

if [ -z "${SKIP_TESTS:-}" ]; then
  # python_core-Tar in echtem Pyodide (WASM): jeder Step mit seiner Musterlösung
  node eidl/pyodide/test_core_tar.mjs
fi

# --- dist/ zusammenstellen ---
rm -rf dist
mkdir -p dist
cp -r frontend/eidl dist/eidl
cp frontend/public/favicon.ico dist/favicon.ico
# Startseite, Impressum, Datenschutz, robots.txt aus deploy/site.env (bricht ab, wenn Angaben fehlen)
.venv/bin/python deploy/site_texte.py dist
# Lizenztexte der ausgelieferten Python-Pakete nach dist/LIZENZEN.txt -- die Liste der Pakete liest
# der Erzeuger aus dem *ausgelieferten* Tar, nicht aus einer Aufzaehlung. Muss nach site_texte.py
# laufen (die Startseite verlinkt die Datei) und nach dem Kopieren von frontend/eidl (die
# Hinweise des JavaScript-Buendels kommen mit hinein).
python3 scripts/erzeuge_lizenzen.py dist
# Und die Zusage dazu, nach dem Build und an dem Baum, der ausgeliefert wird: jedes fremde Paket
# im Tar hat seinen Lizenztext in dist/LIZENZEN.txt, und Startseite wie Impressum verlinken sie.
# Das ist die Pruefung, die fehlschlagen kann -- gegen den Baum von vor dieser Aenderung laeuft
# sie rot (Abhängigkeitsabbau, Abschnitt „Lizenztexte").
python3 scripts/pruefe_lizenzen.py dist
# Erst das Buendel zaehlen (das braucht die Quelltextkarte), dann die Karten aus der
# Auslieferung nehmen, dann den Baum pruefen -- in dieser Reihenfolge, und `--ohne-karten`
# macht daraus eine Zusage statt einer Absicht (Verschlankung Stufe 1, 18.11.2026).
python3 scripts/pruefe_buendel.py dist
rm -rf build_karten && mkdir -p build_karten
# Nur die Karten, die dieser Build erzeugt hat, und nur die Dateien, die darauf verweisen.
# Ein `find dist -name "*.js"` haette auch `pyodide.asm.js` angefasst (mehrere MB, fremder
# Code, eigene Verweise) -- Aufraeumen ist kein Grund, in einer Fremddatei zu editieren.
# Der Verweis muss mit: ohne ihn sucht kein Browser eine Karte, die es nicht mehr gibt
# (sonst steht bei offenen Entwicklerwerkzeugen in jeder Konsole ein 404). Der Verweis von
# `bootstrap-4.4.1.min.css` heisst anders als seine Karte, darum die Dateiliste und nicht
# ein Ableiten des Namens.
# `if` und nicht `[ -f x ] && cmd`: das Skript laeuft unter `set -e`, und ein `&&`, dessen
# linke Seite falsch ist, bricht den Build ab. Eine Falle, die genau einmal zuschlaegt.
for datei in dist/eidl/service-worker.js dist/eidl/static/js/*.js dist/eidl/*.css \
             dist/eidl/static/css/*.css; do
  if [ -f "$datei" ]; then
    sed -i -E '/^(\/\/|\/\*)# sourceMappingURL=.*\.map( \*\/)?$/d' "$datei"
  fi
done
for karte in dist/eidl/service-worker.js.map dist/eidl/static/js/*.map dist/eidl/*.css.map; do
  if [ -f "$karte" ]; then mv "$karte" build_karten/; fi
done
# Die `.load_by_url`-Dateien vorkomprimiert daneben (23.11.2026, erstes SEO-Audit, Befund 10).
# Caddy liefert sie als application/octet-stream aus, und diesen Typ komprimiert `encode` nicht:
# gemessen ging python_core.tar mit 3 061 760 Byte ueber die Leitung, obwohl der Browser zstd
# anbot (mit zstd -19 sind es rund 0,54 MB). Die Rolle `code` im Server-Repo sagt darum
# `precompressed zstd gzip` unter /eidl/static/. Nach dem Build, damit die Nachbarn nicht in die
# Precache-Liste des Service Workers geraten (die schreibt Vite), und vor `pruefe_baum.py`, damit
# der Baum sie zaehlt. `gzip -n`: ohne Name und Zeitstempel, sonst aendert jeder Build die Datei.
for datei in dist/eidl/static/media/*.load_by_url; do
  zstd -19 -q -f -k "$datei" -o "$datei.zst"
  gzip -9 -n -f -k "$datei"
done
python3 scripts/pruefe_baum.py dist --ohne-karten
# Die Waage, und sie wiegt den fertigen Baum -- also nach dem Verschieben der Karten, denn
# die 42 Byte `//# sourceMappingURL=` je Datei gehoeren nicht zum Ausgelieferten. Die
# Modulzahl und der Riegel gegen das Zurueckrutschen des Editorkomplexes lesen die Karten
# aus `build_karten/` (Verschlankung Stufe 2, 18.11.2026).
python3 scripts/pruefe_budget.py dist
# Zum Schluss, weil erst jetzt das gebaute Buendel dasteht: elf der erreichbaren
# Bootstrap-Klassen kommen nur darin vor. Schlaegt das fehl, benutzt jemand eine Klasse,
# die beim Eindampfen weggefallen ist -- und die Seite saehe anders aus.
python3 scripts/erzeuge_bootstrap_klein.py --pruefen
# Dasselbe fuer github-markdown-css (Verschlankung Stufe 2, 18.11.2026): das Blatt traegt nur
# noch die Selektoren, die in `.markdown-body` greifen koennen. Schreibt eine Aufgabe kuenftig
# eine Tabelle, eine Ueberschrift, eine numerierte Liste oder ein Bild, behielte die
# Neuerzeugung mehr -- und dieser Vergleich bricht ab, bevor die Seite anders aussieht.
python3 scripts/erzeuge_markdown_klein.py --pruefen
echo "dist/ fertig: $(du -sh dist | cut -f1)"
