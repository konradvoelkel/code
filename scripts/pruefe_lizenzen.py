#!/usr/bin/env python3
"""Prueft, dass jedes ausgelieferte Python-Paket seinen Lizenztext im ausgelieferten Baum hat.

    python3 scripts/pruefe_lizenzen.py [DIST]      # Vorgabe: dist

Die Zusage: wer die Seite bekommt, bekommt die Lizenz- und Urheberrechtshinweise der fremden
Python-Pakete mit, die der Browser ausfuehrt. Erzeugt wird die Datei von
`scripts/erzeuge_lizenzen.py`; hier wird sie **gegen das ausgelieferte Archiv** gehalten.

Woran sich diese Pruefung haelt, und warum (Playbook §3.2, Lehren vom 16.11.2026):

  * **Die Paketliste kommt aus dem gebauten Tar, nicht aus dieser Datei.** Eine fest eingetragene
    Aufzaehlung misst nur, ob jemand die Aufzaehlung nachgezogen hat -- genau das ist hier am
    16.11.2026 zweimal passiert (die Untergrenze in `pruefe_tar_reproduzierbar.py` stand auf 500
    und brach den Build ab, als 486 Eintraege uebrig waren; und `core/core_imports.txt` sah wie ein
    Riegel aus, wurde aber von jedem Build neu geschrieben).
  * **Ein Oberverzeichnis unbekannter Herkunft bricht ab.** Waere „unbekannt" gleichbedeutend mit
    „gehoert uns", koennte ein neu ausgeliefertes Paket still durchlaufen -- der Fehler, den diese
    Pruefung verhindern soll.
  * **Der Text muss wirklich dort stehen.** Geprueft wird nicht, dass ein Paketname in der Datei
    vorkommt, sondern dass der Volltext aus `site-packages` (bzw. aus `deploy/lizenztexte/`)
    Zeichen fuer Zeichen darin enthalten ist. Ein Verzeichniseintrag ohne Text faellt durch.
  * **Ein Text muss wie ein Lizenztext aussehen.** Sonst erfuellt eine Zeile „MIT" die Zusage.
    Die Erkennungsmerkmale unten stehen in den Texten der ausgelieferten Lizenzen und in keiner
    Notiz; die Liste waechst mit den Lizenzen mit und faellt zur richtigen Seite, denn sie
    akzeptiert nur, was sie erkennt.
  * **Veraltete Eintraege fallen auch durch.** Nennt die Datei ein Paket, das nicht mehr
    ausgeliefert wird, ist sie nicht neu erzeugt worden -- dann ist auch dem Rest nicht zu glauben.
  * **Auch die Python-Laufzeit zaehlt.** Jede Datei unter `eidl/pyodide/` -- das ist der groesste
    fremde Anteil des Baums -- muss ihren Lizenztext selbst tragen (die Archive werden dafuer
    aufgemacht, nicht vermutet) oder von einer `# deckt:`-Zeile in `deploy/lizenztexte/pyodide/`
    genannt sein. Eine Angabe, die keine ausgelieferte Datei mehr trifft, bricht ebenfalls ab: dann
    hat sich der Baum geaendert und sie nicht. Ein Laufzeit-Upgrade benennt Dateien um, und genau
    daran ist das zu merken.
  * **Ein Mensch muss den Text finden.** Darum wird zusaetzlich geprueft, dass Startseite,
    Impressum und die Ueber-Seite im ausgelieferten Baum darauf verlinken. Seit dem 18.11.2026
    kommt der Link auf allen dreien aus derselben Fusszeile (`frontend/src/navigation.json`) --
    die Pruefung sagt dann also nicht mehr „drei Seiten verlinken", sondern „die eine Liste steht
    auf drei Seiten". Das ist weniger, als es klingt, und es bleibt trotzdem der Punkt: faellt
    der Eintrag aus der Liste, faellt er ueberall, und genau das soll auffallen.

Gegenproben, mit denen diese Pruefung ueberhaupt etwas bedeutet (16.11.2026, dreizehn Stueck;
Abhängigkeitsabbau §I): gegen den Baum *vor* dieser Aenderung laeuft sie rot (keine
LIZENZEN.txt); ein installiertes Paket neu im Tar laeuft rot; ein entfernter Textblock laeuft rot;
eine neue Datei unter `eidl/pyodide/` ohne Zustaendigen laeuft rot; und ohne das Merkmal
`PYTHON SOFTWARE FOUNDATION LICENSE` faellt der PSF-Text durch -- womit belegt ist, dass dieses
Merkmal ihn traegt und nicht zufaellig ein anderes.

Rueckgabe 0 wenn alles stimmt, 1 mit Begruendung wenn nicht.
"""
from __future__ import annotations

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

