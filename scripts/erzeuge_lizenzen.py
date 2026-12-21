#!/usr/bin/env python3
"""Sammelt die Lizenztexte der ausgelieferten Python-Pakete nach <DIST>/LIZENZEN.txt.

    python3 scripts/erzeuge_lizenzen.py [DIST]      # Vorgabe: dist

Warum es diese Datei gibt (Abhängigkeitsabbau, Abschnitt „Lizenztexte", 16.11.2026): das
ausgelieferte `python_core.tar` enthielt 486 Eintraege aus 16 fremden Paketen und **keinen
einzigen Lizenztext**. `tarfile_filter` in `scripts/generate_static_files.py` packt die
Paketverzeichnisse aus `site-packages`, die Lizenzdateien liegen bei Raedern aber in
`<paket>-<fassung>.dist-info/` -- und dieses Verzeichnis wandert nicht mit. MIT („shall be
included in all copies"), BSD und Apache-2.0 verlangen den Hinweis bei Weitergabe; weitergegeben
wird hier an Studierende. Das npm-Buendel macht es richtig: webpack legt
`main.<hash>.js.LICENSE.txt` daneben, und die Datei wird ausgeliefert. Dies ist dasselbe fuer die
Python-Seite.

Die Liste der Pakete kommt **aus dem gebauten Tar**, nicht aus einer Aufzaehlung in dieser Datei:
ein neu ausgeliefertes Paket ist damit automatisch mitgemeint. Ein Oberverzeichnis, das sich
weder einem `dist-info` in `site-packages` noch einer Quelle im Repo zuordnen laesst, bricht den
Lauf ab -- Raten waere hier das Gegenteil von Pruefen.

Kommt ein Paket ohne Lizenztext (das Rad bringt keinen mit), sucht dieses Skript in
`deploy/lizenztexte/`:

  * `<verteilung>.txt`            -- der Volltext, von Hand aus dem Projektarchiv geholt
  * `<verteilung>.ohne-volltext.md` -- die begruendete Ausnahme: was das Projekt sagt, wo der
                                     Text liegt, warum er hier nicht mitkommt

Findet es keines von beiden, bricht es ab und sagt, welche Datei fehlt. Eine Ausnahme ist damit
immer eine eingecheckte Entscheidung und nie ein stilles Weglassen.

Geprueft wird das Ergebnis von `scripts/pruefe_lizenzen.py` gegen dasselbe Tar.
"""
from __future__ import annotations

import json
import re
import sys
import tarfile
import zipfile
from fnmatch import fnmatch
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
# Die Fassung steht nicht als Zahl da: `scripts/eidl_build.sh` legt die venv an, und mit
# Pyodide 314 ist sie am 19.11.2026 von 3.12 auf 3.14 gewechselt. Eine fest eingetragene
# Zahl haette den Build abgebrochen mit der Meldung, ein Paket sei nicht zuzuordnen --
# also mit einer Aussage ueber die Lieferkette, wo nur ein Pfad falsch war. Genau das ist
# an diesem Tag passiert.
def _site_packages() -> Path:
    treffer = sorted((HIER / ".venv" / "lib").glob("python3.*/site-packages"))
    if len(treffer) != 1:
        raise SystemExit(
            f"{Path(__file__).name}: in .venv/lib liegen {len(treffer)} site-packages"
            f" ({[t.parent.name for t in treffer]}). Erwartet ist genau eines; die venv"
            " gehoert dem Build (scripts/eidl_build.sh legt sie an).")
    return treffer[0]


SITE_PACKAGES = _site_packages()
HANDTEXTE = HIER / "deploy" / "lizenztexte"

# Oberverzeichnisse im Tar, die aus diesem Repo stammen. Nicht als Liste gepflegt, sondern
# gesucht: `core/` und `translations/` liegen in der Wurzel, alles aus EIDL_EXTRA unter `eidl/`.
# Ein Name, der hier *und* in site-packages auftaucht, ist zweideutig und
# bricht ab.
EIGENE_ORTE = (Path("."), Path("eidl"))

