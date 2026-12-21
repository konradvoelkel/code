#!/usr/bin/env bash
# Legt die Pyodide-Pakete, die PyTorch braucht, passend zur installierten Pyodide-Version nach
# frontend/public/pyodide/ – damit der Browser zur Laufzeit kein CDN braucht. Prüft die
# sha256-Summen gegen pyodide-lock.json, und das PyTorch-Rad gegen seinen festgenagelten Hash.
#
# Der Zwischenspeicher hängt an der **Summe**, nicht am Dateinamen, und das ist am 16.11.2026
# gemessen worden und nicht vermutet (Abhängigkeitsabbau, Stufe E): zwischen Pyodide 0.26.2
# und 0.26.4 heißen beide Dateien gleich und haben dieselbe Paketfassung -- `numpy-1.26.4-cp312-
# cp312-pyodide_2024_0_wasm32.whl` und `sqlite3-1.0.0.zip` --, aber ihre Summen sind andere
# (numpy c10c9f82… -> 4a2f5303…, sqlite3 282c6688… -> e05c4def…). Die Räder sind neu gebaut.
# Vorher stand hier `if [ ! -f ... ]`, also war der Name die Identität: der Lauf behielt das alte
# Rad und brach erst an `sha256sum -c` ab. Das war laut und nicht still, aber es hieß, dass ein
# Pyodide-Upgrade auf diesem Rechner nicht durchläuft und auf einem frischen Klon schon -- und
# genau solche Unterschiede sind es, die man nicht sucht, sondern erleidet.
set -euo pipefail
cd "$(dirname "$0")/../frontend"
VERSION=$(node -p 'require("pyodide/package.json").version')
DEST=public/pyodide
mkdir -p "$DEST"

# Seit dem 18.11.2026 (Stufe B) legt dieses Skript auch die fuenf Kerndateien von Pyodide hierher.
# Vorher tat das `@pyodide/webpack-plugin` beim Bauen; mit Vite gibt es ihn nicht mehr, und er war
# ohnehin die einzige Stelle, an der `esbuild` und `copy-webpack-plugin` im Baum hingen. Kopiert
# wird aus `node_modules/pyodide`, also aus derselben Quelle, aus der schon Fassung und Summen
# kommen -- nicht aus dem Netz. Was hier liegt, kopiert Vite als `public/` unveraendert in den
# Ausgabebaum.
# `pyodide.asm.js` heisst seit Pyodide 314 `pyodide.asm.mjs` (19.11.2026). Der Name steht an
# drei Stellen -- hier, in den Precache-Mustern von `vite.config.js` und nirgends sonst; wer
# ihn hier aendert und dort vergisst, liefert die Datei aus und cacht sie nicht.
KERN=(package.json pyodide-lock.json pyodide.asm.mjs pyodide.asm.wasm python_stdlib.zip)
for datei in "${KERN[@]}"; do
  quelle="node_modules/pyodide/$datei"
  [ -f "$quelle" ] || { echo "fetch_pyodide_packages: $quelle fehlt -- erst npm ci" >&2; exit 1; }
  # `cmp` statt `cp -u`: die Zeit sagt hier nichts, der Inhalt schon.
  if ! cmp -s "$quelle" "$DEST/$datei"; then
    echo "fetch_pyodide_packages: $datei wird aus node_modules/pyodide kopiert"
    cp "$quelle" "$DEST/$datei"
  fi
done

# Die Anzeigeschrift (18.11.2026). Sie kommt aus `node_modules` und nicht aus dem Netz, aus
# demselben Grund wie die fuenf Pyodide-Kerndateien oben: `package-lock.json` traegt die
# Integritaetssumme des Pakets, `npm ci` prueft sie, und damit haengt die Datei an demselben
# Mechanismus wie jede andere Abhaengigkeit -- statt an einer von Hand gepflegten sha256-Zeile.
#
# **Nicht weiter untersetzt**, obwohl es verlockend waere: unsere Ueberschriften brauchen heute
# 44 verschiedene Zeichen, die Datei deckt 230 ab (gemessen am 18.11.2026 gegen die cmap). Ein
# Satz, der genau auf die heutigen 44 passt, bricht **still**, sobald eine Kapitelueberschrift
# ein Zeichen dazubekommt -- dann faellt genau dieser Buchstabe auf die Systemschrift zurueck,
# und niemand merkt es. 22 kB auf einer Seite, die 11 MB laedt, sind der Preis dafuer nicht wert.
SCHRIFT_QUELLE=node_modules/@fontsource-variable/space-grotesk/files/space-grotesk-latin-wght-normal.woff2
SCHRIFT_ZIEL=public/schrift/space-grotesk-latin-wght-normal.woff2
[ -f "$SCHRIFT_QUELLE" ] || { echo "fetch_pyodide_packages: $SCHRIFT_QUELLE fehlt -- erst npm ci" >&2; exit 1; }
mkdir -p "$(dirname "$SCHRIFT_ZIEL")"
if ! cmp -s "$SCHRIFT_QUELLE" "$SCHRIFT_ZIEL"; then
  echo "fetch_pyodide_packages: die Anzeigeschrift wird aus node_modules kopiert"
  cp "$SCHRIFT_QUELLE" "$SCHRIFT_ZIEL"
