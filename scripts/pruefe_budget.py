#!/usr/bin/env python3
"""Was die Auslieferung wiegen darf -- und was im ersten Brocken nicht liegen darf.

    python3 scripts/pruefe_budget.py            # frontend/eidl
    python3 scripts/pruefe_budget.py dist       # der fertige Baum (mit Karten!)

WARUM ES DAS GIBT (18.11.2026, Verschlankung Stufe 2). Die beiden Stufen haben den ersten
Brocken von 1 002 423 auf 407 874 Byte gebracht und das Blatt von 48 609 auf 40 743. Nichts
davon haelt. Ein Import, den jemand in `App.js` schreibt statt in `Buch.js`, zieht den
Editorkomplex zurueck in den ersten Brocken -- und zwar lautlos: die Seite sieht gleich aus, die
elf Proben bleiben gruen, der Bildvergleich zeigt null abweichende Pixel. Nur die Waage merkt es.

Diese Pruefung ist darum zweierlei:

  * **Eine Waage.** Jede Zeile in `BUDGET` nennt das Gemessene und die Grenze. Die Grenzen haben
    bewusst Luft (rund 5 %): eine Pruefung, die bei jeder dritten Zeile Quelltext rot wird, wird
    hochgesetzt statt gelesen. Wer eine Grenze anhebt, schreibt daneben, warum.
  * **Ein Riegel gegen das Zurueckrutschen.** `NICHT_IM_EINSTIEG` nennt die Pakete, die im
    nachgeladenen Brocken liegen sollen und nicht im ersten. Das ist die *strukturelle* Aussage
    hinter „das Inhaltsverzeichnis laedt den Editor nicht mehr" -- sie wird an der
    Quelltextkarte gemessen, nicht an einem Durchgang im Browser, und gilt damit fuer jeden
    Zustand und nicht nur fuer den, den eine Probe besucht hat.

Gegenprobe (muss rot sein): `import AceEditor from "react-ace"` in `frontend/src/App.js`
schreiben -- dann liegt `ace-builds` im Einstieg, und Punkt 2 bricht ab. Oder eine Grenze in
`BUDGET` um ein Byte unter das Gemessene setzen.

Die Karten muessen noch da sein: `scripts/eidl_build.sh` legt sie erst nach dieser Pruefung in
`build_karten/` (sonst gaebe es keine Modulzahlen und kein `NICHT_IM_EINSTIEG`).
"""
import collections
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent

