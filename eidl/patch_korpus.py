#!/usr/bin/env python3
"""Schreibt Textänderungen aus einer JSON-Datei dauerhaft in die Korpusquellen.

Der Weg: auf der Seite `?mod=1`, Felder bearbeiten, „Exportieren“ -> `eidl_texte_*.json`. Diese Datei
kann man entweder als `eidl/texte.json` ablegen (dann überlagert sie der Build, nichts am Quelltext
ändert sich) oder hiermit festschreiben:

    eidl/patch_korpus.py --probe eidl_texte_2026-11-14.json   # nur zeigen, was sich ändern würde
    eidl/patch_korpus.py eidl_texte_2026-11-14.json           # schreiben

Geändert werden nur die Textfelder aus `eidl_corpus.TEXTFELDER`, und nur per `ast` gefundene
Literale im passenden `T(...)`-Aufruf. `signatur`, `ops`, `setup`, `ref` und `check` fasst dieses
Skript nicht an: eine Textänderung darf die Bewertung nicht verschieben.

Drei Sicherungen, in dieser Reihenfolge:

1. **Abgleich** (in `eidl_corpus.lies_aenderungen`). Jede Änderung trägt den Text, der im Browser
   bearbeitet wurde (`alt`). Steht im Korpus inzwischen etwas Drittes, bricht das Skript ab, statt
   eine neuere Fassung zu überschreiben (`--ohne-abgleich` hebt das auf). Steht dort schon der neue
   Text, ist nichts zu tun -- ein zweiter Lauf derselben Datei ist also harmlos.
2. **Parsen.** Die neue Fassung jeder Datei wird geparst, bevor irgendetwas geschrieben wird.
3. **Nachmessen.** Nach dem Schreiben importiert ein eigener Prozess den Korpus neu und vergleicht
   jedes geänderte Feld Zeichen für Zeichen mit dem, was in der JSON-Datei stand. Stimmt etwas
   nicht, werden alle Dateien zurückgesetzt. Ein Patch, der sich nicht nachmessen lässt, gilt als
   fehlgeschlagen.
"""
from __future__ import annotations

import argparse
import ast
import difflib
import json
import os
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
KORPUS = HIER / "eidl_corpus"
BREITE = 118  # wie der vorhandene Korpus: lange Zeilen, aber keine endlosen

# Wohin ein Feld kommt, das im Aufruf noch gar nicht steht (76 der 791 Felder sind leer). Hinter das
# erste dieser Argumente, das es gibt -- sonst hinter das letzte Argument überhaupt. Rein kosmetisch:
# `gegeben` liest sich neben `aufgabe` besser als hinter der Musterlösung.
ANKER = {
    "motivation": ("lernziel",),
    "skript": ("motivation", "lernziel"),
    "hinweise": ("skript", "motivation", "lernziel"),
    "aufgabe": ("setup", "signatur", "lernziel"),
    "gegeben": ("aufgabe", "setup", "signatur", "lernziel"),
}


# ---------- Literale erzeugen ----------

def _quote(s: str) -> str:
    """Zeichenkette als doppelt gequotetes Python-Literal, Umlaute bleiben Umlaute."""
    out = s.replace("\\", "\\\\").replace('"', '\\"')
    out = out.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
    return f'"{out}"'


def _wrap(s: str, spalte: int) -> list[str]:
    """Eine Zeichenkette als eine oder mehrere Literalzeilen (implizite Verkettung wie im Korpus).

    `spalte` ist die Spalte, in der das erste Anführungszeichen steht; Folgezeilen rücken genauso ein.
    Umgebrochen wird an Leerzeichen, und das Leerzeichen bleibt am Ende der Zeile -- verketten darf
    den Text nicht verändern.
    """
    ganz = _quote(s)
    if spalte + len(ganz) <= BREITE or " " not in s:
        return [ganz]
    platz = max(BREITE - spalte - 2, 40)  # -2 für die beiden Anführungszeichen
    # Stücke so schneiden, dass ihre Verkettung genau `s` ist: das Trennzeichen bleibt am Zeilenende.
    woerter = s.split(" ")
    stuecke, aktuell = [], ""
    for i, wort in enumerate(woerter):
        stueck = wort + (" " if i < len(woerter) - 1 else "")
        if aktuell and len(_quote(aktuell + stueck)) - 2 > platz:
            stuecke.append(aktuell)
            aktuell = stueck
        else:
            aktuell += stueck
    if aktuell:
        stuecke.append(aktuell)
    assert "".join(stuecke) == s, "der Umbruch hat den Text verändert"
    return [_quote(x) for x in stuecke]


