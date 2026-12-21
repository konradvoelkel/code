#!/usr/bin/env python3
"""Schreibt `eidl/eidl_corpus/skript_anker.py`: zu jeder Aufgabe die Stelle im Skript als Link.

    python3 eidl/erzeuge_skript_anker.py SKRIPT_BUILD
    # SKRIPT_BUILD: der Ordner `_build/site` des gebauten MyST-Skripts
    # (oder die Umgebungsvariable EIDL_SKRIPT_BUILD)

WARUM ES DAS GIBT (23.11.2026, erstes SEO-Audit, Befund 21). Jede Aufgabe nennt ihre Stelle im
Skript („Im Skript: Kapitel 5 „Tensoren“, Abschnitt „Die Batch-Achse“ …“), aber als Text: wer
nachlesen wollte, musste das Skript öffnen und suchen, und eine Suchmaschine sah keine Verbindung
zwischen den beiden Seiten. Das Skript ist eine MyST-Site; jede Überschrift hat dort einen festen
Anker, und `myst.xref.json` nennt sie alle samt Seite.

WARUM EINE ERZEUGTE DATEI und kein Nachschlagen beim Bauen: der Build dieses Repos soll nicht vom
Checkout eines anderen abhängen, und der Aufgabentext entsteht auch im Browser (`core/eidl_steps.py`
liegt im Python-Tar). Also wird die Zuordnung hier einmal ausgerechnet und eingecheckt; ändern sich
Überschriften im Skript, läuft dieses Skript neu.

Was verlinkt wird: der genannte Abschnitt, wenn es ihn als Überschrift gibt, sonst das Kapitel.
Verweise auf das Data-Science-Skript und Stellen ohne Kapitelnamen bleiben Text.
"""
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
from eidl_corpus import TASKS  # noqa: E402

_ort = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("EIDL_SKRIPT_BUILD")
if not _ort:
    sys.exit("erzeuge_skript_anker.py: Ordner `_build/site` des Skripts angeben "
             "(Argument oder EIDL_SKRIPT_BUILD)")
BUILD = Path(_ort)
NAVIGATION = json.loads((HIER.parent / "frontend/src/navigation.json").read_text(encoding="utf-8"))
SKRIPT = NAVIGATION["skript"].rstrip("/") + "/"
ZIEL = HIER / "eidl_corpus" / "skript_anker.py"


def text(knoten):
    if "value" in knoten:
        return knoten["value"]
    return "".join(text(k) for k in knoten.get("children", []))


def seiten():
    """Titel -> (Pfad der Seite, {Überschrift: Anker})."""
    verweise = json.loads((BUILD / "myst.xref.json").read_text(encoding="utf-8"))["references"]
    ergebnis = {}
    for v in verweise:
        if v["kind"] != "page":
            continue
        daten = json.loads((BUILD / v["data"].lstrip("/")).read_text(encoding="utf-8"))
        anker = {}

        def laufe(k):
            if k.get("type") == "heading" and k.get("identifier"):
                anker.setdefault(" ".join(text(k).split()), k["identifier"])
            for kind in k.get("children", []):
                laufe(kind)

        laufe(daten["mdast"])
        # Mit Schraegstrich am Ende (27.11.2026, zweites SEO-Audit): ohne ihn antwortet das Skript auf
        # jeden der rund 110 Links erst mit einer Weiterleitung (302 auf `…/tensoren/`).
        ergebnis[daten["frontmatter"].get("title")] = (v["url"].strip("/") + "/", anker)
    return ergebnis


def main():
    if not (BUILD / "myst.xref.json").exists():
        sys.exit(f"erzeuge_skript_anker.py: {BUILD}/myst.xref.json fehlt -- erst das Skript bauen (myst build --html).")
    s = seiten()
    zuordnung, abschnitt, kapitel = {}, 0, 0
    for t in TASKS:
        if not t.skript or t.skript.startswith("Data-Science"):
            continue
        k = re.search(r"Kapitel (?:\d+ )?„([^“]+)“", t.skript)
        if not k or k.group(1) not in s:
            continue
        pfad, anker = s[k.group(1)]
        a = re.search(r"Abschnitt „([^“]+)“", t.skript[k.end():])
        if a and a.group(1) in anker:
            zuordnung[t.id] = (f"„{a.group(1)}“", f"{pfad}#{anker[a.group(1)]}")
            abschnitt += 1
        else:
            zuordnung[t.id] = (f"„{k.group(1)}“", pfad)
            kapitel += 1
    try:
        stand = subprocess.run(["git", "-C", str(BUILD), "log", "-1", "--format=%h vom %cs"],
                               capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        stand = "ohne git-Stand"
    zeilen = [
        '"""Die Stelle im Skript zu jeder Aufgabe: Aufgaben-id -> (zitierter Name, Pfad samt Anker).',
        "",
        f"Erzeugt von `eidl/erzeuge_skript_anker.py` am {date.today().isoformat()} aus dem Skript-Build",
        f"({stand}). Nicht von Hand ändern; `core/eidl_steps.py` macht daraus Links.",
        '"""',
        f"SKRIPT = {SKRIPT!r}",
        "",
        "ANKER = {",
    ]
    zeilen += [f"    {i!r}: {w!r}," for i, w in sorted(zuordnung.items(), key=lambda x: [int(p) for p in x[0].split(".")])]
    zeilen += ["}", ""]
    ZIEL.write_text("\n".join(zeilen), encoding="utf-8")
    print(f"erzeuge_skript_anker.py: {abschnitt} Abschnitte und {kapitel} Kapitel verlinkt, "
          f"{len(TASKS) - abschnitt - kapitel} Aufgaben bleiben Text -> {ZIEL.relative_to(HIER.parent)}")


if __name__ == "__main__":
    main()
