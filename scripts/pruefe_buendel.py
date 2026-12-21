#!/usr/bin/env python3
"""Was im ausgelieferten Bundle liegt -- gegen eine Sperrliste, und als Aufstellung.

Warum es das gibt (Abhängigkeitsabbau §O, 17.11.2026): Drei Pakete sind aus dem Bundle
geflogen, weil sie dort nichts zu suchen hatten -- `react-beautiful-dnd` (235,4 kB fuer eine
Aufgabenform, die kein Schritt dieser Auslieferung benutzt), `axios` (191,0 kB fuer einen GET auf
die eigene Herkunft) und der Index von `lodash` (533,1 kB fuer elf Funktionen). Die ersten beiden
sind auch aus `package.json`, also loesen sie nicht mehr auf, wenn jemand die Umleitung entfernt.
**Bei `lodash` ist das anders:** das Paket bleibt eine Abhaengigkeit, weil die Einzelimporte
(`lodash/get`) daraus kommen. Fiele die Umleitung weg, waere der Index still wieder im Bundle --
dagegen steht dieses Skript.

Die Aufstellung daneben ist der zweite Zweck: sie sagt, woraus das Bundle besteht, gemessen an der
Quelltextkarte. Genau diese Messung hat §C (Firebase, Sentry) und §O ausgeloest, und sie war beide
Male von Hand gemacht.

    python3 scripts/pruefe_buendel.py              # frontend/eidl
    python3 scripts/pruefe_buendel.py dist         # der fertige Baum
    python3 scripts/pruefe_buendel.py dist --liste # mit vollstaendiger Aufstellung

Gegenprobe (muss rot sein): `import axios from "axios"` in eine Datei unter `src/` schreiben, die
Umleitung in `craco.config.js` herausnehmen, `npm i axios` -- dann steht es in der Karte.
"""
import collections
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent

# Was nicht im Bundle liegen darf, mit dem Grund. Gesucht wird der Pfad in der Quelltextkarte.
GESPERRT = [
    ("node_modules/react-beautiful-dnd/", "ersetzt durch src/dnd_aus.jsx (§O); kein Schritt"
                                          " traegt solution.lines"),
    ("node_modules/axios/", "ersetzt durch src/axios_klein.js (§O)"),
    ("node_modules/lodash/lodash.js", "der lodash-Index; es sollen die Einzelimporte aus"
                                      " src/lodash_klein.js sein (§O)"),
    ("node_modules/@fortawesome/free-solid-svg-icons/index", "der Ikonen-Index; es sollen die"
                                                             " Einzelimporte sein (§O)"),
]


def finde_karten(argument):
    """ALLE Quelltextkarten unter static/js, nicht nur die von `main`.

    Bis zum 18.11.2026 las dieses Skript genau `main.<hash>.js.map`, denn es gab genau einen
    Brocken. Seit Verschlankung Stufe 2 wird der Editorteil nachgeladen, und der Worker hatte
    seine eigene Karte ohnehin schon -- eine Sperrliste, die nur den ersten Brocken liest, waere
    ab da eine Zusage ueber einen Teil der Auslieferung und klaenge wie eine ueber das Ganze.
    Darum alle.
    """
    pfad = (HIER / argument).resolve()
    if pfad.is_file():
        return [pfad]
    for unter in ("static/js", "eidl/static/js"):
        treffer = sorted((pfad / unter).glob("*.js.map")) if (pfad / unter).is_dir() else []
        if treffer:
            return treffer
    return []


def main(argv):
    liste = "--liste" in argv
    pfade = [a for a in argv if not a.startswith("-")]
    karten = finde_karten(pfade[0] if pfade else "frontend/eidl")
    if not karten:
        print(f"pruefe_buendel: keine <name>.<hash>.js.map gefunden"
              f" ({pfade[0] if pfade else 'frontend/eidl'}).", file=sys.stderr)
        return 1

    quellen, inhalte = [], []
    je_karte = []
    for karte in karten:
        daten = json.loads(karte.read_text(encoding="utf-8"))
        q = daten.get("sources") or []
        i = daten.get("sourcesContent") or []
        quellen += q
        inhalte += i + [None] * (len(q) - len(i))
        je_karte.append((karte.name, len(q),
                         sum(len(x) for x in i if x)))

    befunde = []
    for muster, grund in GESPERRT:
        treffer = [q for q in quellen if muster in q]
        if treffer:
            befunde.append((muster, grund, treffer))

    if befunde:
        print("pruefe_buendel: der Build wird abgebrochen.", file=sys.stderr)
        for muster, grund, treffer in befunde:
            print(f"  * {len(treffer)} Modul(e) aus `{muster}` liegen im Bundle -- {grund}",
                  file=sys.stderr)
            for q in treffer[:5]:
                print(f"      {q}", file=sys.stderr)
        return 1

    pakete = collections.Counter()
    bytes_ = collections.Counter()
    for i, q in enumerate(quellen):
        groesse = len(inhalte[i]) if i < len(inhalte) and inhalte[i] else 0
        if "node_modules/" in q:
            rest = q.split("node_modules/")[-1]
            teile = rest.split("/")
            name = "/".join(teile[:2]) if rest.startswith("@") else teile[0]
        else:
            name = "(eigener Code)"
        pakete[name] += 1
        bytes_[name] += groesse

    gesamt = sum(bytes_.values())
    print(f"pruefe_buendel: {len(karten)} Karte(n) -- {len(quellen)} Module aus"
          f" {len(pakete)} Paketen, {gesamt} Byte Quelltext, keines der {len(GESPERRT)}"
          f" gesperrten Pakete darin.")
    for name, module, groesse in je_karte:
        print(f"    {groesse:>9}  {module:>4} Module  {name}")
    for name, groesse in bytes_.most_common(None if liste else 6):
        print(f"      {groesse:>9}  {pakete[name]:>4} Module  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