# (Muster, Beschreibung, gemessen am 18.11.2026, Grenze)
BUDGET = [
    # 407 874 Byte am 18.11.2026, 409 060 seit dem 19.11.: `src/seitenkopf.js` und die Zeilen
    # in `book/store.js`, die den Kopf je Kapitel stellen.
    # Nach Stufe 3 (19.11.2026) enger gezogen: Redux ersetzt, Ace ohne `react-ace`, Preact statt
    # React. Der Einstieg fiel von 414 546 auf 206 777 Byte; eine Grenze bei 430 000 haette danach
    # gut 200 kB Rueckfall durchgelassen, ohne sich zu melden. Die Vergleichszahl daneben bleibt
    # der 18.11. (siehe oben), die Grenze sitzt wieder knapp ueber dem neuen Stand.
    ("static/js/main.*.js", "der Einstiegsbrocken", 409_060, 225_000),
    ("static/js/Buch.*.js", "der nachgeladene Buchteil (Editor, Terminal, Assistent)",
     599_097, 580_000),
    ("static/js/*.js", "alles JavaScript zusammen (mit Worker)", 1_063_136, 870_000),
    # 43 113 seit dem 23.11.2026: Aufgabentitel als h2, die zweite Fusszeile fuer das Telefon, der
    # Stand und groessere Ziele (erstes SEO-Audit, Befunde 4, 11, 13). Wieder rund 500 Byte Luft.
    # 43 748 seit dem 27.11.2026: drei Farben fuer Monokai im Editor, die den AA-Kontrast erreichen
    # (Kommentare, Schluesselwoerter, Zeilennummern; barrierefreiheit.js). Wieder rund 250 Byte Luft.
    # 44 046 seit dem 27.11.2026, zweites SEO-Audit: Fluchtlinien (Innenlinie der Aufklappleisten,
    # Fusszeile ohne Punkte, am Telefon zwei Spalten), Code im Fliesstext inline, Tippziele 44 px
    # auf Touch-Geraeten, eine Klasse fuer das Inhaltsverzeichnis. Wieder rund 450 Byte Luft.
    # 44 719 seit dem 27.11.2026, drittes SEO-Audit und die Liste dazu: Kopfzeile unter dem
    # Kapiteltitel, Ladetext im Terminal, der Grund fuers Scheitern unter der Ausgabe, der Knopf
    # „Weiter zu …“ und Tippziele 44 px auch fuer Leiste und Fusszeile. Wieder rund 500 Byte Luft.
    ("static/css/*.css", "das eine Blatt", 40_743, 45_200),
    # 2 787 Byte am 18.11.2026, 3 036 mit dem `viewport`-Meta, 5 976 seit dem 19.11. abends:
    # das `Course`-Schema der Huelle (2 235 Byte JSON-LD samt elf Kapiteln in `hasPart`), der
    # laengere `<title>` und zwei Kommentare (SEO-Durchgang, Befund 2 und 3). Auf dem Draht sind
    # es 1 487 -> 2 379 Byte zstd; JSON-LD aus wiederholten Adressen komprimiert gut.
    # Die Grenze laesst 424 Byte Luft: `hasPart` waechst mit dem Korpus, und ein Kapitel kostet
    # dort rund 160 Byte. Zwei neue Kapitel gehen also durch, drei melden sich -- so soll es
    # sein, denn drei Kapitel sind eine Nachricht und keine Unachtsamkeit.
    #
    # 11 576 seit dem Vorrendern (19.11.2026, Verschlankung Stufe 3, Punkt 4): der Willkommenstext
    # (2 300 Byte) und die Liste aller Kapitel mit Link und Beschreibung (2 555), beide nur fuer
    # Leser OHNE JavaScript sichtbar, dazu der `<noscript>`-Stil. Auf dem Draht 2 381 -> 3 951
    # Byte zstd. Getragen, weil die Huelle damit die einzige Seite ist, von der ein Crawler ohne
    # JavaScript zu den elf Kapitelseiten findet -- und weil sie im Precache steht, also bei
    # Wiederkehrern nur nach einer Aenderung neu kommt. Die Luft reicht wieder fuer rund zwei
    # Kapitel: die Liste waechst mit dem Korpus.
    # 12 213 seit dem 20.11.2026: der Willkommenstext sagt jetzt, dass das echte PyTorch rechnet,
    # was fehlt und was die erste Ladung kostet, und der Schlusstext, welche Ergebnistypen gelten
    # (zweiter Lauf des Lösungsagenten; Strang A, Runden 3 und 4, §7). +637 Byte; die Grenze laesst wieder
    # rund 400 Byte Luft.
    # 12 7xx seit dem 23.11.2026: die Kapitelliste fuer Leser ohne JavaScript traegt jetzt die
    # handgeschriebene Zeile je Kapitel und die Zahl der Aufgaben statt der zusammengesetzten
    # Titel (erstes SEO-Audit, Befund 8), rund +500 Byte. Wieder rund 400 Byte Luft.
    ("index.html", "die Seite", 11_576, 13_100),
    # 3 831 Byte am 18.11.2026, 5 826 seit dem 19.11.: der Index traegt jetzt auch eine
    # Beschreibung je Kapitel (115 bis 157 Zeichen, erzeugt aus den Aufgabentiteln). Sie steht
    # hier und nicht in der Kapiteldatei, weil der Kopf der Seite beim ersten Malen schon stehen
    # soll -- die Kapiteldatei kommt erst danach. Die Grenze waechst mit, bleibt aber knapp: der
    # Index ist die Datei, die auf JEDER Seite mitkommt.
    # Die elf vorgerenderten Kapitelseiten (19.11.2026). Keine erste Ladung -- eine davon kommt nur,
    # wer direkt auf ein Kapitel springt, und sie ersetzt dann das Warten auf die Kapiteldatei.
    # Gemessen wird die Summe, weil sie mit dem Korpus waechst und nicht mit dem Code: wer hier
    # rot sieht, hat Aufgabentext geschrieben oder eine Kopfzeile in `index.html` verdoppelt.
    # Am 20.11.2026 von 250_000 auf 295_000: die Ueberarbeitung aller Texte nach dem Loesungsagenten
    # (Strang A, Runden 3 und 4) schreibt in jede Aufgabe, was der Grader prueft, und die
    # Aufgabenzeilen sind im Median fuenfmal so lang (102 -> 498 Zeichen). Gemessen 278 519 Byte.
    ("kapitel/*/index.html", "die vorgerenderten Kapitelseiten zusammen", 229_469, 295_000),
    # Seit dem 23.11.2026 mit Kopftitel und Datum je Kapitel (erstes SEO-Audit, Befunde 11 und 12),
    # rund +700 Byte; die Grenze laesst wieder rund 500 Byte Luft.
    ("static/media/buch_index.json.*.load_by_url", "der Buchindex (Titel, Reihenfolge, Stand,"
     " Beschreibung)", 5_826, 7_300),
    # Am 19./20.11.2026 von 440_000 auf 475_000: Strang A, Runde 2 hat
    # 26 Aufgaben in Welt 1 und 2 eine Hinweiskette gegeben, +36_220 Byte, rund 1,4 KB je Aufgabe.
    # Die uebrigen 77 Aufgaben brauchten in derselben Form noch einmal etwa 105 KB -- die Grenze
    # waechst also mit jeder Runde, und jede Runde schreibt ihre Zahl hierher.
    # Am 20.11.2026 von 475_000 auf 675_000: alle 113 Aufgaben haben jetzt eine Hinweiskette, und die
    # Texte nennen alles, was der Grader prueft (Strang A, Runden 3 und 4; zweiter Lauf des Lösungsagenten).
    # Gemessen 640 652 Byte, +220 617 gegen den 18.11. -- mehr als die 105 KB, die Runde 2 fuer die
    # Ketten vorhergesagt hatte, weil die Aufgabenzeilen mitgewachsen sind. Eine Kapiteldatei kommt
    # einzeln; die groesste (Welt 6) hat 90 KB, komprimiert 17 KB.
    ("static/media/*.json.*.load_by_url", "Buchindex und alle zwoelf Seiten zusammen",
     420_035, 675_000),
    # Die Rechenumgebung (20.11.2026): Pyodide, numpy und seit heute das echte PyTorch mit sympy,
    # mpmath und typing-extensions. 48 441 613 Byte, davon das PyTorch-Rad 27 304 103. Vorher,
    # ohne das PyTorch-Rad, waren es unter `pyodide/` 18,4 MB.
    # Steht hier, damit ein neues Rad oder ein zweites Paket sich meldet: ein Training braucht nur
    # diese vier (compete DEVELOPMENT_PLAN.md §37.4).
    ("pyodide/*", "Pyodide mit numpy und PyTorch (die Rechenumgebung)", 18_400_000, 50_000_000),
]