# Eine Datei gilt als Lizenztext, wenn ihr Name so anfaengt. `AUTHORS` steht nicht hier: es ist
# kein Lizenztext, wird aber mitgenommen, wenn das METADATA es unter `License-File` nennt
# (Pygments tut das, und sein BSD-Text verweist auf „the Pygments team").
LIZENZNAME = re.compile(r"(?i)^(licen[cs]e|copying|notice)")

TRENNER = "=" * 78


def fehler(*zeilen: str) -> None:
    for z in zeilen:
        print(f"erzeuge_lizenzen: {z}", file=sys.stderr)
    sys.exit(1)


def finde_tar(dist: Path) -> Path:
    treffer = sorted((dist / "eidl" / "static" / "media").glob("python_core.tar.*.load_by_url"))
    if len(treffer) != 1:
        fehler(
            f"in {dist}/eidl/static/media/ liegen {len(treffer)} Dateien python_core.tar.*.load_by_url,"
            " erwartet genau eine -- ist der Baum gebaut?"
        )
    return treffer[0]


def oberverzeichnisse(tar_pfad: Path) -> list[str]:
    with tarfile.open(tar_pfad) as tar:
        return sorted({name.split("/")[0] for name in tar.getnames()})


def dist_infos_nach_oberverzeichnis() -> dict[str, list[Path]]:
    """Abbildung Oberverzeichnis -> dist-info, gelesen aus RECORD und top_level.txt.

    RECORD ist die belastbare Quelle (sie zaehlt die wirklich installierten Dateien auf);
    top_level.txt kommt dazu, weil manche Raeder es fuehren und RECORD bei Einzelmodulen
    (`astcheck.py`) sonst nur den Dateinamen mit Endung liefert.
    """
    abbildung: dict[str, set[Path]] = {}
    for di in sorted(SITE_PACKAGES.glob("*.dist-info")):
        namen: set[str] = set()
        top = di / "top_level.txt"
        if top.exists():
            namen |= {z.strip() for z in top.read_text().splitlines() if z.strip()}
        record = di / "RECORD"
        if record.exists():
            for zeile in record.read_text().splitlines():
                erster = zeile.split(",")[0].split("/")[0]
                if erster and not erster.endswith(".dist-info") and erster != "..":
                    namen.add(erster)
        for name in namen:
            abbildung.setdefault(name, set()).add(di)
    return {name: sorted(dis) for name, dis in abbildung.items()}


def eigene_quelle(name: str) -> Path | None:
    for ort in EIGENE_ORTE:
        pfad = HIER / ort / name
        if pfad.exists():
            return pfad.relative_to(HIER)
    return None


def lizenzangabe(di: Path) -> str:
    """Die Lizenz, wie das Paket sie selbst nennt -- Expression, Feld oder Classifier."""
    metadata = di / "METADATA"
    if not metadata.exists():
        return "(das Paket nennt keine Lizenz)"
    text = metadata.read_text(errors="replace")
    treffer = re.search(r"^License-Expression:[ \t]*(.+)$", text, re.M)
    if treffer:
        return treffer.group(1).strip()
    treffer = re.search(r"^License:[ \t]*(.+)$", text, re.M)
    if treffer and treffer.group(1).strip().upper() not in ("", "UNKNOWN"):
        return treffer.group(1).strip()
    klassen = re.findall(r"^Classifier: License ::[ \t]*(.+)$", text, re.M)
    if klassen:
        return " / ".join(k.strip() for k in klassen)
    return "(das Paket nennt keine Lizenz)"


def fassung(di: Path) -> str:
    return di.name.removesuffix(".dist-info").split("-", 1)[-1]


def verteilungsname(di: Path) -> str:
    return di.name.removesuffix(".dist-info").split("-", 1)[0]


def texte_eines_pakets(di: Path, oberverzeichnis: str) -> list[tuple[str, str]]:
    """(Herkunft, Inhalt) je Lizenztext: erst was METADATA nennt, dann was im Baum liegt."""
    gefunden: dict[Path, None] = {}

    metadata = di / "METADATA"
    if metadata.exists():
        for name in re.findall(r"^License-File:[ \t]*(.+)$", metadata.read_text(errors="replace"), re.M):
            for kandidat in (di / name.strip(), di / "licenses" / name.strip()):
                if kandidat.is_file():
                    gefunden[kandidat] = None
                    break

    for wurzel in (di, SITE_PACKAGES / oberverzeichnis):
        if not wurzel.is_dir():
            continue
        for pfad in sorted(wurzel.rglob("*")):
            if pfad.is_file() and LIZENZNAME.match(pfad.name):
                gefunden[pfad] = None

    return [
        (str(pfad.relative_to(SITE_PACKAGES)), pfad.read_text(errors="replace").rstrip() + "\n")
        for pfad in gefunden
    ]


