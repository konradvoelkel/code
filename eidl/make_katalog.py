#!/usr/bin/env python3
"""Erzeugt eine Übersicht (Markdown-Tabellen) aus dem Korpus, dem Quellen-Inventar und den Ergebnis-JSONs.

    .venv/bin/python eidl/make_katalog.py [ZIEL]     # ZIEL: eine Markdown-Datei, sonst die Ausgabe

Die Ausgabe ist eine Arbeitsnotiz und liegt seit dem 27.11.2026 nicht mehr im Repository; wohin sie
geschrieben wird, steht in `main()`."""
from __future__ import annotations

import collections
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from eidl_corpus import TASKS  # noqa: E402
from eidl_corpus.quellen import QUELLEN  # noqa: E402

ERG = HERE / "ergebnisse"


def lade(name):
    p = ERG / name
    if not p.exists():
        return {}, {}
    d = json.loads(p.read_text())
    return {r["id"]: r for r in d["ergebnisse"]}, d


def zelle(r):
    if not r:
        return "–"
    if r["status"] == "ok":
        return f"✓ {r['sekunden']:.2f}"
    return "✗"


def md_escape(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def main():
    ref, ref_meta = lade("torch_referenz.json")

    zeilen = ["# EiDL-Aufgabenkorpus – Übersicht", "",
              "Automatisch erzeugt von `make_katalog.py` aus `eidl_corpus/` und `ergebnisse/torch_referenz.json` "
              "(`test_korpus.py --json`). Spalte *PyTorch s*: Laufzeit der Musterlösung samt Grader in Sekunden, "
              f"gemessen mit {ref_meta.get('backend', 'PyTorch')} unter Python {ref_meta.get('python', '?')}.", ""]

    # Zusammenfassung je Welt
    per = collections.OrderedDict()
    for t in TASKS:
        p = per.setdefault(t.welt, collections.Counter())
        p["n"] += 1
        p["ok"] += bool(ref.get(t.id, {}).get("status") == "ok")
    zeilen += ["## Zusammenfassung je Welt", "",
               "| Welt | Aufgaben | Musterlösung besteht |",
               "|---|---:|---:|"]
    tot = collections.Counter()
    for w, p in per.items():
        tot.update(p)
        zeilen.append(f"| {w} | {p['n']} | {p['ok'] if ref else '–'} |")
    zeilen.append(f"| **Summe** | **{tot['n']}** | **{tot['ok'] if ref else '–'}** |")
    zeilen.append("")

    zeilen += ["## Aufgabenkorpus (Coding-Steps)", "",
               "| ID | Titel | Quelle | Lernziel | Ops | Signatur (Grader) | PyTorch s |",
               "|---|---|---|---|---|---|---:|"]
    welt = None
    for t in TASKS:
        if t.welt != welt:
            welt = t.welt
            zeilen.append(f"| **{welt}** |||||| ")
        zeilen.append("| " + " | ".join(md_escape(x) for x in [
            t.id, t.titel, t.quelle, t.lernziel, ", ".join(f"`{o}`" for o in t.ops), t.signatur,
            zelle(ref.get(t.id))]) + " |")
    zeilen.append("")

    zeilen += ["## Quellen-Inventar", "",
               "Alle gesichteten Aufgaben aus Übungsblättern 0–5, den „Übung“-Abschnitten des Skripts und den Vorlesungs-Notebooks, "
               "mit ihrer Abbildung auf den Korpus. Der Assessment-Center-Katalog (`assess`, Kurs `eidl`, 230 Konzepte, "
               "~950 MC-Fragen) dient als Lernziel-Graph und für die Schwierigkeitsstaffelung.", "",
               "| Quelle | Aufgabe | Art | Inhalt | Coding-Steps | Bemerkung |", "|---|---|---|---|---|---|"]
    arten = collections.Counter()
    for q, a, art, inhalt, ids, bem in QUELLEN:
        arten[art] += 1
        zeilen.append("| " + " | ".join(md_escape(x) for x in [q, a, art, inhalt, ", ".join(ids) or "–", bem]) + " |")
    abgedeckt = sum(bool(ids) for *_, ids, _ in QUELLEN)
    zeilen += ["", f"{len(QUELLEN)} Quellaufgaben ({', '.join(f'{k}: {v}' for k, v in arten.most_common())}); "
               f"{abgedeckt} davon haben mindestens einen Coding-Step.", ""]
    if len(sys.argv) < 2:
        print("\n".join(zeilen))
        return
    ziel = pathlib.Path(sys.argv[1])
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text("\n".join(zeilen))
    print(f"{ziel} geschrieben: {len(TASKS)} Aufgaben, {len(QUELLEN)} Quellaufgaben", file=sys.stderr)


if __name__ == "__main__":
    main()