LIZENZNAME = re.compile(r"(?i)^(licen[cs]e|copying|notice)")

# Erkennungsmerkmale echter Lizenztexte. Ein Text muss mindestens eines tragen.
#
# `PYTHON SOFTWARE FOUNDATION LICENSE` kam am 16.11.2026 dazu, als der PSF-Text fuer CPython
# eingebaut wurde: die Liste davor haette ihn durchfallen lassen, denn seine erste Zeile ist
# `A. HISTORY OF THE SOFTWARE` und keines der anderen Merkmale steht darin. Eine Liste von
# Merkmalen waechst mit den ausgelieferten Lizenzen mit -- und sie faellt zur richtigen Seite:
# ein unbekannter Lizenztext wird abgelehnt, nicht stillschweigend angenommen.
MERKMALE = (
    "Permission is hereby granted, free of charge",          # MIT
    "Redistribution and use in source and binary forms",      # BSD-2 / BSD-3
    "Apache License",                                         # Apache-2.0
    "GNU GENERAL PUBLIC LICENSE",
    "Mozilla Public License",
    "PYTHON SOFTWARE FOUNDATION LICENSE",                     # PSF (CPython)
)
# Kuerzer als das ist kein Lizenztext, sondern eine Zeile.
MINDESTLAENGE = 200


def sammle_dist_infos() -> dict[str, list[Path]]:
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
    for ort in (HIER, HIER / "eidl"):
        if (ort / name).exists():
            return (ort / name).relative_to(HIER)
    return None


def texte_eines_pakets(di: Path, oberverzeichnis: str) -> list[tuple[str, str]]:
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
        (str(pfad.relative_to(SITE_PACKAGES)), pfad.read_text(errors="replace").rstrip())
        for pfad in gefunden
    ]


def kopf_und_koerper(pfad: Path) -> tuple[dict[str, str], str]:
    """Kopfzeilen (`# schluessel: wert`) vom Lizenztext trennen.

    Dasselbe Format, das `scripts/erzeuge_lizenzen.py` schreibt -- hier eigenstaendig gelesen,
    damit diese Pruefung nicht von dort importiert und so jede Aenderung dort mitmacht (dieselbe
    Begruendung wie fuer den erwarteten Zeitstempel in `pruefe_tar_reproduzierbar.py`).
    """
    kopf: dict[str, str] = {}
    zeilen = pfad.read_text(encoding="utf-8").splitlines()
    i = 0
    letzter: str | None = None
    while i < len(zeilen) and zeilen[i].startswith("#"):
        rest = zeilen[i][1:].strip()
        schluessel, trenner, wert = rest.partition(":")
        if trenner and schluessel.strip().lower() in ("deckt", "quelle", "geholt", "hinweis"):
            letzter = schluessel.strip().lower()
            kopf[letzter] = wert.strip()
        elif letzter:
            kopf[letzter] = (kopf[letzter] + " " + rest).strip()
        i += 1
    return kopf, "\n".join(zeilen[i:]).strip("\n")


def handtext(stamm: str) -> tuple[str, str, bool] | None:
    """(Herkunft, Lizenztext ohne Kopfzeilen, ist_volltext) aus deploy/lizenztexte/."""
    volltext = HANDTEXTE / f"{stamm}.txt"
    if volltext.is_file():
        return (volltext.name, kopf_und_koerper(volltext)[1], True)
    ausnahme = HANDTEXTE / f"{stamm}.ohne-volltext.md"
    if ausnahme.is_file():
        return (ausnahme.name, ausnahme.read_text().rstrip(), False)
    return None


