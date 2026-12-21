#!/usr/bin/env python3
"""Im Auslieferungsbaum liegt nichts, was niemand genannt hat.

Warum es das gibt (Abhängigkeitsabbau §O, 17.11.2026): Bis heute lagen unter
`dist/eidl/birdseye/` **47 Dateien mit 2 025 020 Byte** -- die Oberflaeche des birdseye-Debuggers,
die `scripts/generate_static_files.py` aus dem Python-Paket herauskopierte. Darin: jQuery 3.2.1,
jstree, Bootstrap, highlight.js, Underscore und zwei Webfont-Familien (Titillium, Glyphicons).
Keine einzige davon stand in `dist/LIZENZEN.txt`, und keine Pruefung hat das gemerkt:
`pruefe_lizenzen.py` deckt die Pakete aus dem Tar, die beiden Hinweisdateien des Buendels und
`eidl/pyodide/` ab -- einen Ordner, den jemand einfach dazukopiert, deckt sie nicht.

Der Knopf dafuer war die ganze Zeit aus. Das ist die eigentliche Lehre: ein Verzeichnis, das
niemand aufruft, faellt niemandem auf. Darum zaehlt diese Pruefung den Baum ab, und zwar gegen
eine **Erlaubnisliste** -- was nicht darin steht, bricht den Build.

    python3 scripts/pruefe_baum.py            # frontend/eidl (direkt nach dem Frontend-Build)
    python3 scripts/pruefe_baum.py dist       # der fertige Auslieferungsbaum

Gegenprobe (muss rot sein): eine Datei in den Baum legen, die auf keiner Zeile steht, etwa
`touch dist/eidl/fremd.js`.
"""
import fnmatch
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent

# Was im Baum liegen darf. Jede Zeile nennt einen Grund; wer eine ergaenzt, nennt auch einen.
ERLAUBT = [
    # Die App selbst. Beim Umstieg von Create React App auf Vite (18.11.2026, Stufe B) ist diese
    # Liste wie vorgesehen angefasst worden: `asset-manifest.json` erzeugte CRA, Vite nicht.
    ("index.html", "die Seite"),
    ("service-worker.js", "der Service Worker (Precache)"),
    ("service-worker.js.map", "seine Quelltextkarte"),
    ("manifest.json", "das Web-App-Manifest"),
    ("favicon.ico", "das Symbol"),
    ("favicon-32.png", "das Symbol"),
    ("192x192.png", "Symbol fuer das Manifest"),
    ("512x512.png", "Symbol fuer das Manifest"),
    # Seit dem 23.11.2026 (erstes SEO-Audit, Befund 17): das 512er auf 72 % verkleinert und auf die
    # Grundfarbe des Symbols gesetzt, damit es in der Sicherheitszone eines maskierten Symbols liegt.
    ("maskable-512.png", "maskierbares Symbol fuer das Manifest"),
    ("eidl-code-logo.svg", "das Logo"),
    ("eidl_felder.json", "Felder je Aufgabe fuer die Moderation (?mod=1)"),
    ("sozialbild.png", "das Vorschaubild fuer geteilte Links (1200x630, Open Graph)"),
    ("static/css/*", "das Stylesheet des Bundles"),
    ("static/js/*", "Bundle, Worker, Karten und die Hinweisdateien von webpack"),
    ("static/media/*", "Tar, pages.json und Bilder mit Inhaltshash"),
    ("pyodide/*", "die Python-Laufzeit; `pruefe_lizenzen.py` deckt jede Datei darin ab"),
    # Die vorgerenderten Kapitelseiten (19.11.2026, Verschlankung Stufe 3, Punkt 4): je Kapitel
    # ausser dem ersten eine `index.html` mit dem ganzen Aufgabentext, erzeugt von
    # `frontend/vorrendern.mjs` aus der gebauten Huelle. Eigener Text, keine fremde Datei --
    # Lizenz und Herkunft sind die des Korpus. Das Muster verlangt `index.html` als Namen; die
    # Tiefe begrenzt es NICHT -- `fnmatch` laesst `*` auch ueber `/` greifen, wie bei jeder Zeile
    # hier. Eine andere Datei unter `kapitel/` faellt also weiter auf, ein tieferes `index.html`
    # nicht.
    ("kapitel/*/index.html", "eine vorgerenderte Kapitelseite je Kapitel"),
    # Die Anzeigeschrift fuer Ueberschriften (18.11.2026). Eine Datei, 22 288 Byte,
    # variable Achse 300-700, latin-Teilsatz. Sie kommt aus `@fontsource-variable/
    # space-grotesk` ueber npm -- `package-lock.json` traegt die Integritaetssumme, und
    # `scripts/fetch_pyodide_packages.sh` kopiert sie aus `node_modules`, nicht aus dem
    # Netz. Ihr Lizenztext (OFL 1.1) steht in `LIZENZEN.txt`; `pruefe_lizenzen.py` bricht
    # ab, wenn er fehlt. Der Grund fuer die Zeile ist also nicht "da liegt halt eine
    # Schrift", sondern: sie ist nachgewiesen, lizenziert und von genau einer Stelle
    # beschafft.
    #
    # Dies ist die **einzige** Stelle, an der die Schrift ausgeliefert wird. Bis zum 18.11.2026
    # lag sie ein zweites Mal unter `static/media/` -- Vite hatte die Adresse eingezogen, und
    # weil `static/media/*` oben erlaubt ist, faellt das hier gar nicht auf. Gemerkt haette es
    # nur eine Messung an der ausgelieferten Seite, und die gibt es seitdem:
    # `eidl/e2e/aus_einem_guss.js` Punkt 8 verlangt genau eine Adresse.
    ("schrift/*", "die Anzeigeschrift (Space Grotesk, OFL 1.1, aus npm kopiert)"),
]