def lies_handtext(pfad: Path) -> tuple[dict[str, str], str]:
    """Eine Datei aus deploy/lizenztexte/ in Kopfzeilen und Lizenztext trennen.

    Kopfzeilen stehen oben und beginnen mit `#`; Fortsetzungszeilen sind eingerueckt. Erlaubt
    sind `deckt`, `quelle`, `geholt`, `hinweis` -- die Herkunft eines von Hand geholten Textes
    gehoert zu ihm, sonst ist in einem halben Jahr nicht mehr zu sagen, woher er kam. Alles ab
    der ersten Zeile ohne `#` ist Lizenztext und wird woertlich weitergegeben.
    """
    kopf: dict[str, str] = {}
    zeilen = pfad.read_text(encoding="utf-8").splitlines()
    i = 0
    letzter: str | None = None
    while i < len(zeilen) and zeilen[i].startswith("#"):
        rest = zeilen[i][1:].strip()
        if ":" in rest and not rest.startswith(" "):
            schluessel, _, wert = rest.partition(":")
            schluessel = schluessel.strip().lower()
            if schluessel in ("deckt", "quelle", "geholt", "hinweis"):
                kopf[schluessel] = wert.strip()
                letzter = schluessel
                i += 1
                continue
        if letzter:
            kopf[letzter] = (kopf[letzter] + " " + rest).strip()
        i += 1
    return kopf, "\n".join(zeilen[i:]).strip("\n") + "\n"


def handtext(di: Path) -> tuple[str, dict[str, str], str] | None:
    """Volltext oder begruendete Ausnahme fuer eine Verteilung aus dem Tar."""
    stamm = verteilungsname(di).lower()
    for name in (f"{stamm}.txt", f"{stamm}.ohne-volltext.md"):
        pfad = HANDTEXTE / name
        if pfad.is_file():
            kopf, koerper = lies_handtext(pfad)
            return (f"deploy/lizenztexte/{name}", kopf, koerper)
    return None


def herkunftssatz(kopf: dict[str, str]) -> str:
    """Quelle, Datum und Hinweis als Prosa ueber den Text."""
    teile = []
    if kopf.get("hinweis"):
        teile.append(kopf["hinweis"])
    if kopf.get("quelle"):
        wann = f", geholt am {kopf['geholt']}" if kopf.get("geholt") else ""
        teile.append(f"Herkunft dieses Textes: {kopf['quelle']}{wann}.")
    return ("\n".join(zeilenumbruch(t) for t in teile) + "\n") if teile else ""


def zeilenumbruch(text: str, breite: int = 96) -> str:
    worte, zeilen, aktuell = text.split(), [], ""
    for wort in worte:
        if aktuell and len(aktuell) + 1 + len(wort) > breite:
            zeilen.append(aktuell)
            aktuell = wort
        else:
            aktuell = f"{aktuell} {wort}".strip()
    if aktuell:
        zeilen.append(aktuell)
    return "\n".join(zeilen)