def laufzeit_befunde(dist: Path, gesammelt: str) -> tuple[list[str], int]:
    """Jede Datei unter eidl/pyodide/ braucht einen zustaendigen Lizenztext.

    Die Dateiliste kommt aus dem Baum, die Zustaendigkeit aus den `# deckt:`-Zeilen in
    `deploy/lizenztexte/pyodide/`. Damit faellt beides auf: eine neu ausgelieferte Datei, fuer die
    niemand zustaendig ist, und eine Angabe, die auf eine Datei zeigt, die es nicht mehr gibt.
    Pyodide ist mit Abstand der groesste fremde Anteil im Baum, und MPL 2.0 §3.2 verlangt bei der
    Weitergabe eine Kopie der Lizenz -- das npm-Paket bringt keine mit.
    """
    schlimm: list[str] = []
    ordner = dist / "eidl" / "pyodide"
    if not ordner.is_dir():
        return ([f"{ordner} fehlt -- dort liegt die Python-Laufzeit; ist der Baum gebaut?"], 0)
    dateien = sorted(p.name for p in ordner.iterdir() if p.is_file())

    intern: set[str] = set()
    for archiv in sorted(ordner.iterdir()):
        if archiv.is_file() and archiv.suffix in (".whl", ".zip"):
            with zipfile.ZipFile(archiv) as z:
                if any(LIZENZNAME.match(n.rsplit("/", 1)[-1]) for n in z.namelist()):
                    intern.add(archiv.name)

    gedeckt: dict[str, list[str]] = {}
    for pfad in sorted((HANDTEXTE / "pyodide").glob("*.txt")):
        kopf, koerper = kopf_und_koerper(pfad)
        muster = kopf.get("deckt", "").split()
        getroffen = [name for name in dateien if any(fnmatch(name, m) for m in muster)]
        if not getroffen:
            schlimm.append(
                f"deploy/lizenztexte/pyodide/{pfad.name} deckt mit `{kopf.get('deckt', '')}` keine"
                f" einzige ausgelieferte Datei -- die Angabe zeigt ins Leere, der Baum hat sich"
                f" also geaendert und sie nicht."
            )
        for name in getroffen:
            gedeckt.setdefault(name, []).append(pfad.name)
        if koerper not in gesammelt:
            schlimm.append(
                f"der Lizenztext aus deploy/lizenztexte/pyodide/{pfad.name} steht nicht in"
                f" LIZENZEN.txt (Zeichen fuer Zeichen verglichen)."
            )
        elif not any(m in koerper for m in MERKMALE):
            schlimm.append(
                f"deploy/lizenztexte/pyodide/{pfad.name} traegt kein Erkennungsmerkmal einer"
                f" Lizenz -- als Lizenztext geht das nicht durch."
            )

    ungedeckt = [n for n in dateien if n not in intern and n not in gedeckt]
    if ungedeckt:
        schlimm.append(
            f"unter eidl/pyodide/ wird ausgeliefert, ohne dass ein Lizenztext dafuer zustaendig"
            f" ist: {', '.join(ungedeckt)}. Entweder traegt die Datei ihren Text selbst, oder eine"
            f" Datei in deploy/lizenztexte/pyodide/ muss sie in `# deckt:` nennen."
        )
    return schlimm, len(dateien)


