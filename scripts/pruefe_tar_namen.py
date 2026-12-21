#!/usr/bin/env python3
"""Jeder Modulname, den der ausgelieferte Code zur Laufzeit *nachschlaegt*, liegt im Tar.

Warum es das gibt (Abhängigkeitsabbau §D, 17.11.2026): `pygments` und `markdown` laden einen
Teil ihrer Module nicht per `import`, sondern ueber einen **Namen** --
`get_style_by_name("monokai")`, `get_lexer_by_name("python3")`,
`markdown(..., extensions=["markdown.extensions.tables"])`. Ein Toter-Code-Entferner sieht das
nicht, und der Tar-Filter sieht es auch nicht: er bekommt Dateinamen, keine Aufrufe. Darum liegt im
Tar nur, was gebraucht wird (`NUR_DIESE` in `scripts/generate_static_files.py`), und darum prueft
dieses Skript die Gegenrichtung -- **dass nichts fehlt, was jemand nennt**.

Gelesen werden die Python-Dateien **im Tar selbst**, nicht im Quelltextbaum. Das ist der Punkt:
der Korpus und `core/` sind nicht die einzigen, die nachschlagen. `snoop/formatting.py` und
`stack_data/serializing.py` tragen `pygments_style="monokai"` als Vorgabe, und beide laufen im
Browser der Studierenden. Wer nur `core/` liest, misst die halbe Auslieferung.

    python3 scripts/pruefe_tar_namen.py                  # das generierte Tar
    python3 scripts/pruefe_tar_namen.py frontend/eidl  # das im Ausgabebaum (Name mit Hash)
    python3 scripts/pruefe_tar_namen.py <pfad zum Tar>   # oder direkt

Gegenprobe (muss rot sein): einen Namen einsetzen, den der Filter wegwirft, etwa
`get_style_by_name("dracula")` in `core/utils.py`, und neu bauen.
"""
import re
import sys
import tarfile
from pathlib import Path

# Die Nachschlage-Aufrufe, deren Argument ein Name ist, und wohin der Name zeigt.
# Gruppe 1 ist jeweils der Name.
AUFRUFE = (
    (re.compile(r"""get_style_by_name\(\s*["']([\w.-]+)["']"""), "stil"),
    (re.compile(r"""pygments_style\s*=\s*["']([\w.-]+)["']"""), "stil"),
    # `pygments/formatter.py`: `options.get('style', 'default')` -- so kommt `default.py` ins
    # Spiel, sobald irgendwo ein Formatierer ohne `style=` gebaut wird, und das tun wir zweimal.
    (re.compile(r"""get\(\s*["']style["']\s*,\s*["']([\w.-]+)["']"""), "stil"),
    (re.compile(r"""get_lexer_by_name\(\s*["']([\w.-]+)["']"""), "lexer"),
    (re.compile(r"""get_formatter_by_name\(\s*["']([\w.-]+)["']"""), "formatierer"),
    (re.compile(r"""["']markdown\.extensions\.([\w]+)["']"""), "markdown-erweiterung"),
)

# Direkte Importe aus den Verzeichnissen, die gefiltert werden. `from pygments.formatters import
# HtmlFormatter` laeuft ueber das Mapping, `from pygments.formatters.html import ...` nicht.
IMPORTE = (
    re.compile(r"from\s+pygments\.(styles|formatters)\.(\w+)\s+import"),
    re.compile(r"import\s+pygments\.(styles|formatters)\.(\w+)"),
)
AUS_MAPPING = re.compile(r"from\s+pygments\.(styles|formatters)\s+import\s+([\w, ]+)")


def tar_lesen(pfad):
    with tarfile.open(pfad) as tar:
        namen = set(tar.getnames())
        quellen = {}
        for m in tar.getmembers():
            if m.isfile() and m.name.endswith(".py"):
                quellen[m.name] = tar.extractfile(m).read().decode("utf-8", "replace")
    return namen, quellen


def mapping_lesen(quellen, datei, variable):
    """`{'HtmlFormatter': ('pygments.formatters.html', 'HTML', ...)}` -> Klasse -> Modulname."""
    quelle = quellen.get(datei)
    if quelle is None:
        return {}, {}
    nach_klasse = {}
    nach_alias = {}
    for klasse, modul, alias in re.findall(
        r"""['"](\w+)['"]:\s*\(\s*['"]([\w.]+)['"],\s*['"]([\w -]+)['"]""", quelle
    ):
        kurz = modul.rsplit(".", 1)[-1]
        nach_klasse[klasse] = kurz
        nach_alias[alias.lower()] = kurz
    # Die Aliasliste steht als Tupel dahinter; die Kurznamen daraus ebenfalls aufnehmen.
    for modul, aliasse in re.findall(
        r"""\(\s*['"]([\w.]+)['"],\s*['"][\w -]+['"],\s*\(([^)]*)\)""", quelle
    ):
        kurz = modul.rsplit(".", 1)[-1]
        for a in re.findall(r"""['"]([\w+-]+)['"]""", aliasse):
            nach_alias[a.lower()] = kurz
    return nach_klasse, nach_alias