# Was die erste Ladung einer Seite OHNE Aufgabe braucht -- das Inhaltsverzeichnis. Genau diese
# Summe war der Anlass der Stufe: am zwanzigsten Deploy waren es 1 468 756 Byte, weil der
# Editorkomplex und das ganze Buch mitkamen.
#
# Die Vergleichszahlen daneben stehen auf dem 18.11.2026 und werden NICHT nachgezogen: sie sind
# der Stand, gegen den die Stufe gemessen wurde. Was seither dazukam, steht in den Kommentaren.
# Der Umstieg auf Pyodide 314 (19.11.) hat den Einstiegsbrocken um rund 4 000 Byte und alles
# JavaScript um rund 12 000 wachsen lassen -- die Worker liegen seither als ES-Module vor.
ERSTE_LADUNG = ["index.html", "static/css/*.css", "static/js/main.*.js",
                "static/media/buch_index.json.*.load_by_url"]
ERSTE_LADUNG_GEMESSEN = 458_665
ERSTE_LADUNG_GRENZE = 285_000   # nach Stufe 3: 265 016

# Zahl der Dateien, und zwar auf den Punkt: ein Brocken mehr oder weniger ist eine Entscheidung
# ueber die Ladereihenfolge und nicht ein Byte.
DATEIZAHL = [
    ("static/js/*.js", 4, "main, Buch, Worker und Vites leerer Platzhalter fuer Node-Module"),
    ("static/css/*.css", 1, "ein Blatt; zwei waeren eine zweite Entscheidung ueber die Optik"),
]