def befunde(dist: Path) -> tuple[list[str], dict[str, object]]:
    schlimm: list[str] = []
    zahlen: dict[str, object] = {}

    treffer = sorted((dist / "eidl" / "static" / "media").glob("python_core.tar.*.load_by_url"))
    if len(treffer) != 1:
        return (
            [f"in {dist}/eidl/static/media/ liegen {len(treffer)} Dateien"
             f" python_core.tar.*.load_by_url, erwartet genau eine -- ist der Baum gebaut?"],
            zahlen,
        )
    tar_pfad = treffer[0]
    with tarfile.open(tar_pfad) as tar:
        eintraege = tar.getnames()
    wurzeln = sorted({name.split("/")[0] for name in eintraege})
    zahlen["tar"] = tar_pfad.name
    zahlen["eintraege"] = len(eintraege)

    lizenzdatei = dist / "LIZENZEN.txt"
    if not lizenzdatei.is_file():
        return (
            [f"{lizenzdatei} fehlt -- das ausgelieferte python_core.tar enthaelt {len(wurzeln)}"
             f" Oberverzeichnisse und keinen einzigen Lizenztext, und daneben liegt auch keiner."
             f" `scripts/erzeuge_lizenzen.py` erzeugt die Datei."],
            zahlen,
        )
    gesammelt = lizenzdatei.read_text(encoding="utf-8")
    zahlen["bytes"] = len(gesammelt.encode())

    abbildung = sammle_dist_infos()
    fremde: list[tuple[str, Path]] = []
    for wurzel in wurzeln:
        dis = abbildung.get(wurzel, [])
        quelle = eigene_quelle(wurzel)
        if dis and quelle is not None:
            schlimm.append(
                f"„{wurzel}“ ist zweideutig: {quelle} im Repo und {dis[0].name} in site-packages."
                " Ohne Entscheidung darueber ist nicht zu sagen, wessen Lizenz gilt."
            )
        elif len(dis) > 1:
            schlimm.append(f"„{wurzel}“ gehoert zu mehreren Verteilungen: {[d.name for d in dis]}.")
        elif dis:
            fremde.append((wurzel, dis[0]))
        elif quelle is None:
            schlimm.append(
                f"„{wurzel}“ liegt im ausgelieferten Tar, hat aber kein dist-info in"
                f" {SITE_PACKAGES.relative_to(HIER)} und keine Quelle im Repo. Herkunft unbekannt,"
                " also auch die Lizenz: das ist hier ein Abbruch und keine Warnung."
            )
    zahlen["fremde"] = len(fremde)

    genannte_namen: set[str] = set()
    for wurzel, di in fremde:
        name = di.name.removesuffix(".dist-info").split("-", 1)[0]
        version = di.name.removesuffix(".dist-info").split("-", 1)[-1]
        genannte_namen.add(name)
        kopf = f"{name} {version}"
        if kopf not in gesammelt:
            schlimm.append(
                f"{kopf} wird ausgeliefert (im Archiv als „{wurzel}“), steht aber nicht in"
                f" LIZENZEN.txt -- weder Ueberschrift noch Text."
            )
            continue

        texte = texte_eines_pakets(di, wurzel)
        if texte:
            fehlend = [herkunft for herkunft, inhalt in texte if inhalt not in gesammelt]
            if fehlend:
                schlimm.append(
                    f"{kopf}: LIZENZEN.txt nennt das Paket, enthaelt aber den Volltext aus"
                    f" {', '.join(fehlend)} nicht (Zeichen fuer Zeichen verglichen)."
                )
                continue
            laengster = max(len(inhalt) for _, inhalt in texte)
            if laengster < MINDESTLAENGE:
                schlimm.append(
                    f"{kopf}: der laengste mitgelieferte Text hat {laengster} Zeichen -- das ist"
                    f" kein Lizenztext."
                )
            elif not any(m in inhalt for _, inhalt in texte for m in MERKMALE):
                schlimm.append(
                    f"{kopf}: keiner der mitgelieferten Texte traegt ein Erkennungsmerkmal einer"
                    f" Lizenz ({', '.join(repr(m) for m in MERKMALE[:3])} ...)."
                )
            continue

        # Das Paket bringt selbst keinen Text mit: dann muss eine eingecheckte Entscheidung dazu
        # vorliegen -- der Volltext von Hand, oder die begruendete Ausnahme. Beides muss im
        # ausgelieferten Baum ankommen; eine Entscheidung, die nur im Repo steht, erreicht niemanden.
        hand = handtext(name.lower())
        if hand is None:
            schlimm.append(
                f"{kopf} bringt keinen Lizenztext mit, und es gibt keine Entscheidung dazu:"
                f" deploy/lizenztexte/{name.lower()}.txt (Volltext) oder"
                f" deploy/lizenztexte/{name.lower()}.ohne-volltext.md (begruendete Ausnahme) fehlt."
            )
            continue
        herkunft, inhalt, ist_volltext = hand
        if inhalt not in gesammelt:
            schlimm.append(
                f"{kopf}: deploy/lizenztexte/{herkunft} steht im Repo, aber sein Inhalt nicht in"
                f" LIZENZEN.txt -- die Datei ist nicht neu erzeugt worden."
            )
        elif ist_volltext and not any(m in inhalt for m in MERKMALE):
            schlimm.append(
                f"{kopf}: deploy/lizenztexte/{herkunft} soll ein Volltext sein, traegt aber kein"
                f" Erkennungsmerkmal einer Lizenz."
            )
        elif not ist_volltext:
            zahlen.setdefault("ausnahmen", []).append(kopf)  # type: ignore[union-attr]

    # Veraltete Eintraege: nennt die Datei ein Paket, das nicht mehr ausgeliefert wird, ist sie
    # nicht aus diesem Tar erzeugt -- dann belegt auch der Rest nichts.
    # Eine Ueberschrift ist die Zeile direkt hinter einer Trennlinie -- nicht jede Zeile, die wie
    # „Name Fassung" aussieht: in den Lizenztexten selbst steht „Copyright 2019".
    zeilen = gesammelt.splitlines()
    for i, zeile in enumerate(zeilen[:-1]):
        if not re.fullmatch(r"={10,}", zeile.strip()):
            continue
        passt = re.fullmatch(r"([A-Za-z][\w.-]*) (\d[\w.+!-]*)", zeilen[i + 1].strip())
        if passt and passt.group(1) not in genannte_namen:
            schlimm.append(
                f"LIZENZEN.txt hat einen Abschnitt „{zeilen[i + 1].strip()}“, aber dieses Paket"
                f" liegt nicht im ausgelieferten Tar. Die Datei gehoert zu einem anderen Build."
            )

    # Das Impressum sagt „aller mitgelieferten Software ... und des JavaScript-Buendels". Also
    # muss auch das drin stehen, was in den gebuendelten Dateien an Hinweisen steht. Seit dem
    # Umstieg auf Vite (18.11.2026, Stufe B) stehen sie am Ende der Buendeldatei selbst statt in
    # einer `*.LICENSE.txt` daneben.
    #
    # Gesucht wird hier **breiter** als in `erzeuge_lizenzen.py`: dort werden die Kommentarbloecke
    # am Dateiende gelesen, hier jeder Kommentarblock der Datei, der nach einem Lizenzhinweis
    # aussieht. Das ist Absicht und keine Bequemlichkeit -- benutzten beide dieselbe Zerlegung,
    # wuerde ein Fehler darin von beiden Seiten gleich falsch beantwortet. Die breitere Suche kann
    # nur mehr finden, nie weniger.
    js_dateien = sorted((dist / "eidl" / "static" / "js").glob("*.js"))
    if not js_dateien:
        schlimm.append(f"in {dist}/eidl/static/js/ liegt keine *.js -- ist der Baum gebaut?")
    merkmale = ("@license", "Copyright", "copyright", "License", "licence", "licensed")
    gefunden = 0
    for pfad in js_dateien:
        quelle = pfad.read_text(errors="replace")
        for block in re.findall(r"/\*[\s\S]*?\*/", quelle):
            if not any(m in block for m in merkmale):
                continue
            # Ein Block aus dem Buendel kann im Quelltext eines Pakets stehen (dann steht er auch
            # in LIZENZEN.txt) oder aus einer Zeichenkette stammen. Entscheidend ist, dass die
            # Hinweise, die wirklich Hinweise sind, in der Datei ankommen.
            gefunden += 1
            if block.strip() not in gesammelt:
                kurz = " ".join(block.split())[:90]
                schlimm.append(
                    f"ein Lizenzhinweis aus eidl/static/js/{pfad.name} steht nicht in"
                    f" LIZENZEN.txt: „{kurz}…“"
                )
    if js_dateien and not gefunden:
        schlimm.append(
            "in den gebuendelten Dateien steht kein einziger Lizenzhinweis. Entweder ist"
            " `legalComments` in vite.config.js nicht mehr auf \"eof\", oder der Build hat die"
            " Hinweise verloren -- dann fehlen sie auch den Studierenden."
        )
    zahlen["js"] = gefunden

    # Die Python-Laufzeit unter eidl/pyodide/ -- eigener Abschnitt, eigene Herleitung.
    laufzeit, anzahl_laufzeit = laufzeit_befunde(dist, gesammelt)
    schlimm.extend(laufzeit)
    zahlen["laufzeit"] = anzahl_laufzeit

    # Die Anzeigeschrift. Sie liegt seit dem 18.11.2026 als eigene Datei im Baum (OFL 1.1), und
    # OFL verlangt den Lizenztext bei jeder Weitergabe. Geprueft wird beides gegeneinander: liegt
    # eine Schrift da, muss der Text da sein -- und steht der Text da, muss die Schrift gemeint
    # sein. Eine Schrift ohne Lizenz waere ein Rechtsfehler, ein Lizenztext ohne Schrift ein
    # Hinweis darauf, dass der Baum sich geaendert hat und die Pruefung nicht.
    schriften = sorted((dist / "eidl" / "schrift").glob("*"))
    hat_ofl = "SIL Open Font License" in gesammelt
    if schriften and not hat_ofl:
        schlimm.append(
            f"{len(schriften)} Schriftdatei(en) unter eidl/schrift/ werden ausgeliefert, aber"
            " LIZENZEN.txt nennt keine SIL Open Font License. OFL 1.1 verlangt den Text bei"
            " jeder Weitergabe."
        )
    if hat_ofl and not schriften:
        schlimm.append(
            "LIZENZEN.txt traegt den OFL-Text, aber unter eidl/schrift/ liegt keine Datei --"
            " entweder fehlt die Schrift im Baum oder der Abschnitt ist uebriggeblieben."
        )
    zahlen["schriften"] = len(schriften)

    # Der Weg eines Menschen zu der Datei. Eine Datei, die niemand findet, erfuellt den Zweck nicht.
    for seite, beschreibung in ((dist / "index.html", "Startseite"),
                                (dist / "impressum" / "index.html", "Impressum"),
                                (dist / "ueber" / "index.html", "Ueber-Seite")):
        if not seite.is_file():
            schlimm.append(f"{seite} fehlt -- {beschreibung} wird nicht ausgeliefert?")
        elif "/LIZENZEN.txt" not in seite.read_text(encoding="utf-8"):
            schlimm.append(
                f"{beschreibung} ({seite.relative_to(dist)}) verlinkt /LIZENZEN.txt nicht."
                f" Die Texte liegen dann im Baum, aber auf keinem Weg, den jemand geht."
            )

    return schlimm, zahlen