HIER = Path(__file__).resolve().parent.parent
STANDARD_TAR = HIER / "frontend" / "src" / "python_core.tar.load_by_url"


def finde_tar(argument):
    """Wie in `pruefe_tar_testdateien.py`: ohne Argument das generierte Tar, mit Argument eine
    Datei oder ein Ausgabebaum, in dem der Name den Inhaltshash traegt."""
    if argument is None:
        return STANDARD_TAR if STANDARD_TAR.is_file() else None
    pfad = (HIER / argument).resolve()
    if pfad.is_file():
        return pfad
    treffer = sorted(pfad.glob("static/media/python_core.tar.*.load_by_url"))
    return treffer[0] if len(treffer) == 1 else None


def main():
    pfad = finde_tar(sys.argv[1] if len(sys.argv) > 1 else None)
    if pfad is None or not pfad.is_file():
        print(f"pruefe_tar_namen: kein python_core-Tar gefunden "
              f"({sys.argv[1] if len(sys.argv) > 1 else STANDARD_TAR}).", file=sys.stderr)
        return 1
    namen, quellen = tar_lesen(pfad)

    stil_klasse, stil_alias = mapping_lesen(quellen, "pygments/styles/_mapping.py", "STYLES")
    form_klasse, form_alias = mapping_lesen(quellen, "pygments/formatters/_mapping.py", "FORMATTERS")
    lex_klasse, lex_alias = mapping_lesen(quellen, "pygments/lexers/_mapping.py", "LEXERS")

    gebraucht = {}  # Tarpfad -> Liste der Stellen, die ihn verlangen

    def verlange(tarpfad, wo, wie):
        gebraucht.setdefault(tarpfad, []).append(f"{wo} ({wie})")

    for datei, quelle in sorted(quellen.items()):
        for muster, art in AUFRUFE:
            for name in muster.findall(quelle):
                if art == "stil":
                    kurz = stil_alias.get(name.lower(), name)
                    verlange(f"pygments/styles/{kurz}.py", datei, f"Stil {name!r}")
                elif art == "lexer":
                    kurz = lex_alias.get(name.lower())
                    if kurz:
                        verlange(f"pygments/lexers/{kurz}.py", datei, f"Lexer {name!r}")
                elif art == "formatierer":
                    kurz = form_alias.get(name.lower(), name)
                    verlange(f"pygments/formatters/{kurz}.py", datei, f"Formatierer {name!r}")
                else:
                    verlange(f"markdown/extensions/{name}.py", datei, f"Erweiterung {name!r}")
        for muster in IMPORTE:
            for ordner, modul in muster.findall(quelle):
                verlange(f"pygments/{ordner}/{modul}.py", datei, "direkter Import")
        for ordner, klassen in AUS_MAPPING.findall(quelle):
            tabelle = stil_klasse if ordner == "styles" else form_klasse
            for klasse in (k.strip() for k in klassen.split(",")):
                kurz = tabelle.get(klasse)
                if kurz:
                    verlange(f"pygments/{ordner}/{kurz}.py", datei, f"Klasse {klasse}")

    fehlend = {p: w for p, w in gebraucht.items() if p not in namen}
    if fehlend:
        print("pruefe_tar_namen: der Build wird abgebrochen.", file=sys.stderr)
        for p, wo in sorted(fehlend.items()):
            print(f"  * {p} liegt nicht im Tar, verlangt von: {', '.join(sorted(set(wo)))}",
                  file=sys.stderr)
        print("  Entweder gehoert die Datei in NUR_DIESE (scripts/generate_static_files.py),",
              file=sys.stderr)
        print("  oder der Aufruf gehoert nicht in die Auslieferung.", file=sys.stderr)
        return 1

    print(f"pruefe_tar_namen: {len(gebraucht)} nachgeschlagene Module in "
          f"{len(quellen)} Python-Dateien des Tars, jedes vorhanden "
          f"({', '.join(sorted(Path(p).name for p in gebraucht))}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
