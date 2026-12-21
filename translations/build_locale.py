#!/usr/bin/env python3
"""Baut eine Sprachfassung aus `english.po` und einer Liste von Übersetzungen.

    .venv/bin/python -m translations.build_locale de

`english.po` wird bei jedem Build neu aus dem Korpus erzeugt und enthält **alle** Meldungen: die
Aufgabentexte (in diesem Fork schon deutsch), die Kapiteltitel und die Oberfläche. Diese Fassung
übernimmt alles davon und ersetzt nur, was in `ui_<sprache>.json` steht. So bleibt die englische
Auslieferung jederzeit möglich -- sie ist dieselbe Software mit `EIDL_LANG=en`.

`core/translation.py` bricht ab, wenn eine Meldung in der Sprachdatei fehlt (die Prüfung
`result == msgid`). Deshalb wird nichts weggelassen, sondern unübersetztes bleibt englisch stehen --
und das Skript nennt beim Bauen, was noch englisch ist, damit es nicht still so bleibt.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import polib

HIER = Path(__file__).parent
# Das ist die Oberfläche: was hier fehlt, sieht die studierende Person auf Englisch.
OBERFLAECHE = ("frontend.", "misc_terms.", "linting_messages.", "output_predictions.")


def baue(sprache: str) -> int:
    quelle = HIER / "english.po"
    if not quelle.exists():
        raise SystemExit(f"{quelle} fehlt -- erst `python -m translations.generate_po_file`")
    uebersetzungen = json.loads((HIER / f"ui_{sprache}.json").read_text())

    po = polib.pofile(str(quelle), wrapwidth=120)
    ersetzt, offen, unbekannt = 0, [], set(uebersetzungen)
    for eintrag in po:
        unbekannt.discard(eintrag.msgid)
        if eintrag.msgid in uebersetzungen:
            neu = uebersetzungen[eintrag.msgid]
            # Die Zeilenstruktur muss stehen bleiben: `frontend_terms()` entscheidet an den
            # Zeilenumbrüchen, ob eine Meldung als Absatz oder als Satz gerendert wird.
            if ("\n" in neu) != ("\n" in eintrag.msgstr):
                raise SystemExit(f"{eintrag.msgid}: Zeilenumbrüche weichen vom Original ab")
            eintrag.msgstr = neu
            ersetzt += 1
        elif eintrag.msgid.startswith(OBERFLAECHE):
            offen.append(eintrag.msgid)

    ziel = HIER / "locales" / sprache / "LC_MESSAGES"
    ziel.mkdir(parents=True, exist_ok=True)
    po.save(str(ziel / "futurecoder.po"))
    po.save_as_mofile(str(ziel / "futurecoder.mo"))

    print(f"{sprache}: {ersetzt} von {len(po)} Meldungen übersetzt -> {ziel}")
    if unbekannt:
        raise SystemExit(f"{sprache}: {len(unbekannt)} Übersetzungen passen zu keiner Meldung: "
                         + ", ".join(sorted(unbekannt)[:5]))
    if offen:
        print(f"{sprache}: noch englisch, {len(offen)} Meldungen der Oberfläche:")
        for m in offen:
            print(f"    {m}")
    return len(offen)


if __name__ == "__main__":
    sys.exit(0 if baue(sys.argv[1] if len(sys.argv) > 1 else "de") >= 0 else 1)
