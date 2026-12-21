#!/usr/bin/env python3
"""Erzeugt `frontend/src/symbole.js` aus den installierten FontAwesome-Paketen.

    python3 scripts/erzeuge_symbole.py            # schreibt die Datei
    python3 scripts/erzeuge_symbole.py --pruefen  # bricht ab, wenn sie nicht mehr passt

WARUM ES DAS GIBT (18.11.2026, Verschlankung Stufe 1). Gemessen am ausgelieferten Buendel:

  * `@fortawesome/fontawesome-svg-core`    153 635 Byte Quelltext, 1 Modul
  * `@fortawesome/free-solid-svg-icons`     12 475 Byte, 12 Module
  * `@fortawesome/react-fontawesome`        14 674 Byte, 1 Modul

Dazu legt die Bibliothek zur Laufzeit ein `<style>` von **33 233 Byte** in den Kopf -- mehr CSS,
als das ganze eigene Blatt der Seite hat (31 801 Byte). Das alles, um **zwoelf** feste Pfade zu
zeichnen, die sich nie aendern.

Statt die Pfade von Hand abzuschreiben (eine zweite Quelle, die auseinanderlaufen kann) liest
dieses Skript sie aus den Paketen, die ohnehin in `package-lock.json` mit Integritaetssumme
stehen -- dieselbe Linie wie bei der Anzeigeschrift, die `scripts/fetch_pyodide_packages.sh` aus
`node_modules` kopiert und nicht aus dem Netz holt. Die Pakete bleiben darum als
`devDependencies` stehen: sie erreichen den Browser nicht mehr, aber die Herkunft bleibt
nachpruefbar, und `--pruefen` im Build merkt, wenn die erzeugte Datei nicht mehr zu ihnen passt.

DIE LIZENZ FAEHRT MIT. Die Pfaddaten stehen unter CC-BY-4.0; der Hinweis muss bei der Weitergabe
mitkommen. `scripts/erzeuge_lizenzen.py` sammelt die Lizenzhinweise des Buendels aus den
`@license`-Bloecken am Dateiende ein -- also traegt die erzeugte Datei genau so einen Block, und
er ueberlebt die Minimierung wie der von React.
"""
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
PAKET = HIER / "frontend" / "node_modules" / "@fortawesome" / "free-solid-svg-icons"
ZIEL = HIER / "frontend" / "src" / "symbole.js"

# Die zwoelf, und zwar genau die zwoelf: gezaehlt ueber `FontAwesomeIcon icon={...}` in `src/`.
# Wer ein dreizehntes braucht, traegt es hier ein und laesst das Skript laufen -- sonst kommt
# `Symbol: unbekanntes Zeichen` beim ersten Rendern, laut und sofort.
SYMBOLE = ["faBars", "faBug", "faCog", "faCompress", "faExpand", "faListOl", "faPlay",
           "faQuestionCircle", "faSignOutAlt", "faStop", "faUser", "faUserGraduate"]


def lies(name: str) -> dict:
    # Manche Namen sind nur Aliase: `faCog.js` enthaelt kein `svgPathData`, sondern
    # `require('./faGear')`. FontAwesome loest den Alias auf und rendert dann `data-icon="gear"` --
    # also wird hier genauso aufgeloest, damit im DOM dasselbe steht wie vorher. Die Schleife hat
    # eine Grenze, weil eine Kette, die im Kreis zeigt, sonst still haengt.
    aufgeloest, datei = name, name
    for _ in range(5):
        quelle = (PAKET / f"{datei}.js").read_text(encoding="utf-8")
        weiter = re.search(r"var source = require\('\./(\w+)'\);", quelle)
        if not weiter:
            break
        datei = weiter.group(1)
    else:
        raise SystemExit(f"erzeuge_symbole: {name}: Aliaskette laenger als fuenf Glieder.")
    def feld(schluessel: str, muster: str) -> str:
        m = re.search(rf"var {schluessel} = {muster};", quelle)
        if not m:
            raise SystemExit(f"erzeuge_symbole: {datei}.js: `{schluessel}` nicht gefunden. "
                             f"Hat FontAwesome das Dateiformat geaendert?")
        return m.group(1)

    return {
        "name": name,
        "icon": feld("iconName", r"'([^']+)'"),
        "w": int(feld("width", r"(\d+)")),
        "h": int(feld("height", r"(\d+)")),
        "d": feld("svgPathData", r"'([^']+)'"),
    }


def erzeuge() -> str:
    try:
        fassung = re.search(r'"version":\s*"([^"]+)"',
                            (PAKET / "package.json").read_text(encoding="utf-8")).group(1)
    except (OSError, AttributeError):
        raise SystemExit("erzeuge_symbole: @fortawesome/free-solid-svg-icons ist nicht "
                         "installiert. `npm ci` in frontend/ ausfuehren.")
    daten = [lies(n) for n in SYMBOLE]
    zeilen = [
        "// ERZEUGT von scripts/erzeuge_symbole.py -- nicht von Hand aendern.",
        "// Ein dreizehntes Symbol kommt in die Liste SYMBOLE dort, dann das Skript laufen lassen.",
        "//",
        f"// Quelle: @fortawesome/free-solid-svg-icons {fassung} aus node_modules",
        "// (package-lock.json traegt die Integritaetssumme). Die Pakete selbst sind seit dem",
        "// 18.11.2026 devDependencies: sie erreichen den Browser nicht mehr.",
        "",
        "/**",
        " * @license",
        f" * Font Awesome Free {fassung} -- die Pfaddaten der zwoelf hier benutzten Symbole.",
        " * Copyright (c) Fonticons, Inc. https://fontawesome.com",
        " * Icons: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)",
        " * SPDX-License-Identifier: CC-BY-4.0",
        " */",
        "",
    ]
    for s in daten:
        zeilen.append(f'export const {s["name"]} = '
                      f'{{name: "{s["icon"]}", b: {s["w"]}, h: {s["h"]}, d: "{s["d"]}"}};')
    return "\n".join(zeilen) + "\n"


def main(argv) -> int:
    neu = erzeuge()
    if "--pruefen" in argv:
        alt = ZIEL.read_text(encoding="utf-8") if ZIEL.exists() else ""
        if alt != neu:
            print("erzeuge_symbole: frontend/src/symbole.js passt nicht mehr zu den installierten "
                  "Paketen.\n  `python3 scripts/erzeuge_symbole.py` ausfuehren und den Unterschied "
                  "ansehen -- geaenderte Pfaddaten aendern das Bild.", file=sys.stderr)
            return 1
        print(f"erzeuge_symbole: {len(SYMBOLE)} Symbole, erzeugte Datei passt zu den Paketen.")
        return 0
    ZIEL.write_text(neu, encoding="utf-8")
    print(f"erzeuge_symbole: {len(SYMBOLE)} Symbole nach {ZIEL.relative_to(HIER)} "
          f"({len(neu)} Byte).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