KOPF = """\
LIZENZTEXTE DER MITGELIEFERTEN SOFTWARE
EiDL interaktiv -- interaktive Uebungen zur Vorlesung „Einfuehrung in Deep Learning“

Diese Seite laedt Python in den Browser. Dazu liefert sie fremde Software mit, und deren Lizenzen
-- MIT, BSD, Apache-2.0, MPL 2.0 und die PSF License -- verlangen, dass Lizenz- und
Urheberrechtshinweis bei der Weitergabe mitkommen. Das ist der Zweck dieser Datei: sie sammelt die
Volltexte, damit Sie sie an einer Stelle finden.

Vier Teile, in dieser Reihenfolge:

  1. die Python-Pakete in der Archivdatei, die der Browser beim ersten Start holt
     (`/eidl/static/media/python_core.tar.<hash>.load_by_url`)
  2. die Lernumgebung futurecoder und die Aufgaben dieser Seite
  3. das JavaScript-Buendel der Seite (die Lizenzhinweise der npm-Pakete, die der Build
     beim Buendeln mit Vite aufsammelt)
  4. die Python-Laufzeit: CPython als WebAssembly, bereitgestellt von Pyodide

Nichts davon ist hier eingetippt. Welche Pakete im Archiv liegen und welche Dateien die Laufzeit
ausmachen, liest der Build beim Erzeugen dieser Datei aus dem ausgelieferten Baum selbst; wo ein
Paket seinen Lizenztext nicht mitbringt, steht ueber dem Text, woher er geholt wurde und wann.

Eine Aufstellung in Prosa, mit Links zu den Projekten, steht auf der Seite „Über“ (/ueber/).
"""

SCHLUSS = """\
{trenner}
DIE PYTHON-LAUFZEIT: PYODIDE {pyodide_fassung} MIT CPYTHON {cpython_fassung}
{trenner}

Nicht jeder mitgelieferte Bestandteil ist ein Paket aus dem Archiv oben. Unter `/eidl/pyodide/`
liegt die Python-Laufzeit selbst: CPython als WebAssembly, bereitgestellt von Pyodide
(https://pyodide.org/, Projektarchiv https://github.com/pyodide/pyodide). Das sind
{pyodide_anzahl} Dateien, und fuer jede ist hier nachgesehen, woher ihr Lizenztext kommt:

{deckungstabelle}
{deckungstexte}"""


def pyodide_angaben(dist: Path) -> dict[str, object]:
    """Die Angaben zu `/eidl/pyodide/` aus dem Baum lesen, nicht eintippen.

    §E hat am 16.11.2026 gezeigt, warum: zwischen Pyodide 0.26.2 und 0.26.4 heissen die beiden
    Raeder **gleich** und haben andere Bytes -- ein Zwischenspeicher am Dateinamen lieferte darum
    die alten aus. Ein Dateiname, den hier jemand eintippt, hat dasselbe Problem eine Ebene
    hoeher: er steht dann in einem Rechtstext und niemand merkt, wenn er nicht mehr stimmt.
    """
    pyodide_dir = dist / "eidl" / "pyodide"
    if not pyodide_dir.is_dir():
        fehler(f"{pyodide_dir} fehlt -- dort liegt die Python-Laufzeit; ist der Baum gebaut?")
    dateien = sorted(p.name for p in pyodide_dir.iterdir() if p.is_file())

    paket = pyodide_dir / "package.json"
    sperre = pyodide_dir / "pyodide-lock.json"
    if not paket.is_file() or not sperre.is_file():
        fehler(f"{paket.name} oder {sperre.name} fehlt in {pyodide_dir}")
    paket_daten = json.loads(paket.read_text())
    sperr_daten = json.loads(sperre.read_text()).get("info", {})

    intern = interne_lizenzen(pyodide_dir)
    texte = deckungstexte()
    gedeckt, leerlaufend = deckung(dateien, texte)

    ungedeckt = [name for name in dateien if name not in intern and name not in gedeckt]
    if ungedeckt:
        fehler(
            f"unter {pyodide_dir} liegen Dateien, fuer die kein Lizenztext zustaendig ist:"
            f" {', '.join(ungedeckt)}.",
            "Entweder traegt die Datei ihren Text selbst (dann ist hier nichts zu tun), oder eine",
            "Datei in deploy/lizenztexte/pyodide/ muss sie in ihrer `# deckt:`-Zeile nennen.",
        )
    if leerlaufend:
        fehler(
            f"in deploy/lizenztexte/pyodide/ deckt {', '.join(leerlaufend)} keine einzige"
            f" ausgelieferte Datei mehr -- die `# deckt:`-Zeile zeigt ins Leere.",
            "Das heisst, der Baum hat sich geaendert und diese Angabe nicht; von Hand nachziehen.",
        )

    zeilen = []
    for name in dateien:
        if name in intern:
            zeilen.append(f"  {name}\n      traegt seinen Lizenztext selbst: {', '.join(intern[name])}")
        else:
            quellen = ", ".join(f"deploy/lizenztexte/pyodide/{t.name}" for t in gedeckt[name])
            zeilen.append(f"  {name}\n      Lizenztext unten, aus {quellen}")

    abschnitte = []
    for pfad in texte:
        kopf, koerper = lies_handtext(pfad)
        titel = koerper.splitlines()[0].strip() if koerper.strip() else pfad.stem
        betrifft = ", ".join(
            f"`{name}`" for name in dateien if any(p == pfad for p in gedeckt.get(name, []))
        )
        abschnitte.append(
            f"{TRENNER}\n{titel}\n"
            f"Gilt fuer: {betrifft}\n"
            f"{TRENNER}\n\n"
            + herkunftssatz(kopf)
            + f"\n{koerper}\n"
        )

    return {
        "pyodide_anzahl": len(dateien),
        "deckungstabelle": "\n".join(zeilen),
        "deckungstexte": "\n" + "".join(abschnitte),
        "pyodide_fassung": sperr_daten.get("version") or paket_daten.get("version", "?"),
        "cpython_fassung": sperr_daten.get("python", "?"),
    }


