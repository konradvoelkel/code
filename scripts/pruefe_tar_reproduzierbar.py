#!/usr/bin/env python3
"""Prueft, dass im python_core-Tar kein Zeitstempel und kein Besitzer des Bauenden steht.

Hintergrund (Abhängigkeitsabbau, 16.11.2026): die 7,3-MB-Datei bekam in jedem Build einen
neuen sha256 -- am 16.11. fuenf verschiedene an einem Tag. Entpackt waren zwei Tars byteweise
dasselbe (`diff -rq`: null Unterschiede); verschieden waren genau 65 Byte, die mtimes von vier
Dateien, die jeder Lauf neu schreibt (`translations/codes.json`, `futurecoder.mo`,
`futurecoder.po`, `core/core_imports.txt`). Weil der sha256 im Dateinamen steht und der Name im
Frontend-Bundle, liess jeder Deploy alle Studierenden 7,3 MB nachweislich gleichen Inhalt neu
laden. `scripts/generate_static_files.py` setzt darum jetzt mtime fest und uid/gid auf 0.

Was diese Pruefung messen kann und was nicht: „zwei Laeufe ergeben dasselbe Tar" waere die
eigentliche Zusage, kostet aber einen zweiten Generierungslauf (45 Sekunden) -- das gehoert in die
Abnahme von Hand, nicht in jeden Build. Billig ist die Ursache: steht in *keiner* Kopfzeile des
gepackten Tars mehr ein Zeitstempel oder Besitzer, der vom Lauf abhaengt, dann kann der Lauf das
Tar auch nicht mehr veraendern. Genau das wird hier geprueft, Eintrag fuer Eintrag.

Der erwartete Zeitstempel steht hier **absichtlich als eigene Zahl** und wird nicht aus
`scripts.generate_static_files` importiert: ein Import wuerde jede Aenderung dort mitmachen --
auch `TAR_MTIME = time.time()` -- und die Pruefung wuerde weiter gruen melden. Sie soll
fehlschlagen, wenn der Wert dort wandert.

    python3 scripts/pruefe_tar_reproduzierbar.py                  # frontend/src/python_core.tar.load_by_url
    python3 scripts/pruefe_tar_reproduzierbar.py frontend/eidl  # das Tar im gebauten Baum

Rueckgabe 0 wenn alles stimmt, 1 mit Begruendung wenn nicht.
"""
from __future__ import annotations

import sys
import tarfile
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
STANDARD_TAR = HIER / "frontend" / "src" / "python_core.tar.load_by_url"

# Muss mit TAR_MTIME in scripts/generate_static_files.py uebereinstimmen -- aber von Hand, siehe
# Kopfkommentar. 2026-01-01 00:00:00 UTC.
ERWARTETER_MTIME = 1767225600
# Unter dieser Zahl ist etwas kaputt, nicht geaendert. Die Pruefung soll nicht gruen melden, weil
# sie ein fast leeres Tar durchgesehen hat.
#
# Diese Zahl ist am 16.11.2026 schon einmal falsch gewesen, am selben Tag, an dem sie geschrieben
# wurde: sie stand auf 500, weil das Tar damals 636 Eintraege hatte -- und brach den naechsten
# Build ab, weil Stufe G die 150 Dateien von `sentry_sdk` herausnahm und 486 uebrig blieben. Eine
# fest eingetragene Untergrenze misst nicht, ob das Tar heil ist, sondern nur, ob jemand die Zahl
# nachgezogen hat. Sie bleibt hier, weil sie den einen Fall abdeckt, um den es geht (ein fast
# leeres Tar), aber sie steht jetzt mit Abstand darunter: besser wäre ein Vergleich gegen die
# Pakete, die `core/core_imports.txt` nennt.
#
# Und noch einmal, am 20.11.2026: PyTorch kommt als eigenes Rad, rund 250 Dateien der vorigen
# Rechenumgebung fallen aus dem Tar, es bleiben 233 Eintraege. Die Grenze steht jetzt bei
# 150 -- weiter ein fast leeres Tar, kein geschrumpftes.
MINDESTENS_EINTRAEGE = 150


def finde_tar(argument: str | None) -> Path | None:
    """Ohne Argument das generierte Tar; mit Argument das im Ausgabebaum (Name enthaelt den Hash).

    Zeigt das Argument direkt auf eine Datei, wird die genommen -- damit laesst sich diese Pruefung
    gegen ein aufbewahrtes Tar halten, ohne den Arbeitsbaum anzufassen (so ist ihre Gegenprobe am
    16.11.2026 gelaufen).
    """
    if argument is None:
        return STANDARD_TAR if STANDARD_TAR.is_file() else None
    pfad = (HIER / argument).resolve()
    if pfad.is_file():
        return pfad
    treffer = sorted(pfad.glob("static/media/python_core.tar.*.load_by_url"))
    return treffer[0] if len(treffer) == 1 else None