fi

ERWARTET=()
# numpy, und seit dem 20.11.2026 die drei Pakete, die das echte PyTorch braucht: typing-extensions
# beim Import, sympy (mit mpmath, das der Lock zur Abhaengigkeit macht) beim ersten Optimierer,
# weil `torch.optim` `torch._dynamo` laedt. Die uebrigen fuenf, die das Rad nennt (networkx,
# jinja2, fsspec, filelock, setuptools), laedt kein Training (compete DEVELOPMENT_PLAN.md §37.4).
# Bisher nur numpy. `sqlite3` war bis Pyodide 0.26 ein eigenes Paket ("unvendored stdlib");
# in 314.0.8 steht es nicht mehr im Lock, dafuer ist es in `python_stdlib.zip` -- gemessen
# am 19.11.2026: `loadPackage("sqlite3")` wirft "No known package with name 'sqlite3'",
# `import sqlite3` liefert SQLite 3.39.0.
for pkg in numpy typing-extensions sympy mpmath; do
  read -r FILE SHA < <(node -e '
    const l = require("pyodide/pyodide-lock.json").packages[process.argv[1]];
    console.log(l.file_name, l.sha256)' "$pkg")
  ERWARTET+=("$FILE")
  # Herunterladen, wenn die Datei fehlt *oder* ihre Summe nicht die erwartete ist.
  if [ ! -f "$DEST/$FILE" ] || ! echo "$SHA  $DEST/$FILE" | sha256sum --status -c -; then
    echo "fetch_pyodide_packages: $FILE wird geladen (fehlt oder hat eine andere Summe)"
    curl -sSfL "https://cdn.jsdelivr.net/pyodide/v${VERSION}/full/${FILE}" -o "$DEST/$FILE"
  fi
  # Und am Ende immer prüfen, auch wenn nichts geladen wurde.
  echo "$SHA  $DEST/$FILE" | sha256sum -c -
done

# Das echte PyTorch (20.11.2026). PyTorch veroeffentlicht kein WebAssembly-Rad, und Pyodide
# packt keines; dieses ist ein experimenteller Bau von github.com/mmtftr/pyodide-pytorch
# (PyTorch 2.13.0, gebaut fuer Pyodide 314.0.2, laeuft in 314.0.8 und bringt sein eigenes
# OpenBLAS mit). Es steht in keinem Lock, also steht sein Hash hier: der vom Projekt
# veroeffentlichte, derselbe wie in compete (`tools/pyodide_files.py`, TORCH_PIN).
#
# **Dieses Skript laedt das Rad nicht aus dem Netz.** Es kopiert es aus einem Ordner, der es schon
# hat (EIDL_TORCH_RAD_DIR, sonst compete/vendor/pyodide nebenan), und bricht ab, wenn es dort
# fehlt oder einen anderen Inhalt hat. Ein neuer Bau ist ein neuer Hash, gesetzt von dem, der ihn
# im Browser gemessen hat.
TORCH_RAD=torch-2.13.0+pyodide314.0.2.r7-cp314-cp314-pyemscripten_2026_0_wasm32.whl
TORCH_PIN=074e99919ddc271a0e955c90dac57a0aab5569db5bcf3ae0941b75e11b8a5e69
if [ ! -f "$DEST/$TORCH_RAD" ] || ! echo "$TORCH_PIN  $DEST/$TORCH_RAD" | sha256sum --status -c -; then
  QUELLE_DIR=${EIDL_TORCH_RAD_DIR:-../../compete/vendor/pyodide}
  if [ ! -f "$QUELLE_DIR/$TORCH_RAD" ]; then
    echo "fetch_pyodide_packages: $TORCH_RAD fehlt. Leg es (Release von mmtftr/pyodide-pytorch," >&2
    echo "  sha256 $TORCH_PIN) in einen Ordner und setz EIDL_TORCH_RAD_DIR darauf." >&2
    exit 1
  fi
  echo "fetch_pyodide_packages: $TORCH_RAD wird aus $QUELLE_DIR kopiert"
  cp "$QUELLE_DIR/$TORCH_RAD" "$DEST/$TORCH_RAD"
fi
echo "$TORCH_PIN  $DEST/$TORCH_RAD" | sha256sum -c -
ERWARTET+=("$TORCH_RAD")

# Übriggebliebene Räder einer früheren Fassung wegräumen: `npm run build` kopiert public/ ganz in
# den Ausgabebaum, ein vergessenes Rad würde also mit ausgeliefert. Heute heißen die Dateien über
# Fassungen hinweg gleich, aber darauf ist kein Verlass -- siehe oben.
for datei in "$DEST"/*.whl "$DEST"/*.zip; do
  [ -e "$datei" ] || continue
  name=$(basename "$datei")
  behalten=0
  for erwartet in "${ERWARTET[@]}" "${KERN[@]}"; do
    [ "$name" = "$erwartet" ] && behalten=1
  done
  if [ "$behalten" -eq 0 ]; then
    echo "fetch_pyodide_packages: $name gehoert nicht zu Pyodide $VERSION -- wird entfernt"
    rm -f "$datei"
  fi
done