def interne_lizenzen(pyodide_dir: Path) -> dict[str, list[str]]:
    """Welche Archive dort tragen ihren Lizenztext selbst? Aufgemacht, nicht vermutet."""
    treffer: dict[str, list[str]] = {}
    for archiv in sorted(pyodide_dir.iterdir()):
        if not archiv.is_file() or archiv.suffix not in (".whl", ".zip"):
            continue
        with zipfile.ZipFile(archiv) as z:
            drin = sorted(n for n in z.namelist() if LIZENZNAME.match(n.rsplit("/", 1)[-1]))
        if drin:
            treffer[archiv.name] = drin
    return treffer


def deckungstexte() -> list[Path]:
    return sorted((HANDTEXTE / "pyodide").glob("*.txt"))


def deckung(dateien: list[str], texte: list[Path]) -> tuple[dict[str, list[Path]], list[str]]:
    """Welcher Text deckt welche ausgelieferte Datei -- und welche Angabe deckt nichts mehr?

    Die Liste der Dateien kommt aus dem Baum, die Zustaendigkeit aus den `# deckt:`-Zeilen. Damit
    faellt eine neu ausgelieferte Datei auf, fuer die niemand zustaendig ist, *und* eine Angabe,
    die auf eine Datei zeigt, die es nicht mehr gibt. Eine Liste, die nur nebenherlaeuft, wuerde
    weder das eine noch das andere messen (PLAYBOOK §3.2).
    """
    gedeckt: dict[str, list[Path]] = {}
    leerlaufend: list[str] = []
    for pfad in texte:
        kopf, _ = lies_handtext(pfad)
        muster = kopf.get("deckt", "").split()
        getroffen = False
        for name in dateien:
            if any(fnmatch(name, m) for m in muster):
                gedeckt.setdefault(name, []).append(pfad)
                getroffen = True
        if not getroffen:
            leerlaufend.append(pfad.name)
    return gedeckt, leerlaufend


def schlusskommentare(quelltext: str) -> str:
    """Die Lizenzkommentare am **Ende** einer gebuendelten Datei, als ein Block.

    esbuild haengt sie mit `legalComments: "eof"` dorthin, hinter den Code und vor die Zeile mit
    der Quelltextkarte. Gelesen wird von hinten: Kommentarblock fuer Kommentarblock, bis etwas
    kommt, das keiner ist. Das ist absichtlich eng -- ein Kommentar mitten im Code ist kein
    Lizenzhinweis, sondern Code, und eine Suche nach „Copyright" ueber die ganze Datei faende
    jede Zeichenkette mit diesem Wort.
    """
    rest = quelltext.rstrip()
    if rest.endswith("*/") is False and "//# sourceMappingURL=" in rest.rsplit("\n", 1)[-1]:
        rest = rest.rsplit("\n", 1)[0].rstrip()
    bloecke = []
    while True:
        if rest.endswith("*/"):
            anfang = rest.rfind("/*")
            if anfang == -1:
                break
            bloecke.append(rest[anfang:])
            rest = rest[:anfang].rstrip()
            continue
        zeile = rest.rsplit("\n", 1)[-1].strip()
        if zeile.startswith("//") and not zeile.startswith("//# sourceMappingURL="):
            bloecke.append(zeile)
            rest = rest.rsplit("\n", 1)[0].rstrip() if "\n" in rest else ""
            continue
        break
    return "\n\n".join(reversed(bloecke)).strip()


