#!/usr/bin/env bash
# Liefert den fertigen Baum aus scripts/eidl_build.sh per rsync in den Docroot des Servers. Caddy, Name,
# Kopfzeilen und Zertifikat gehören dem Server-Repo (Rolle code), dieses Skript
# liefert nur Dateien. Es baut nicht selbst: Hochgeladen wird genau der Baum, der geprüft wurde.
# Jeder echte Lauf braucht die Zustimmung des Eigentümers.
#
# Umgebung:
#   VPS_HOST     user@<server>, in der gitignorten deploy/deploy.local.env
#   VPS_WWW      /srv/code/www
#   EIDL_OUT     Baum von scripts/eidl_build.sh, Vorgabe dist/
#   DRY_RUN=1    zeigt, was rsync täte, lädt nichts hoch
set -euo pipefail
cd "$(dirname "$0")"
[ -f ./deploy.local.env ] && . ./deploy.local.env
VPS_HOST=${VPS_HOST:?VPS_HOST=user@host in deploy/deploy.local.env setzen}
VPS_WWW=${VPS_WWW:-/srv/code/www}
out=${EIDL_OUT:-../dist}

# --delete gegen einen leeren oder halben Baum leert den Docroot.
for f in index.html robots.txt llms.txt impressum/index.html datenschutz/index.html \
         eidl/index.html eidl/pyodide/pyodide.asm.wasm; do
  if [ ! -f "$out/$f" ]; then
    echo "deploy.sh: $out/$f fehlt, erst scripts/eidl_build.sh" >&2
    exit 1
  fi
done
# Das numpy-Rad als MUSTER und nicht mit Fassung und ABI im Namen. Bis zum 19.11.2026 stand hier
# `numpy-1.26.4-cp312-cp312-pyodide_2024_0_wasm32.whl`, und der Umstieg auf Pyodide 314 (numpy
# 2.4.6, cp314, ABI pyemscripten_2026_0) liess den Trockenlauf abbrechen mit "fehlt, erst
# scripts/eidl_build.sh" -- obwohl der Baum fertig war und das Rad daneben lag. Die Frage dieses
# Riegels ist "ist der Baum vollstaendig", nicht "welche numpy-Fassung"; die Fassung haelt
# `scripts/fetch_pyodide_packages.sh` gegen `pyodide-lock.json` fest, mit sha256.
set -- "$out"/eidl/pyodide/numpy-*.whl
if [ ! -f "$1" ]; then
  echo "deploy.sh: in $out/eidl/pyodide/ liegt kein numpy-Rad, erst scripts/eidl_build.sh" >&2
  exit 1
fi

# Die vorgerenderten Kapitelseiten (19.11.2026): fehlen sie, zeigen Sitemap, llms.txt und die
# Links der Huelle auf Adressen, unter denen Caddy nur noch die leere Huelle ausliefert -- und
# `--delete` raeumte die vorhandenen vom Server. Gezaehlt gegen den Buchindex, nicht gegen eine
# feste Zahl: die Kapitel wachsen mit dem Korpus.
soll=$(python3 -c "import json,sys; print(len(json.load(open(sys.argv[1]))['pageSlugsList']) - 1)" \
  ../frontend/src/book/buch_index.json.load_by_url)
ist=$(find "$out/eidl/kapitel" -mindepth 2 -maxdepth 2 -name index.html 2>/dev/null | wc -l)
if [ "$ist" -ne "$soll" ]; then
  echo "deploy.sh: $ist Kapitelseiten unter $out/eidl/kapitel/, der Buchindex nennt $soll -- erst scripts/eidl_build.sh" >&2
  exit 1
fi

# Zwei Dinge, mit denen die Caddy-Site seit dem 23.11.2026 rechnet (erstes SEO-Audit): die Seite
# fuer jeden 404 (`handle_errors`) und die vorkomprimierten Nachbarn der `.load_by_url`-Dateien
# (`precompressed`). Fehlen sie, laeuft nichts kaputt, aber der 404 waere wieder leer und das Tar
# wieder 3 MB auf der Leitung -- beides still.
if [ ! -f "$out/404.html" ]; then
  echo "deploy.sh: $out/404.html fehlt -- erst scripts/eidl_build.sh" >&2
  exit 1
fi
for datei in "$out"/eidl/static/media/*.load_by_url; do
  if [ ! -f "$datei.zst" ] || [ ! -f "$datei.gz" ]; then
    echo "deploy.sh: zu $datei fehlt .zst oder .gz -- erst scripts/eidl_build.sh" >&2
    exit 1
  fi
done

echo "deploy.sh: $out -> $VPS_HOST:$VPS_WWW${DRY_RUN:+ (Probelauf)}"
# Kanonische Zeile aus Playbook §3.10: --chmod ohne --no-perms, kein grep hinter rsync.
rsync -a --chmod=D755,F644 --delete --itemize-changes ${DRY_RUN:+--dry-run} "$out/" "$VPS_HOST:$VPS_WWW/"