# Was AUSSERDEM nicht in die Auslieferung darf, obwohl die Erlaubnisliste es deckt. Die Liste
# oben sagt "diese Art Datei gehoert hierher"; diese hier sagt "diese eine nicht, und zwar erst
# am Ende". Gebraucht wird die Unterscheidung, weil `scripts/pruefe_buendel.py` die Quelltext-
# karte LESEN muss -- sie zaehlt daraus Module und Pakete. Sie entsteht also, wird benutzt und
# wird danach aus `dist/` genommen (18.11.2026, Verschlankung Stufe 1).
VERBOTEN_IN_DIST = [
    ("*.map", "Quelltextkarten: 5,16 MB im Baum, davon allein 4,17 MB fuer `main.js`. Niemand "
              "liest sie -- Sentry ist aus, und ein Browser holt sie nur mit offenen "
              "Entwicklerwerkzeugen (dann 1,07 MB ueber die Leitung). `scripts/eidl_build.sh` "
              "legt sie nach `build_karten/`, wo sie fuer das Nachsehen von Hand bleiben."),
]


def pruefe(wurzel: Path, ohne_karten: bool = False) -> int:
    if not wurzel.is_dir():
        print(f"pruefe_baum: {wurzel} gibt es nicht.", file=sys.stderr)
        return 1
    muster = [m for m, _ in ERLAUBT]
    unbekannt = []
    verboten = []
    anzahl = 0
    for pfad in sorted(wurzel.rglob("*")):
        if pfad.is_dir():
            continue
        rel = pfad.relative_to(wurzel).as_posix()
        anzahl += 1
        if not any(fnmatch.fnmatch(rel, m) for m in muster):
            unbekannt.append((rel, pfad.stat().st_size))
        if ohne_karten:
            for m, grund in VERBOTEN_IN_DIST:
                if fnmatch.fnmatch(rel, m):
                    verboten.append((rel, pfad.stat().st_size, grund))
    if verboten:
        print("pruefe_baum: der Build wird abgebrochen.", file=sys.stderr)
        for rel, groesse, grund in verboten:
            print(f"  * {groesse:>9}  {rel}\n    {grund}", file=sys.stderr)
        return 1
    if unbekannt:
        gesamt = sum(g for _, g in unbekannt)
        print("pruefe_baum: der Build wird abgebrochen.", file=sys.stderr)
        print(f"  * {len(unbekannt)} Datei(en) mit {gesamt} Byte liegen im Auslieferungsbaum,"
              f" ohne auf der Erlaubnisliste zu stehen:", file=sys.stderr)
        for rel, groesse in unbekannt[:20]:
            print(f"      {groesse:>9}  {rel}", file=sys.stderr)
        if len(unbekannt) > 20:
            print(f"      ... und {len(unbekannt) - 20} weitere", file=sys.stderr)
        print("  Entweder gehoeren sie nicht in die Auslieferung, oder sie gehoeren mit Grund und"
              " Lizenztext in scripts/pruefe_baum.py und dist/LIZENZEN.txt.", file=sys.stderr)
        return 1
    print(f"pruefe_baum: {anzahl} Dateien im Auslieferungsbaum, jede von einer der"
          f" {len(ERLAUBT)} Zeilen der Erlaubnisliste gedeckt.")
    return 0


def main(argv):
    ohne_karten = "--ohne-karten" in argv
    argv = [a for a in argv if a != "--ohne-karten"]
    arg = argv[0] if argv else "frontend/eidl"
    wurzel = (HIER / arg).resolve()
    # `dist` traegt die App unter `eidl/`, `frontend/eidl` ist selbst die App.
    if (wurzel / "eidl").is_dir():
        wurzel = wurzel / "eidl"
    return pruefe(wurzel, ohne_karten=ohne_karten)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