def main() -> int:
    dist = Path(sys.argv[1]) if len(sys.argv) > 1 else HIER / "dist"
    if not dist.is_dir():
        fehler(f"{dist} ist kein Verzeichnis")

    tar_pfad = finde_tar(dist)
    wurzeln = oberverzeichnisse(tar_pfad)
    abbildung = dist_infos_nach_oberverzeichnis()

    fremde: list[tuple[str, Path]] = []
    eigene: list[tuple[str, Path]] = []
    for wurzel in wurzeln:
        dis = abbildung.get(wurzel, [])
        quelle = eigene_quelle(wurzel)
        if dis and quelle is not None:
            fehler(
                f"„{wurzel}“ liegt im Tar und ist zweideutig: es gibt {quelle} im Repo *und*"
                f" {dis[0].name} in site-packages. Von Hand entscheiden, welches ausgeliefert wird."
            )
        if len(dis) > 1:
            fehler(f"„{wurzel}“ gehoert zu mehreren Verteilungen: {[d.name for d in dis]}")
        if dis:
            fremde.append((wurzel, dis[0]))
        elif quelle is not None:
            eigene.append((wurzel, quelle))
        else:
            fehler(
                f"„{wurzel}“ liegt im ausgelieferten Tar, laesst sich aber weder einem dist-info in"
                f" {SITE_PACKAGES} noch einer Quelle im Repo zuordnen. Entweder ist die venv nicht"
                " die des Builds, oder hier wird etwas ausgeliefert, dessen Herkunft niemand kennt."
            )

    abschnitte: list[str] = []
    verzeichnis: list[str] = []
    # Nach Paketnamen, nicht nach Verzeichnis im Archiv: wer hier nachsieht, sucht einen Paketnamen
    # (`bettererrormessages` liegt als `didyoumean` im Archiv).
    for wurzel, di in sorted(fremde, key=lambda p: verteilungsname(p[1]).lower()):
        texte = texte_eines_pakets(di, wurzel)
        vorrede = ""
        marke = ""
        if not texte:
            hand = handtext(di)
            if hand is None:
                stamm = verteilungsname(di).lower()
                fehler(
                    f"{verteilungsname(di)} {fassung(di)} (Oberverzeichnis „{wurzel}“) bringt keinen"
                    " Lizenztext mit, und es gibt keine Entscheidung dazu im Repo.",
                    f"Entweder den Volltext aus dem Projektarchiv nach"
                    f" deploy/lizenztexte/{stamm}.txt legen,",
                    f"oder die Ausnahme in deploy/lizenztexte/{stamm}.ohne-volltext.md begruenden.",
                )
            herkunft, kopfzeilen, inhalt = hand
            texte = [(herkunft, inhalt)]
            vorrede = herkunftssatz(kopfzeilen)
            marke = "  [Text von Hand geholt]" if herkunft.endswith(".txt") else "  [kein Volltext]"

        verzeichnis.append(
            f"  {verteilungsname(di):<22} {fassung(di):<12} {lizenzangabe(di)}{marke}"
        )
        kopf = (
            f"{TRENNER}\n"
            f"{verteilungsname(di)} {fassung(di)}\n"
            f"Lizenz laut Paket: {lizenzangabe(di)}\n"
            f"Im Archiv als: {wurzel}\n"
            f"{TRENNER}\n"
        )
        koerper = "".join(f"\n--- {herkunft} ---\n\n{inhalt}" for herkunft, inhalt in texte)
        abschnitte.append(kopf + ("\n" + vorrede if vorrede else "") + koerper + "\n")

    upstream = (HIER / "LICENSE.txt").read_text().rstrip() + "\n"
    eigen_namen = ", ".join(f"`{w}`" for w, _ in eigene)
    eigen_abschnitt = (
        f"{TRENNER}\n"
        "futurecoder (die Lernumgebung) und die Aufgaben dieser Seite\n"
        f"{TRENNER}\n\n"
        f"Ebenfalls im Archiv liegen {eigen_namen}.\n"
        "Das ist die Lernumgebung futurecoder\n"
        "(https://github.com/alexmojaki/futurecoder, MIT, (C) 2020 Alex Hall) mit unseren\n"
        "Aenderungen (MIT, (C) 2026 Konrad Voelkel) sowie die Aufgaben, Musterloesungen und\n"
        "Pruefungen dieser Seite. Die Aufgabentexte stehen unter CC BY-SA 4.0\n"
        "(https://creativecommons.org/licenses/by-sa/4.0/deed.de), (C) 2026 Konrad Voelkel,\n"
        "abgeleitet aus dem Skript „Einfuehrung in Deep Learning“ desselben Autors; das Geruest\n"
        "darum (Klassen, Prueffunktionen, Hilfsmittel) steht unter MIT.\n"
        "\n--- MIT License (futurecoder und unsere Aenderungen) ---\n\n"
        f"{upstream}\n"
    )

    # Die Hinweise, die aus den npm-Paketen in das Buendel eingehen. Bis zum 17.11.2026 legte
    # webpack sie als `main.<hash>.js.LICENSE.txt` daneben; seit dem Umstieg auf Vite (Stufe B)
    # stehen sie **am Ende der Buendeldatei selbst** (`legalComments: "eof"` in vite.config.js).
    # Das ist die staerkere Lesart von „shall be included in all copies" -- der Hinweis reist mit
    # dem Code --, und es spart ein Plugin. Hierher kommen sie trotzdem, damit das Impressum
    # *eine* Adresse nennen kann und nicht eine mit Inhaltshash im Namen.
    js_dateien = sorted((dist / "eidl" / "static" / "js").glob("*.js"))
    if not js_dateien:
        fehler(
            f"in {dist}/eidl/static/js/ liegt keine *.js -- der Baum ist nicht gebaut."
        )
    js_hinweise = [(pfad, schlusskommentare(pfad.read_text(errors="replace"))) for pfad in js_dateien]
    js_hinweise = [(pfad, text) for pfad, text in js_hinweise if text]
    if not js_hinweise:
        fehler(
            f"in keiner Datei unter {dist}/eidl/static/js/ stehen Lizenzhinweise am Ende."
            " Entweder ist `legalComments` in vite.config.js nicht mehr auf \"eof\", oder der"
            " Build hat die Hinweise verloren. Beides heisst: die Studierenden bekommen das"
            " Buendel ohne die Hinweise, die MIT und BSD verlangen."
        )
    # Und dasselbe fuer das Stylesheet. Seit dem 18.11.2026 steckt Bootstrap darin (eingedampft,
    # `scripts/erzeuge_bootstrap_klein.py`) statt als eigene Datei im Baum zu liegen -- sein
    # MIT-Hinweis reist damit im Buendel mit und gehoert hierher. Dass er NICHT verlorengeht,
    # ist der Grund fuer den Abbruch unten: eine Minimierung, die `/*! */` wegwirft, wuerde den
    # Hinweis still entfernen, und genau das darf nicht unbemerkt bleiben.
    css_dateien = sorted((dist / "eidl" / "static" / "css").glob("*.css"))
    # In CSS gibt es keine „Schlusshinweise": esbuild sammelt die Lizenzkommentare nur in
    # JavaScript ans Dateiende. Die Konvention in CSS ist `/*! ... */` -- ein Kommentar, den
    # Minimierer ausdruecklich stehen lassen -- und der steht da, wo er geschrieben wurde.
    # Gesucht wird darum nach dieser Form, ueber die ganze Datei. Eng genug ist das: ein
    # gewoehnliches `/* */` ueberlebt die Minimierung ohnehin nicht.
    css_hinweise = [(pfad, "\n\n".join(re.findall(r"/\*!.*?\*/",
                                                  pfad.read_text(errors="replace"), re.S)))
                    for pfad in css_dateien]
    css_hinweise = [(pfad, text) for pfad, text in css_hinweise if text]
    if not css_hinweise:
        fehler(
            f"in keiner Datei unter {dist}/eidl/static/css/ stehen Lizenzhinweise. Seit Bootstrap"
            " im Buendel steckt, muss sein MIT-Hinweis dort stehen -- entweder wirft die"
            " Minimierung `/*! */` weg, oder `frontend/src/css/bootstrap_klein.css` hat seinen"
            " Kopf verloren."
        )
    js_abschnitt = (
        f"{TRENNER}\n"
        "JavaScript-Buendel und Stylesheet (npm-Pakete, Bootstrap)\n"
        f"{TRENNER}\n\n"
        "Die folgenden Hinweise stehen am Ende der gebuendelten Dateien selbst und stammen aus den\n"
        "npm-Paketen, die in das Buendel eingehen (React, Redux, Ace, Comlink, Workbox und weitere,\n"
        "ueberwiegend MIT, einige BSD/ISC) sowie aus Bootstrap im Stylesheet. Sie werden also\n"
        "doppelt ausgeliefert: im Buendel und hier.\n"
        + "".join(
            f"\n--- /eidl/static/js/{pfad.name} (Schlusshinweise) ---\n\n{text}\n"
            for pfad, text in js_hinweise
        )
        + "".join(
            f"\n--- /eidl/static/css/{pfad.name} (Schlusshinweise) ---\n\n{text}\n"
            for pfad, text in css_hinweise
        )
        + "\n"
    )

    # Die Anzeigeschrift. Sie liegt als eigene Datei im Baum, also braucht sie hier ihren
    # Lizenztext -- OFL 1.1 verlangt ihn ausdruecklich bei jeder Weitergabe. Gelesen wird er aus
    # dem npm-Paket und nicht abgeschrieben; fehlt das Paket, bricht der Lauf ab, statt eine
    # Schrift ohne Lizenz auszuliefern.
    schrift_dateien = sorted((dist / "eidl" / "schrift").glob("*.woff2"))
    if not schrift_dateien:
        fehler(
            f"in {dist}/eidl/schrift/ liegt keine woff2 -- entweder ist der Baum nicht gebaut,"
            " oder `scripts/fetch_pyodide_packages.sh` hat die Anzeigeschrift nicht kopiert."
        )
    schrift_lizenz = HIER / "frontend" / "node_modules" / "@fontsource-variable" / "space-grotesk" / "LICENSE"
    if not schrift_lizenz.is_file():
        fehler(
            f"{schrift_lizenz} fehlt -- ohne den OFL-Text darf die Schrift nicht mitgeliefert"
            " werden (OFL 1.1 verlangt ihn bei jeder Weitergabe). Erst `npm ci`."
        )
    schrift_abschnitt = (
        f"{TRENNER}\n"
        "Anzeigeschrift (Space Grotesk)\n"
        f"{TRENNER}\n\n"
        "Die Ueberschriften dieser Seite sind in Space Grotesk gesetzt. Die Schriftdatei wird\n"
        "mitgeliefert und von keinem fremden Server geladen:\n\n"
        + "".join(f"    /eidl/schrift/{pfad.name} ({pfad.stat().st_size} Byte)\n"
                 for pfad in schrift_dateien)
        + "\n--- SIL Open Font License 1.1 (Space Grotesk) ---\n\n"
        + schrift_lizenz.read_text(encoding="utf-8").strip()
        + "\n\n"
    )

    inhalt = (
        KOPF
        + "\n"
        + f"Fremde Python-Pakete im Archiv: {len(fremde)}\n\n"
        + "\n".join(verzeichnis)
        + "\n\n"
        + "".join(abschnitte)
        + eigen_abschnitt
        + js_abschnitt
        + schrift_abschnitt
        + SCHLUSS.format(trenner=TRENNER, **pyodide_angaben(dist))
    )

    ziel = dist / "LIZENZEN.txt"
    ziel.write_text(inhalt, encoding="utf-8")
    print(
        f"erzeuge_lizenzen: {ziel} geschrieben -- {len(fremde)} fremde Pakete,"
        f" {len(inhalt.encode())} Byte (Tar: {tar_pfad.name})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