def main(argv: list[str]) -> int:
    dist = (Path(argv[0]) if argv else HIER / "dist")
    if not dist.is_dir():
        print(f"pruefe_lizenzen: {dist} ist kein Verzeichnis", file=sys.stderr)
        return 1

    schlimm, zahlen = befunde(dist)
    if schlimm:
        print("pruefe_lizenzen: der Build wird abgebrochen.", file=sys.stderr)
        for satz in schlimm:
            print(f"  * {satz}", file=sys.stderr)
        return 1

    ausnahmen = zahlen.get("ausnahmen") or []
    nachsatz = (
        "" if not ausnahmen
        else f", davon {len(ausnahmen)} mit begruendeter Ausnahme statt Volltext"
             f" ({', '.join(ausnahmen)})"
    )
    print(
        f"pruefe_lizenzen: {zahlen['fremde']} fremde Pakete im ausgelieferten Tar"
        f" ({zahlen['tar']}, {zahlen['eintraege']} Eintraege), jedes mit Lizenztext in"
        f" LIZENZEN.txt ({zahlen['bytes']} Byte){nachsatz};"
        f" dazu die {zahlen['js']} Lizenzhinweise im JavaScript-Buendel"
        f" und {zahlen['laufzeit']} Dateien der Python-Laufzeit, jede mit zustaendigem Lizenztext;"
        f" {zahlen['schriften']} Schriftdatei(en) mit OFL-Text;"
        f" Startseite, Impressum und Ueber-Seite verlinken sie."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