def pax_kopfzeilen(tar_pfad: Path) -> tuple[int, int, int]:
    """(Kopfzeilen mit `mtime=`, Kopfzeilen insgesamt, ihr Platz in Byte).

    Laeuft das Tar strukturell durch -- Kopfzeile lesen, Groesse lesen, Datenbloecke
    ueberspringen -- und sieht damit nur echte Kopfzeilen an.

    Die erste Fassung dieser Pruefung hat das anders gemacht: sie klopfte jeden 512-Byte-Block
    darauf ab, ob an Stelle 156 ein `x` steht, und zaehlte so auch Dateiinhalte mit. Ihre Zahlen
    waren falsch (706 statt 636 Kopfzeilen im alten Tar, 70 statt 0 im neuen), und sie sind in
    dieser Form in die Doku gewandert, wo sie sich nicht mehr ausrechneten -- aufgefallen beim
    Nachrechnen in einer anderen Sitzung, nicht hier. Die *Aussage* war zufaellig richtig, und
    genau darum ist so eine Pruefung keine (16.11.2026).
    """
    rohe = tar_pfad.read_bytes()
    i = mit_mtime = insgesamt = platz = 0
    while i + 512 <= len(rohe):
        kopf = rohe[i:i + 512]
        if kopf == b"\0" * 512:  # Ende des Archivs, danach nur noch Auffuellung
            break
        groesse = int((kopf[124:136].rstrip(b"\0 ").decode(errors="replace") or "0"), 8)
        belegt = 512 + ((groesse + 511) // 512) * 512
        if kopf[156:157] in (b"x", b"g"):
            insgesamt += 1
            platz += belegt
            if b"mtime=" in rohe[i + 512:i + 512 + groesse]:
                mit_mtime += 1
        i += belegt
    return mit_mtime, insgesamt, platz


def befunde(tar_pfad: Path) -> tuple[list[str], int]:
    schlimm: list[str] = []
    with tarfile.open(tar_pfad) as tar:
        mitglieder = tar.getmembers()

    if len(mitglieder) < MINDESTENS_EINTRAEGE:
        schlimm.append(f"{tar_pfad.name} hat nur {len(mitglieder)} Eintraege (erwartet waren "
                       f"mindestens {MINDESTENS_EINTRAEGE}) -- hier ist etwas anderes kaputt, und "
                       f"diese Pruefung haette fast nichts durchgesehen.")

    for art, erwartet, hole in (
        ("mtime", ERWARTETER_MTIME, lambda m: m.mtime),
        ("uid", 0, lambda m: m.uid),
        ("gid", 0, lambda m: m.gid),
        ("uname", "", lambda m: m.uname),
        ("gname", "", lambda m: m.gname),
    ):
        abweichend = [m for m in mitglieder if hole(m) != erwartet]
        if abweichend:
            beispiele = ", ".join(f"{m.name} ({hole(m)!r})" for m in abweichend[:3])
            schlimm.append(
                f"{len(abweichend)} von {len(mitglieder)} Eintraegen haben {art} != {erwartet!r} "
                f"-- z.B. {beispiele}. Damit haengt der sha256 des Tars wieder davon ab, wann und "
                f"von wem gebaut wurde, und jeder Deploy laesst alle Studierenden 7,3 MB "
                f"unveraenderten Inhalt neu laden."
            )

    # Zweite, unabhaengige Spur derselben Ursache, und zugleich der Grund, warum das Tar seit dem
    # festen Zeitstempel kleiner ist: Python schreibt im PAX-Format (Vorgabe seit 3.8) fuer jeden
    # Eintrag mit gebrochenem mtime (os.stat liefert float) eine Zusatzkopfzeile `mtime=...` von
    # 1024 Byte. Vorher: 636, also eine pro Eintrag. Jetzt darf es keine geben.
    mit_mtime, _, _ = pax_kopfzeilen(tar_pfad)
    if mit_mtime:
        schlimm.append(f"{tar_pfad.name} enthaelt {mit_mtime} PAX-Zusatzkopfzeilen mit `mtime=`. "
                       f"Die schreibt Python fuer jeden Eintrag, dessen mtime gebrochen ist -- "
                       f"also fuer jeden, der direkt aus os.stat kommt. Je Eintrag 1 kB.")

    return schlimm, len(mitglieder)


def main(argv: list[str]) -> int:
    leise = "--leise" in argv
    pfade = [a for a in argv if not a.startswith("-")]
    argument = pfade[0] if pfade else None

    tar_pfad = finde_tar(argument)
    if tar_pfad is None:
        wo = argument or str(STANDARD_TAR.relative_to(HIER))
        print(f"pruefe_tar_reproduzierbar: kein python_core-Tar unter {wo} gefunden (oder mehr als "
              f"eines) -- nichts zu pruefen, und das ist ein Fehlschlag, nicht ein Freibrief.",
              file=sys.stderr)
        return 1

    schlimm, anzahl = befunde(tar_pfad)
    if schlimm:
        print("pruefe_tar_reproduzierbar: der Build wird abgebrochen.", file=sys.stderr)
        for satz in schlimm:
            print(f"  * {satz}", file=sys.stderr)
        return 1
    if not leise:
        print(f"pruefe_tar_reproduzierbar: alle {anzahl} Eintraege in {tar_pfad.name} tragen "
              f"mtime {ERWARTETER_MTIME}, uid/gid 0 und keinen Benutzernamen; keine "
              f"PAX-Zusatzkopfzeile mit mtime.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