MODULE_GEMESSEN = 335
MODULE_GRENZE = 340   # nach Stufe 3: 321

# Diese Pakete gehoeren nicht in den Einstieg. Gesucht wird in `main.<hash>.js.map`.
NICHT_IM_EINSTIEG = [
    ("node_modules/ace-builds/", "946 810 Byte Quelltext; der Editor wird nachgeladen"),
    ("node_modules/react-ace/", "die Huelle darum -- sie zieht die zwei naechsten mit"),
    ("node_modules/diff-match-patch/", "78 052 Byte, die niemand importiert hat"),
    ("node_modules/fast-equals/", "31 000 Byte, dito"),
    # `reactjs-popup` ist seit dem 22.11.2026 weg; die Fenster sind `src/Fenster.jsx`.
    ("src/Fenster.jsx", "die Fenster gehoeren zum Buchteil"),
    # Seit Stufe 3, Punkt 1 (19.11.2026): `react` und `react-dom` sind auf `preact/compat`
    # umgeleitet (`vite.config.js`). Sie bleiben installiert, weil Fremdpakete sie als Peer nennen
    # -- faellt die Umleitung je still weg, kaemen sie hier zurueck, und zwar ohne Fehlermeldung.
    ("node_modules/react-dom/", "auf preact/compat umgeleitet; hier waere die Umleitung weg"),
    ("node_modules/react/", "dito"),
]


def wurzel(argument: str) -> Path:
    # `eidl/` zuerst: in `dist/` liegt auch eine `index.html`, und das ist die Weiterleitung der
    # Startseite (7 948 Byte) und nicht die App. Ohne diese Reihenfolge wiegt die Pruefung die
    # falsche Datei und sagt es nicht.
    pfad = (HIER / argument).resolve()
    for unter in ("eidl", ""):
        kandidat = pfad / unter if unter else pfad
        if (kandidat / "static").is_dir() and (kandidat / "index.html").is_file():
            return kandidat
    return pfad


def summe(basis: Path, muster: str) -> tuple:
    dateien = sorted(basis.glob(muster))
    return sum(d.stat().st_size for d in dateien), [d.name for d in dateien]


