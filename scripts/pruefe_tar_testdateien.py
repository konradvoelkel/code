#!/usr/bin/env python3
"""Prueft, dass im ausgelieferten python_core-Tar keine Testsuite eines Fremdpakets liegt.

Hintergrund (Abhängigkeitsabbau §L, 16.11.2026): `pyflakes/test/` lag mit 16 Eintraegen und
193,0 kB im Tar -- zwei Drittel des Pakets --, dazu `markdown/test_tools.py` mit 8,5 kB. Zusammen
3,8 % des entpackten Tars, geladen von jeder Studierenden, aufgerufen von niemandem. Gefunden
wurde das nebenbei, beim Anheben von pyflakes (§K), und nicht von einer Pruefung.

`scripts/generate_static_files.py` zaehlt die beiden Pfade jetzt ausdruecklich in `tarfile_filter`
auf -- ausdruecklich und nicht als Muster, weil ein Muster wie `*/test*` auch ein importiertes
Modul traefe, das zufaellig so heisst (`test_tools.py` hat genau diese Form). Diese Pruefung ist
die andere Haelfte davon: sie sucht **breit** und bricht ab, wenn etwas durchkommt. Ein neues Paket
mit eigener Testsuite laesst damit den Build fehlschlagen, statt still 200 kB mitzuliefern.

Was sie nicht kann: sagen, ob eine gefundene Datei entbehrlich ist. Das sagt
`eidl/pyodide/test_core_tar.mjs` (114 Schritte in echtem Pyodide). Wer hier einen Treffer sieht,
prueft erst, ob das Modul importiert wird, und ergaenzt dann die Liste im Filter.

    python3 scripts/pruefe_tar_testdateien.py                  # frontend/src/python_core.tar.load_by_url
    python3 scripts/pruefe_tar_testdateien.py frontend/eidl  # das Tar im gebauten Baum

Rueckgabe 0 wenn nichts drin ist, 1 mit Begruendung und Pfadliste, wenn doch.
"""
from __future__ import annotations

import re
import sys
import tarfile
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
STANDARD_TAR = HIER / "frontend" / "src" / "python_core.tar.load_by_url"

# Breit gesucht: Verzeichnisse `test`, `tests`, `testing`, Dateien `test_*.py`, `*_test.py`,
# `conftest.py`. Lieber ein Treffer zu viel -- ein Treffer kostet eine Zeile im Filter oder eine
# Zeile hier, ein uebersehenes Paket kostet 200 kB bei jeder Studierenden.
MUSTER = re.compile(r"(^|/)(tests?|testing|conftest\.py|test_[^/]*|[^/]*_test\.py)(/|$)")

# Was trotz Treffer bleiben darf, mit Begruendung. Leer, und das ist das Ziel: steht hier etwas,
# liefern wir eine Testdatei aus und haben uns entschieden, es zu tun.
ERLAUBT: dict[str, str] = {}


def finde_tar(argument: str | None) -> Path | None:
    """Ohne Argument das generierte Tar; mit Argument das im Ausgabebaum (Name enthaelt den Hash)."""
    if argument is None:
        return STANDARD_TAR if STANDARD_TAR.is_file() else None
    pfad = (HIER / argument).resolve()
    if pfad.is_file():
        return pfad
    treffer = sorted(pfad.glob("static/media/python_core.tar.*.load_by_url"))
    return treffer[0] if len(treffer) == 1 else None


def befunde(tar_pfad: Path) -> tuple[list[tarfile.TarInfo], int, int]:
    """(Treffer, Eintraege insgesamt, Bytes insgesamt entpackt)."""
    with tarfile.open(tar_pfad) as tar:
        mitglieder = tar.getmembers()
    treffer = [
        m for m in mitglieder
        if MUSTER.search(m.name) and m.name not in ERLAUBT
    ]
    return treffer, len(mitglieder), sum(m.size for m in mitglieder)


def main(argv: list[str]) -> int:
    leise = "--leise" in argv
    pfade = [a for a in argv if not a.startswith("-")]
    tar_pfad = finde_tar(pfade[0] if pfade else None)
    if tar_pfad is None:
        wo = (pfade[0] if pfade else str(STANDARD_TAR.relative_to(HIER)))
        print(f"pruefe_tar_testdateien: kein python_core-Tar unter {wo} gefunden (oder mehr als "
              f"eines) -- nichts zu pruefen, und das ist ein Fehlschlag, nicht ein Freibrief.",
              file=sys.stderr)
        return 1

    treffer, anzahl, bytes_gesamt = befunde(tar_pfad)
    if treffer:
        gross = sum(m.size for m in treffer)
        print(f"pruefe_tar_testdateien: der Build wird abgebrochen -- {len(treffer)} Eintraege im "
              f"ausgelieferten Tar sehen nach einer Testsuite aus "
              f"({gross / 1024:.1f} kB, {gross / bytes_gesamt * 100:.1f} % des entpackten Tars). "
              f"Die laedt jede Studierende mit herunter.", file=sys.stderr)
        for m in sorted(treffer, key=lambda m: -m.size):
            print(f"  * {m.size:8d}  {m.name}", file=sys.stderr)
        print("  Pruefen, ob das Modul importiert wird. Wenn nicht: den Pfad in "
              "`tarfile_filter` (scripts/generate_static_files.py) aufnehmen. Wenn doch: hier in "
              "ERLAUBT eintragen, mit Begruendung.", file=sys.stderr)
        return 1

    if not leise:
        print(f"pruefe_tar_testdateien: keine Testsuite in {tar_pfad.name} "
              f"({anzahl} Eintraege, {bytes_gesamt / 1024:.1f} kB entpackt durchgesehen).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