def literal(wert, spalte: int) -> str:
    """Python-Literal für einen Feldwert, eingerückt auf `spalte`."""
    einzug = " " * spalte
    if isinstance(wert, str):
        return f"\n{einzug}".join(_wrap(wert, spalte))
    if isinstance(wert, list):
        if not wert:
            return "[]"
        teile = []
        for element in wert:
            teile.append(f"\n{einzug} ".join(_wrap(element, spalte + 1)))
        return "[" + (",\n" + einzug + " ").join(teile) + "]"
    raise TypeError(f"kein Literal für {type(wert).__name__}")


# ---------- Quellen finden ----------

class Stelle:
    """Ein `T(...)`-Aufruf im Quelltext, mit den Spannen seiner Schlüsselwortargumente."""

    def __init__(self, datei: Path, aufruf: ast.Call):
        self.datei = datei
        self.aufruf = aufruf
        self.kw = {k.arg: k for k in aufruf.keywords if k.arg}

    def wert(self, feld: str):
        """Der Wert im Quelltext -- oder None, wenn das Feld dort nicht steht."""
        k = self.kw.get(feld)
        if k is None:
            return None
        try:
            return ast.literal_eval(k.value)
        except ValueError as e:
            raise SystemExit(f"{self.datei.name}: {feld} ist kein Literal ({e}); hier muss man von Hand ran.")


def stellen() -> dict[str, Stelle]:
    gefunden: dict[str, Stelle] = {}
    for datei in sorted(KORPUS.glob("w*.py")):
        baum = ast.parse(datei.read_text(encoding="utf-8"), filename=str(datei))
        for knoten in ast.walk(baum):
            if not (isinstance(knoten, ast.Call) and isinstance(knoten.func, ast.Name) and knoten.func.id == "T"):
                continue
            s = Stelle(datei, knoten)
            kid = s.wert("id")
            if isinstance(kid, str):
                gefunden[kid] = s
    return gefunden


def wie_im_quelltext(stelle: "Stelle", a: dict):
    """Der Wert im Quelltext, normalisiert auf den Typ der Änderung (fehlendes Feld -> "" bzw. [])."""
    w = stelle.wert(a["feld"])
    if isinstance(a["neu"], list):
        return list(w) if w else []
    return w or ""


def _einzug_der_argumente(quelle: str, aufruf: ast.Call) -> int:
    """Wie weit die Folgezeilen eines `T(...)`-Aufrufs eingerückt sind (für neu eingefügte Felder)."""
    zeilen = quelle.splitlines()
    einzuege = [len(z) - len(z.lstrip())
                for z in zeilen[aufruf.lineno:aufruf.end_lineno] if z.strip()]
    return min(einzuege) if einzuege else 2


# ---------- Patchen ----------

def _offset(quelle: str, zeile: int, spalte: int) -> int:
    """Zeichenposition in `quelle` aus ast-Koordinaten (Zeile 1-basiert, Spalte in Bytes von utf-8)."""
    start = 0
    for _ in range(zeile - 1):
        start = quelle.index("\n", start) + 1
    rest = quelle[start:]
    return start + len(rest.encode("utf-8")[:spalte].decode("utf-8"))


def baue_neue_quellen(aenderungen: list[dict], gefunden: dict[str, Stelle]) -> dict[Path, str]:
    """Die neuen Dateiinhalte, ohne etwas zu schreiben."""
    pro_datei: dict[Path, list[tuple[int, int, str]]] = {}
    for a in aenderungen:
        s = gefunden[a["id"]]
        quelle = s.datei.read_text(encoding="utf-8")
        k = s.kw.get(a["feld"])
        if k is not None:
            von = _offset(quelle, k.value.lineno, k.value.col_offset)
            bis = _offset(quelle, k.value.end_lineno, k.value.end_col_offset)
            text = literal(a["neu"], von - quelle.rfind("\n", 0, von) - 1)
        else:
            # Feld steht nicht im Aufruf: hinter den Anker, sonst hinter das letzte Argument.
            anker = next((s.kw[n] for n in ANKER.get(a["feld"], ()) if n in s.kw), None)
            anker = anker or max(s.aufruf.keywords, key=lambda k2: (k2.value.end_lineno, k2.value.end_col_offset))
            von = bis = _offset(quelle, anker.value.end_lineno, anker.value.end_col_offset)
            einzug = _einzug_der_argumente(quelle, s.aufruf)
            text = f",\n{' ' * einzug}{a['feld']}=" + literal(a["neu"], einzug + len(a["feld"]) + 1)
        pro_datei.setdefault(s.datei, []).append((von, bis, text))

    neue: dict[Path, str] = {}
    for datei, stuecke in pro_datei.items():
        quelle = datei.read_text(encoding="utf-8")
        for von, bis, text in sorted(stuecke, reverse=True):  # von hinten, damit Positionen gelten
            quelle = quelle[:von] + text + quelle[bis:]
        try:
            ast.parse(quelle, filename=str(datei))
        except SyntaxError as e:
            raise SystemExit(f"{datei.name}: die neue Fassung parst nicht ({e}). Nichts geschrieben.")
        neue[datei] = quelle
    return neue