def main(argv) -> int:
    basis = wurzel(argv[0] if argv and not argv[0].startswith("-") else "frontend/eidl")
    if not (basis / "index.html").is_file():
        print(f"pruefe_budget: in {basis} liegt keine index.html.", file=sys.stderr)
        return 1

    fehler = []
    print(f"pruefe_budget: {basis.relative_to(HIER) if basis.is_relative_to(HIER) else basis}")

    # ---------- 1: die Waage ----------
    for muster, was, gemessen, grenze in BUDGET:
        ist, namen = summe(basis, muster)
        if not namen:
            fehler.append(f"{muster} ({was}) findet keine Datei -- entweder heisst sie anders,"
                          f" oder sie wird nicht mehr ausgeliefert.")
            continue
        marke = "" if ist <= grenze else "  ZU GROSS"
        rel = ist - gemessen
        print(f"  {ist:>9} / {grenze:>9}  {rel:+8d} gegen 18.11.  {len(namen):>2} Datei(en)"
              f"  {was}{marke}")
        if ist > grenze:
            fehler.append(f"{was}: {ist} Byte, erlaubt sind {grenze}"
                          f" ({muster}; am 18.11.2026 waren es {gemessen}).")

    ist, namen = 0, []
    for muster in ERSTE_LADUNG:
        teil, n = summe(basis, muster)
        ist += teil
        namen += n
    print(f"  {ist:>9} / {ERSTE_LADUNG_GRENZE:>9}  {ist - ERSTE_LADUNG_GEMESSEN:+8d} gegen 18.11."
          f"  {len(namen):>2} Datei(en)  die erste Ladung des Inhaltsverzeichnisses")
    if ist > ERSTE_LADUNG_GRENZE:
        fehler.append(f"die erste Ladung des Inhaltsverzeichnisses: {ist} Byte, erlaubt sind"
                      f" {ERSTE_LADUNG_GRENZE} (am 18.11.2026: {ERSTE_LADUNG_GEMESSEN}).")

    for muster, soll, grund in DATEIZAHL:
        _, namen = summe(basis, muster)
        if len(namen) != soll:
            fehler.append(f"{muster}: {len(namen)} Dateien, erwartet sind {soll} -- {grund}."
                          f" Gefunden: {', '.join(namen) or '(keine)'}")

    # ---------- 2: der Riegel ----------
    # Die Karten liegen entweder noch neben dem Buendel (direkt nach dem Frontend-Build) oder
    # schon in `build_karten/` -- `scripts/eidl_build.sh` legt sie dorthin, bevor es den Baum
    # prueft. Gemessen werden die **endgueltigen** Groessen, also laeuft diese Pruefung nach dem
    # Verschieben; die 42 Byte `//# sourceMappingURL=` je Datei sind dann schon weg, und genau
    # darauf sind die Zahlen in `BUDGET` geeicht.
    # Ohne `service-worker.js.map`: der Worker ist kein Brocken des Buendels (er liegt im Wurzel-
    # verzeichnis, nicht unter `static/js/`), und `pruefe_buendel.py` zaehlt ihn auch nicht mit.
    karten = [k for k in (sorted((basis / "static/js").glob("*.js.map")) or sorted(
        (HIER / "build_karten").glob("*.js.map"))) if k.name != "service-worker.js.map"]
    if not karten:
        fehler.append("keine Quelltextkarten gefunden, weder unter static/js noch in"
                      " build_karten/ -- ohne sie gibt es keine Modulzahl und keinen Riegel.")
    einstieg = [k for k in karten if k.name.startswith("main.")]
    if karten and not einstieg:
        fehler.append("keine main.<hash>.js.map gefunden.")
    module = 0
    for karte in karten:
        daten = json.loads(karte.read_text(encoding="utf-8"))
        module += len(daten.get("sources") or [])
    if karten:
        print(f"  {module:>9} / {MODULE_GRENZE:>9}  {module - MODULE_GEMESSEN:+8d} gegen 18.11."
              f"  {len(karten):>2} Karte(n)  Module zusammen")
        if module > MODULE_GRENZE:
            fehler.append(f"{module} Module, erlaubt sind {MODULE_GRENZE}"
                          f" (am 18.11.2026: {MODULE_GEMESSEN}).")
    for karte in einstieg:
        quellen = json.loads(karte.read_text(encoding="utf-8")).get("sources") or []
        for muster, grund in NICHT_IM_EINSTIEG:
            treffer = [q for q in quellen if muster in q]
            if treffer:
                fehler.append(f"`{muster}` liegt im Einstieg ({karte.name}, {len(treffer)}"
                              f" Modul(e)) -- {grund}. Der Import gehoert nach `src/Buch.js`"
                              f" oder hinter ein eigenes `import()`.")

    if fehler:
        print("pruefe_budget: der Build wird abgebrochen.", file=sys.stderr)
        for zeile in fehler:
            print(f"  * {zeile}", file=sys.stderr)
        print("  Ist das gewollt, gehoert die neue Zahl in scripts/pruefe_budget.py -- mit dem"
              " Grund daneben.", file=sys.stderr)
        return 1

    pakete = collections.Counter()
    for karte in einstieg:
        for q in json.loads(karte.read_text(encoding="utf-8")).get("sources") or []:
            if "node_modules/" in q:
                rest = q.split("node_modules/")[-1]
                teile = rest.split("/")
                pakete["/".join(teile[:2]) if rest.startswith("@") else teile[0]] += 1
    print(f"pruefe_budget: alles innerhalb der Grenzen; im Einstieg liegen {len(pakete)} Pakete,"
          f" keines der {len(NICHT_IM_EINSTIEG)} ausgeschlossenen.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
