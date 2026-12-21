#!/usr/bin/env python3
"""Ersetzt in einer Korpusdatei nur die sichtbaren Felder der T(...)-Aufrufe (seit dem 27.11.2026).

    python3 eidl/kapitel_umschreiben.py eidl/eidl_corpus/wN_*.py NEU.py

NEU.py definiert `NEU = {id: dict(titel, skript, aufgabe, vorlage, hinweise, aufloesung, torch[, ref])}`
und optional `KOPF`, den neuen Modul-Docstring samt Anfuehrungszeichen.

WARUM ES DAS GIBT. Beim Umschreiben von Kapitel 2 ins Format „Frage, Gerüst, Auflösung“
(Maßstab für Aufgabentexte) wurde die Datei von Hand neu geschrieben; Quelle und Lernziel kamen dabei aus
dem Gedaechtnis statt aus dem Korpus, und ein Hilfsskript zum Zurueckholen behandelte die
Spaltenpositionen von `ast` als Zeichen -- es sind UTF-8-Bytes, bei Umlauten verrutschte alles. Dieses
Skript uebernimmt deshalb alles, was nicht sichtbar ist, woertlich per `ast.get_source_segment`
(zeichengenau): quelle, lernziel, ops, signatur, setup, ref (ausser NEU nennt ein eigenes), check, rtol,
atol. motivation und gegeben fallen weg. Ersetzt werden ganze Zeilen (lineno/end_lineno), nie Spalten;
vor dem Schreiben wird der neue Quelltext kompiliert.
"""
import ast
import runpy
import sys

pfad, neu_pfad = sys.argv[1], sys.argv[2]
src = open(pfad, encoding="utf-8").read()
NEU = runpy.run_path(neu_pfad)["NEU"]
KOPF = runpy.run_path(neu_pfad).get("KOPF")
baum = ast.parse(src)
zeilen = src.splitlines(keepends=True)
UEBERNEHMEN = ("quelle", "lernziel", "ops", "signatur", "setup", "ref", "check", "rtol", "atol")


def lit(s, einzug):
    """Ein String als implizit verkettete Python-Literale: je Textzeile, lange Zeilen an Leerzeichen
    bei etwa 90 Zeichen geteilt. Zusammengesetzt ergibt es genau den Ausgangsstring."""
    def esc(t):
        return t.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    stuecke = []
    zeilen_ = s.split("\n")
    for i, z in enumerate(zeilen_):
        ende = "\n" if i < len(zeilen_) - 1 else ""
        woerter = z.split(" ")
        aktuell = ""
        for j, w in enumerate(woerter):
            sep = " " if j < len(woerter) - 1 else ""
            if aktuell and len(aktuell) + len(w) > 90:
                stuecke.append(aktuell)
                aktuell = ""
            aktuell += w + sep
        stuecke.append(aktuell + ende)
    stuecke = [x for x in stuecke if x != ""] or [""]
    # kurze Zeilen (Code) zusammenfassen, solange es lesbar bleibt
    zusammen = []
    for x in stuecke:
        if zusammen and len(zusammen[-1]) + len(x) <= 90 and zusammen[-1].endswith("\n") and "\n" in x and len(x) < 40:
            zusammen[-1] += x
        else:
            zusammen.append(x)
    return ("\n" + " " * einzug).join(f'"{esc(z)}"' for z in zusammen)


def liste(werte, einzug):
    innen = (",\n" + " " * (einzug + 1)).join(lit(w, einzug + 1) for w in werte)
    return "[" + innen + "]"


ersatz = []
for knoten in baum.body:
    if not (isinstance(knoten, ast.Expr) and isinstance(knoten.value, ast.Call)
            and getattr(knoten.value.func, "id", "") == "T"):
        continue
    kw = {a.arg: a.value for a in knoten.value.keywords}
    tid = ast.literal_eval(kw["id"])
    if tid not in NEU:
        continue
    n = NEU[tid]
    teile = [f'T(id="{tid}", welt=W, titel={lit(n["titel"], 10)},']
    for f in ("quelle", "lernziel"):
        teile.append(f"  {f}={ast.get_source_segment(src, kw[f])},")
    teile.append(f"  skript={lit(n['skript'], 9)},")
    teile.append(f"  aufgabe={lit(n['aufgabe'], 10)},")
    teile.append(f"  vorlage={lit(n['vorlage'], 10)},")
    teile.append(f"  hinweise={liste(n['hinweise'], 11)},")
    teile.append(f"  aufloesung={lit(n['aufloesung'], 13)},")
    for f in ("ops", "signatur", "setup", "check", "rtol", "atol"):
        if f in kw:
            teile.append(f"  {f}={ast.get_source_segment(src, kw[f])},")
    if "ref" in n:
        teile.append(f"  ref={n['ref']},")
    elif "ref" in kw:
        teile.append(f"  ref={ast.get_source_segment(src, kw['ref'])},")
    teile.append(f"  torch={lit(n['torch'], 8)},")
    teile.append("  hinweiskette=True)\n")
    ersatz.append((knoten.lineno, knoten.end_lineno, "\n".join(teile)))

for anfang, ende, text in sorted(ersatz, reverse=True):
    zeilen[anfang - 1:ende] = [text]
neu_src = "".join(zeilen)
if KOPF:
    erste = neu_src.index('"""', 3) + 3
    neu_src = KOPF + neu_src[erste:]
compile(neu_src, pfad, "exec")
open(pfad, "w", encoding="utf-8").write(neu_src)
print(f"{pfad}: {len(ersatz)} Aufgaben ersetzt, von {len(NEU)} verlangt")