def nachmessen(aenderungen: list[dict]) -> list[str]:
    """Importiert den Korpus in einem eigenen Prozess und vergleicht die geänderten Felder."""
    # `-I`: ohne das Umfeld dieses Aufrufs, damit die Messung nicht von PYTHONPATH oder einer
    # gesetzten EIDL_TEXTE abhängt. Beides wird deshalb hier ausdrücklich gesetzt.
    programm = (
        "import json,os,sys\n"
        "os.environ['EIDL_TEXTE']=''\n"
        f"sys.path[:0]=[{str(HIER)!r}]\n"
        "from eidl_corpus import TASKS\n"
        "nach_id={t.id:t for t in TASKS}\n"
        "aenderungen=json.load(sys.stdin)\n"
        "schlecht=[]\n"
        "for a in aenderungen:\n"
        "    t=nach_id.get(a['id'])\n"
        "    ist=getattr(t,a['feld']) if t else None\n"
        "    if t is None: schlecht.append(f\"{a['id']}: steht nach dem Patch nicht mehr im Korpus\")\n"
        "    elif (list(ist) if isinstance(a['neu'],list) else ist) != a['neu']:\n"
        "        schlecht.append(f\"{a['id']}/{a['feld']}: im Korpus steht etwas anderes als in der JSON-Datei\")\n"
        "print(json.dumps(schlecht))\n"
    )
    fertig = subprocess.run([sys.executable, "-I", "-c", programm], input=json.dumps(aenderungen),
                            capture_output=True, text=True, cwd=HIER.parent)
    if fertig.returncode != 0:
        return [f"der Korpus lässt sich nach dem Patch nicht importieren:\n{fertig.stderr.strip()}"]
    return json.loads(fertig.stdout.strip().splitlines()[-1])


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("json", type=Path, help="Exportdatei aus ?mod=1 (Format eidl-texte/1)")
    p.add_argument("--probe", action="store_true", help="nur den Diff zeigen, nichts schreiben")
    p.add_argument("--ohne-abgleich", action="store_true",
                   help="`alt` nicht gegen den Quelltext prüfen (überschreibt auch neuere Fassungen)")
    args = p.parse_args()

    # Ohne Überlagerung importieren: gepatcht wird der Quelltext, nicht das Ergebnis einer texte.json.
    os.environ["EIDL_TEXTE"] = ""
    sys.path[:0] = [str(HIER)]
    import eidl_corpus

    try:
        aenderungen = eidl_corpus.lies_aenderungen(args.json, abgleich=not args.ohne_abgleich)
    except ValueError as e:
        print(f"abgebrochen: {e}", file=sys.stderr)
        return 2
    if not aenderungen:
        print("keine Änderungen in der Datei")
        return 0

    gefunden = stellen()
    fehlt = sorted({a["id"] for a in aenderungen} - set(gefunden))
    if fehlt:
        print(f"abgebrochen: kein T(...)-Aufruf für {', '.join(fehlt)}", file=sys.stderr)
        return 2

    # Was im Quelltext schon so steht, ist keine Änderung -- sonst stünde es als Diff-Rauschen da.
    vorhanden = len(aenderungen)
    aenderungen = [a for a in aenderungen if wie_im_quelltext(gefunden[a["id"]], a) != a["neu"]]
    if len(aenderungen) < vorhanden:
        print(f"{vorhanden - len(aenderungen)} von {vorhanden} Änderung(en) stehen so schon im Korpus "
              f"-- übersprungen.")
    if not aenderungen:
        return 0

    neue = baue_neue_quellen(aenderungen, gefunden)
    for datei, inhalt in sorted(neue.items()):
        alt = datei.read_text(encoding="utf-8")
        diff = difflib.unified_diff(alt.splitlines(True), inhalt.splitlines(True),
                                    f"a/{datei.name}", f"b/{datei.name}")
        sys.stdout.writelines(diff)
    if args.probe:
        print(f"\n--probe: nichts geschrieben ({len(aenderungen)} Änderung(en) in {len(neue)} Datei(en))")
        return 0

    vorher = {datei: datei.read_text(encoding="utf-8") for datei in neue}
    for datei, inhalt in neue.items():
        datei.write_text(inhalt, encoding="utf-8")
    schlecht = nachmessen(aenderungen)
    if schlecht:
        for datei, inhalt in vorher.items():
            datei.write_text(inhalt, encoding="utf-8")
        print("abgebrochen und zurückgesetzt -- das Nachmessen hat nicht gestimmt:", file=sys.stderr)
        for zeile in schlecht:
            print(f"  - {zeile}", file=sys.stderr)
        return 3
    print(f"\n{len(aenderungen)} Änderung(en) in {len(neue)} Datei(en) geschrieben und nachgemessen.")
    print("Jetzt neu bauen. Liegt noch eine eidl/texte.json mit denselben Änderungen, kann sie weg.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
