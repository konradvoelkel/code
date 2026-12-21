"""
Run this file to generate various files under frontend/src including:

- chapters.json
- python_core.tar.load_by_url
- book/pages.json.load_by_url

When developing, you generally want this to run any time you make a change to the code.
You probably want a file watcher utility to do this for you automatically.
For example, you could use watchdog (https://github.com/gorakhargosh/watchdog):

    pip install 'watchdog[watchmedo]'
    watchmedo shell-command core \
        --recursive \
        --ignore-directories \
        --ignore-pattern '*~' \
        --drop \
        --command "python -m scripts.generate_static_files"
"""

import datetime
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

# EiDL, 17.11.2026 (§O): Hier stand `import birdseye`. Er hatte nur einen Zweck -- die statische
# Oberflaeche des Debuggers nach `frontend/public/birdseye/` zu kopieren --, zog aber `birdseye`
# nebenbei in `sys.modules` und damit ueber `get_roots()` ins Tar. Der Knopf dafuer ist in
# `frontend/src/App.js` fest aus (`showBirdseye = false`), und `core/runner/birdseye.py` wird nur
# aus `mode == "birdseye"` importiert, was die Oberflaeche nicht anfordern kann. Also beides weg:
# 2 025 020 Byte Oberflaeche aus dem Auslieferungsbaum (47 Dateien: jQuery, jstree, bootstrap,
# underscore) und 50 772 Byte aus dem Tar.
from littleutils import strip_required_prefix, json_to_file, file_to_json
from markdown import markdown

from core import translation as t
from core.checker import check_entry
from core.runner.utils import site_packages
from core.text import get_pages, step_test_entries, load_chapters
from core.utils import unwrapped_markdown, new_tab_links
from scripts.korpus_titel import aufgabentitel

core_dir = Path(__file__).parent.parent / "core"
eidl_dir = core_dir.parent / "eidl"

# EiDL: Diese Wurzeln bringt Pyodide selbst mit (loadPackage im Worker) – nicht ins Tar packen.
# Seit dem 20.11.2026 gehoert PyTorch dazu: das Rad und die drei Pakete, die ein Training braucht
# (typing-extensions beim Import, sympy mit mpmath beim ersten Optimierer), laedt der Worker selbst
# (`frontend/src/Worker.js`). Die uebrigen Abhaengigkeiten des CPU-Rads (filelock, networkx, jinja2,
# markupsafe, fsspec, setuptools) braucht im Browser keiner (compete DEVELOPMENT_PLAN.md §37.4);
# laedt torch sie hier lokal, gehoeren sie trotzdem nicht ins Tar.
PYODIDE_PROVIDED = {"numpy", "numpy.libs", "_virtualenv.py",
                    "torch", "torchgen", "functorch", "torch.libs", "typing_extensions.py", "sympy",
                    "mpmath", "isympy.py", "filelock", "networkx", "jinja2", "markupsafe", "fsspec",
                    # `torch._inductor.runtime.runtime_utils` versucht `import colorama` und kommt
                    # ohne aus; lokal liegt es (fuer pytest) in der Umgebung, im Browser nicht.
                    "colorama"}
# Upstream-Wurzeln, die zur Laufzeit (Tracebacks, Snoop/Birdseye) gebraucht werden, aber von den
# EiDL-Musterlösungen beim Durchlauf nicht importiert werden (sie werfen keine Exceptions).
ALWAYS_ROOTS = {"cheap_repr", "didyoumean", "friendly_traceback", "pure_eval", "snoop", "stack_data"}
# EiDL: zusätzlich ins Tar (Top-Level, im Browser direkt importierbar).
EIDL_EXTRA = {
    "eidl_corpus": eidl_dir / "eidl_corpus",                      # Aufgaben, Referenzen, Grader
}
frontend = core_dir / "../frontend"
frontend_src = frontend / "src"

# Consistently generate the same files
random.seed(0)

def run_steps():
    for *_, entry in step_test_entries():
        check_entry(entry, lambda *_: 0)


def get_roots():
    run_steps()
    roots = set()
    mod_names = []
    for module in list(sys.modules.values()):
        try:
            f = module.__file__ or ""
        except AttributeError:
            continue

        if not f.startswith(site_packages):
            continue

        relative = strip_required_prefix(f, site_packages)
        root = relative.split(os.path.sep)[0]

        if root == "_distutils_hack" or root in PYODIDE_PROVIDED:
            continue

        roots.add(root)

        mod_names.append(module.__name__)

    return sorted(roots | ALWAYS_ROOTS)


# EiDL: Das Tar muss reproduzierbar sein (Abhängigkeitsabbau, 16.11.2026). Zwei Builds am
# selben Tag gaben der 7,3-MB-Datei fuenf verschiedene sha256; entpackt war sie byteweise dieselbe,
# verschieden waren genau 65 Byte -- die mtimes von vier Dateien, die jeder Lauf neu schreibt
# (translations/codes.json, futurecoder.mo, futurecoder.po, core/core_imports.txt), als
# Oktalzahlen in den Tar-Kopfzeilen. Weil der sha256 im Dateinamen steht und der damit im
# Frontend-Bundle, bekam jeder Deploy einen neuen Namen und liess alle Studierenden 7,3 MB
# nachweislich gleichen Inhalt neu laden. Darum hier ein fester Zeitstempel und neutrale Besitzer:
# mtime fest, uid/gid 0, uname/gname leer (letztere wandern sonst als Benutzername des Bauenden
# mit ins Archiv, womit das Tar auch von der Maschine abhaengt).
TAR_MTIME = 1767225600  # 2026-01-01 00:00:00 UTC, fest gewaehlt
TAR_UID = TAR_GID = 0
TAR_UNAME = TAR_GNAME = ""


# Verzeichnisse, aus denen nur wenige Dateien erreichbar sind, mit genau diesen Dateien
# (Abhängigkeitsabbau §D, 17.11.2026). Jeder Eintrag steht hier, weil ein Aufruf ihn
# namentlich nennt -- nicht, weil er harmlos aussieht:
#
#   pygments/styles      `get_style_by_name` wird im ganzen Baum mit genau einem Namen aufgerufen
#                        ("monokai", in core/utils.py und core/markdown_extensions.py, und
#                        stack_data hat denselben als Vorgabe). `default.py` bleibt, weil
#                        `HtmlFormatter()` ohne `style=` diesen Stil aufloest. `_mapping.py` ist
#                        die Namensauflösung selbst.
#   pygments/formatters  `html.py` benutzen wir (`HtmlFormatter`), `terminal256.py` benutzt
#                        `snoop/formatting.py` auf Modulebene -- und snoop steht in ALWAYS_ROOTS,
#                        liegt also im Tar und laeuft im Browser. Genau dieser Eintrag stand beim
#                        Aufschreiben zuerst auf der Streichliste; die Lehre aus §L, dass eine
#                        gelesene Liste sich irrt, hat hier zum zweiten Mal zugeschlagen.
#   markdown/extensions  Der einzige `extensions=`-Aufruf des Projekts (core/utils.py) nennt
#                        `markdown.extensions.tables` und unsere eigene Erweiterung. `__init__.py`
#                        bleibt, weil `markdown/core.py` daraus `Extension` holt.
#
# Anders als bei den Testsuiten (§L) ist das eine **Erlaubnisliste**: was neu in diese
# Verzeichnisse kommt, faellt heraus, statt still mitzufahren. Das ist hier die richtige
# Richtung, weil eine neue Datei dort von Code, der sie nicht nennt, auch nicht gebraucht wird --
# und `scripts/pruefe_tar_namen.py` liest die Namen aus dem Quelltext und bricht ab, wenn einer
# davon nicht im Tar liegt. Die Gegenrichtung, dass wirklich nichts fehlt, beantwortet der Lauf:
# 114 Schritte in echtem Pyodide und die acht Browser-Proben.
NUR_DIESE = {
    "pygments/styles": {"__init__.py", "_mapping.py", "monokai.py", "default.py"},
    "pygments/formatters": {"__init__.py", "_mapping.py", "html.py", "terminal256.py"},
    "markdown/extensions": {"__init__.py", "tables.py"},
}

# Kommandozeilen und eine Sphinx-Erweiterung, im Browser der Studierenden.
EINZELN_RAUS = (
    "pygments/cmdline.py",
    "pygments/__main__.py",
    "pygments/sphinxext.py",
    "markdown/__main__.py",
)


def normalisiere_tar_info(tar_info):
    """Zeitstempel und Besitzer fest, ohne Pfade herauszufiltern.

    Getrennt von `tarfile_filter`, weil zwei `tar.add`-Aufrufe genau die Pfade packen, die jener
    Filter *entfernt* (`friendly_traceback/locales/...` und die drei Dateien aus
    `pygments/lexers/`): mit `filter=tarfile_filter` fielen sie aus dem Tar heraus statt
    normalisiert zu werden.

    Gebraucht wird die Funktion dort gemessen, nicht vermutet: ohne sie tragen die drei Dateien
    aus `pygments/lexers/` den Zeitstempel ihrer Installation, und das Tar bekommt einen anderen
    sha256 (16.11.2026 gegengeprueft). Der Aufruf fuer `friendly_tb_<sprache>.mo` laeuft in diesem
    Build dagegen nie -- `friendly_traceback` liefert keine deutsche Uebersetzung mit (es, fr, he,
    it, ru, ta), und mit `EIDL_LANG=en` ist der ganze Block uebersprungen. Der Filter steht dort
    fuer eine der sechs mitgelieferten Sprachen.
    """
    tar_info.mtime = TAR_MTIME
    tar_info.uid = TAR_UID
    tar_info.gid = TAR_GID
    tar_info.uname = TAR_UNAME
    tar_info.gname = TAR_GNAME
    return tar_info


def tarfile_filter(tar_info):
    """Was nicht in den Browser der Studierenden gehoert.

    Die beiden Testsuiten stehen hier seit dem 16.11.2026 (Abhängigkeitsabbau §L), und sie
    sind gemessen und nicht geschaetzt: `pyflakes/test/` waren **16 Eintraege mit 193,0 kB** von
    289,9 kB des Pakets -- zwei Drittel von pyflakes --, dazu `markdown/test_tools.py` mit 8,5 kB.
    Zusammen 201,5 kB, also 3,8 % des entpackten Tars, geladen von jeder Studierenden und von
    niemandem aufgerufen. Aufgefallen beim Anheben von pyflakes (§K), wo der Sprung selbst nur
    8 kB bewegte und dieser Nebenbefund 25mal so viel.

    Niemand importiert sie, und das ist nachgesehen: `pyflakes/__init__.py` enthaelt nur
    `__version__`, `markdown/__init__.py` holt `test_tools` nicht, und kein Modul in
    site-packages, `core/`, `scripts/` oder `translations/` nennt `pyflakes.test` oder
    `markdown.test_tools`. Der Beweis ist aber nicht die Suche, sondern
    `eidl/pyodide/test_core_tar.mjs`: 114 Schritte in echtem Pyodide, jeder mit seiner
    Musterloesung.

    Aufgezaehlt wird hier **ausdruecklich** und nicht nach einem Muster wie `*/test/*`. Ein Muster
    wuerde auch ein Modul treffen, das zufaellig so heisst und importiert wird -- `test_tools.py`
    hat genau diese Form --, und der Fehler fiele erst im Browser auf. Dass trotzdem nichts Neues
    still mitfaehrt, prueft `scripts/pruefe_tar_testdateien.py` am fertigen Tar: kommt ein Paket
    mit eigener Testsuite hinzu, bricht der Build ab, und dann ist hier eine Zeile zu ergaenzen.

    Seit dem 17.11.2026 (§D) kommt ein zweiter Teil dazu, und der ist andersherum gebaut: fuer
    `pygments/styles`, `pygments/formatters` und `markdown/extensions` steht in `NUR_DIESE`, was
    **bleibt**. Begruendung je Eintrag ebendort.
    """
    name = tar_info.name
    if any(
        x in name
        for x in [
            "__pycache__",
            "friendly_traceback/locales",
            "birdseye/static",
            "pygments/lexers",
            "pyflakes/test",
            "markdown/test_tools.py",
            # Die Quellfassung des Uebersetzungskatalogs, 435 562 Byte und 8,8 % des entpackten
            # Tars (17.11.2026, §O). `core/translation.py` ruft `gettext.translation(...)` auf, und
            # gettext liest ausschliesslich die kompilierte `.mo`; die `.po` lesen nur Bauskripte
            # (`translations/build_locale.py`, `generate_po_file.py`, `translate_futurecoder.py`),
            # und die lesen sie aus dem Depot und nicht aus dem Tar. Aufgezaehlt steht hier der
            # ganze Dateiname und nicht die Endung: eine `.po` kann kein Modul sein, aber die Regel
            # aus §L gilt trotzdem -- wer hier ein Muster einsetzt, trifft irgendwann etwas anderes.
            "LC_MESSAGES/futurecoder.po",
        ]
    ) or name.endswith(".pyc"):
        return None
    if name in EINZELN_RAUS:
        return None
    verzeichnis, _, datei = name.rpartition("/")
    if verzeichnis in NUR_DIESE and datei not in NUR_DIESE[verzeichnis]:
        return None
    return normalisiere_tar_info(tar_info)


def frontend_terms():
    for key, value in file_to_json(frontend_src / "english_terms.json").items():
        translation = t.get(f"frontend.{key}", value)

        assert ("\n" in translation) == ("\n" in value), (key, value, translation)

        if "\n" in translation:
            value = markdown(translation)
        else:
            value = unwrapped_markdown(translation)

        result = new_tab_links(value)
        if value != result:
            assert key.startswith("question_wizard_")

        yield key, result


# Titel und Beschreibung der ersten Seite -- der Huelle `/eidl/` -- stehen in `navigation.json`,
# Eintrag `/eidl/` (23.11.2026, erstes SEO-Audit, Befund 6). `frontend/vite.config.js` setzt
# dieselben Werte in den gebauten Kopf; die App setzt sie, wenn sie die erste Seite zeigt.
_HUELLE = next(s for s in json.loads((frontend_src / "navigation.json").read_text(encoding="utf-8"))["seiten"]
               if s["pfad"] == "/eidl/")


def stand(slug):
    """Das Datum des letzten Commits auf die Quellen einer Seite, als `JJJJ-MM-TT`, oder None.

    Seit dem 23.11.2026 (erstes SEO-Audit, Befund 11): bis dahin trug keine Seite ein Datum, weder
    sichtbar noch in der Sitemap noch im Schema, und jede Datei auf dem Server hat dieselbe
    `last-modified`-Zeit, weil jeder Deploy alles neu schreibt. Die Deploy-Zeit waere also keine
    Aussage ueber den Inhalt; der letzte Commit auf die Dateien, aus denen ein Kapitel entsteht,
    ist eine. Das sind die Kapiteldatei (`core/chapters/c<N+1>_*.py`), die Aufgaben
    (`eidl/eidl_corpus/w<N>_*.py`) und `core/eidl_steps.py`, das ihren Text setzt.

    Ungespeicherte Aenderungen zaehlen als heute. Bis zum 27.11.2026 zaehlten sie nicht, und weil
    vor dem Commit gebaut und ausgeliefert wird, stand am 27.11. ueber dem frisch umgeschriebenen
    Kapitel 1 „Stand: 23.11.2026“, also falsch. Ohne git (ein
    Baum aus einem Archiv) gibt es kein Datum statt eines falschen.
    """
    m = re.match(r"EiDL_(\d+)_", slug)
    wurzel = core_dir.parent
    if m:
        n = int(m.group(1))
        pfade = [*core_dir.glob(f"chapters/c{n + 1:02d}_*.py"),
                 *(wurzel / "eidl" / "eidl_corpus").glob(f"w{n}_*.py"),
                 core_dir / "eidl_steps.py"]
    else:
        pfade = list(core_dir.glob("chapters/c00_*.py"))
    try:
        offen = subprocess.run(["git", "-C", str(wurzel), "status", "--porcelain", "--",
                                *map(str, pfade)], capture_output=True, text=True, check=True).stdout.strip()
        if offen:
            return datetime.date.today().isoformat()
        datum = subprocess.run(["git", "-C", str(wurzel), "log", "-1", "--format=%cs", "--",
                                *map(str, pfade)], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return datum or None


def kopftitel(seite, ist_huelle):
    if ist_huelle:
        return _HUELLE["kopftitel"]
    n = len(aufgabentitel(seite))
    if not n:
        return seite["title"]
    # Hoechstens 60 Zeichen samt „ – EiDL interaktiv" (vierte SEO-Pruefung, 03.12.2026): sonst kuerzt
    # die Suche den Titel ab. Der Reihe nach: mit Zahl, ohne Zahl, nur „PyTorch", nur der Titel.
    for schwanz in (f": {n} PyTorch-Aufgaben", ": PyTorch-Aufgaben", ": PyTorch", ""):
        titel = seite["title"] + schwanz
        if len(titel) + len(" – EiDL interaktiv") <= 60:
            return titel
    return seite["title"]


def kapitelbeschreibung(seite, grenze=160):
    """Eine Beschreibung je Kapitel: seine handgeschriebene Schlusszeile und die Zahl der Aufgaben.

    Seit dem 23.11.2026 (erstes SEO-Audit, Befund 8). Vorher entstand sie aus den Titeln der
    ersten Aufgaben, nach dem Muster „Aufgaben zu <Kapitel>: A, B, C – und 7 weitere. PyTorch im
    Browser, ohne Installation." Das ergab „Aufgaben zu Logistische Regression" (der Kapitelname
    passt nicht in den Dativ), zwei Doppelpunkte bei Tensoren, wo schon der erste Titel einen hat,
    und elfmal denselben Schlusssatz. Die Zeile, die es besser kann, lag die ganze Zeit da: der
    `final_text` jedes Kapitels (`core/chapters/c01…c11_*.py`), ein bis zwei Saetze, die sagen,
    warum das Kapitel da ist. Die Docstring der alten Fassung hat genau darauf gewartet.

    Die Zahl der Aufgaben liest `scripts/korpus_titel.py` -- dieselbe Funktion, aus der
    `deploy/site_texte.py` die Aufgabenliste in `dist/llms.txt` baut. Der Schluss wird kuerzer, bis
    alles in `grenze` Zeichen passt; `eidl/e2e/indexierbar.js` verlangt 70 bis 170.

    Eine Seite ohne Aufgaben ist die Huelle (`Willkommen`): sie bekommt die Beschreibung aus
    `navigation.json` und keine aus ihrem Text.
    """
    namen = aufgabentitel(seite)
    if not namen:
        return _HUELLE["beschreibung"]
    schluss = next((" ".join(re.sub(r"<[^>]+>", " ", s["text"]).split())
                    for s in seite["steps"] if s["name"] == "final_text"), "")
    schluss = re.sub(r"\s+([.,;:!?])", r"\1", schluss)
    if not schluss:
        raise SystemExit(f"generate_static_files.py: {seite['slug']} hat keinen final_text -- "
                         "die Beschreibung des Kapitels waere leer.")
    n = len(namen)
    for schwanz in (f" {n} PyTorch-Aufgaben mit automatischer Prüfung.",
                    f" {n} PyTorch-Aufgaben mit Prüfung.",
                    f" {n} PyTorch-Aufgaben."):
        if len(schluss) + len(schwanz) <= grenze:
            break
    return schluss + schwanz


def schreibe_buch(buch):
    """Schreibt das Buch als Index plus eine Datei je Seite (Verschlankung Stufe 2, 18.11.2026).

    Vorher war es **eine** Datei: `book/pages.json.load_by_url`, 414 937 Byte, und sie kam auf
    jeder Seite mit -- auch im Inhaltsverzeichnis, das eine Liste von Links ist, und auch auf der
    Kursseite, die genau eine der zwoelf Seiten anzeigt. Gemessen: die groesste Seite ist
    55 178 Byte, der Index aller zwoelf ist 3 519 Byte.

    Der Index traegt alles, was die App ueber **alle** Seiten wissen muss: `slug`, `title`,
    `index` und `step_names`. Daraus baut `TableOfContents.js` seine Liste samt Stand, und
    daraus richtet `book/store.js` den Fortschritt ein (`loadUserAndPages` lief vorher ueber
    `pages[slug].steps[0].name`, und das ist genau `step_names[0]`). Die Schritte selbst --
    Text, Hinweise, Loesung, Anforderungen -- liegen je Seite daneben und werden geholt, wenn
    eine Seite aufgeschlagen wird.

    Die Adressen der Seitendateien stehen in einer erzeugten JS-Datei und nicht in einem
    `import.meta.glob`: so stehen sie als gewoehnliche statische Importe im Buendel, bekommen
    ihren Inhaltshash wie jedes andere Mitbringsel und liegen unter `static/media/`, wo Caddy
    `immutable` setzt und der Dienstarbeiter sie in den Precache nimmt. Offline bleibt damit
    alles da, was vorher da war -- nur die erste Ladung holt weniger.
    """
    seiten_dir = frontend_src / "book" / "seiten"
    shutil.rmtree(seiten_dir, ignore_errors=True)
    seiten_dir.mkdir(parents=True, exist_ok=True)
    # Die eine grosse Datei von vorher. Ein Baum aus einem aelteren Lauf soll sie verlieren --
    # sonst liegt sie weiter in `frontend/src/book/` und sieht aus, als waere sie in Gebrauch.
    (frontend_src / "book/pages.json.load_by_url").unlink(missing_ok=True)

    json_to_file(
        dict(
            pages={
                slug: {
                    **{k: v for k, v in seite.items() if k != "steps"},
                    "beschreibung": kapitelbeschreibung(seite),
                    # Der Titel im Kopf und im Suchergebnis, wo er vom Seitentitel abweicht: die
                    # Huelle aus `navigation.json`, jedes Kapitel mit Zahl und Bibliothek
                    # („Tensoren: 16 PyTorch-Aufgaben", erstes SEO-Audit, Befund 12; vorher nur
                    # „Tensoren", das weder PyTorch noch Uebungen nennt).
                    "kopftitel": kopftitel(seite, slug == buch["pageSlugsList"][0]),
                    "stand": stand(slug),
                }
                for slug, seite in buch["pages"].items()
            },
            pageSlugsList=buch["pageSlugsList"],
        ),
        frontend_src / "book/buch_index.json.load_by_url",
    )
    for slug, seite in buch["pages"].items():
        json_to_file(seite, seiten_dir / f"{slug}.json.load_by_url")

    # Die Zuordnung Slug -> Adresse. Erzeugt, weil sie genau so lang ist wie die Liste der
    # Seiten und sich mit ihr aendert; von Hand gepflegt waere sie eine Luege in Wartestellung.
    zeilen = [
        "// ERZEUGT von scripts/generate_static_files.py -- nicht von Hand aendern.",
        "//",
        "// Eine Adresse je Buchseite. Statische Importe, damit Vite jeder Datei einen",
        "// Inhaltshash gibt und sie unter static/media/ ablegt (immutable, im Precache).",
        "",
    ]
    for i, slug in enumerate(buch["pages"]):
        zeilen.append(f'import a{i} from "./seiten/{slug}.json.load_by_url";')
    zeilen += ["", "export const seitenAdressen = {"]
    for i, slug in enumerate(buch["pages"]):
        zeilen.append(f'  {json.dumps(slug)}: a{i},')
    zeilen += ["};", ""]
    (frontend_src / "book" / "seitenAdressen.js").write_text("\n".join(zeilen))


def main():
    print("Generating files...")
    t.set_language(os.environ.get("FUTURECODER_LANGUAGE", "en"))

    json_to_file(list(load_chapters()), frontend_src / "chapters.json")
    schreibe_buch(get_pages())
    json_to_file(dict(frontend_terms()), frontend_src / "terms.json", indent=4)

    # Die Oberflaeche des birdseye-Debuggers wird seit dem 17.11.2026 nicht mehr mitgeliefert
    # (§O, Begruendung oben beim entfallenen Import). Das `rmtree` bleibt, damit ein Baum, der sie
    # noch von einem aelteren Lauf hat, sie auch wieder verliert.
    shutil.rmtree(frontend / "public/birdseye", ignore_errors=True)

    roots = get_roots()
    core_imports = "\n".join(roots)
    core_imports_path = core_dir / "core_imports.txt"
    if os.environ.get("FIX_CORE_IMPORTS"):
        core_imports_path.write_text(core_imports)
    elif core_imports_path.read_text() != core_imports:
        raise ValueError(
            f"core_imports.txt is out of date, run with FIX_CORE_IMPORTS=1.\n"
            f"{core_imports}\n!=\n{core_imports_path.read_text()}"
        )

    with tarfile.open(frontend_src / "python_core.tar.load_by_url", "w") as tar:
        tar.add(core_dir, arcname=core_dir.stem, recursive=True, filter=tarfile_filter)
        if t.current_language not in (None, "en"):
            for arcname in [
                f"translations/locales/{t.current_language}/LC_MESSAGES",
                f"translations/codes.json",
            ]:
                tar.add(core_dir.parent / arcname, arcname=arcname, recursive=True, filter=tarfile_filter)
            arcname = f"friendly_traceback/locales/{t.current_language}/LC_MESSAGES/friendly_tb_{t.current_language}.mo"
            source_path = Path(site_packages) / arcname
            if source_path.exists():
                tar.add(source_path, arcname=arcname, filter=normalisiere_tar_info)

        for arcname, source in EIDL_EXTRA.items():
            tar.add(source, arcname=arcname, recursive=True, filter=tarfile_filter)

        for root in roots:
            tar.add(
                Path(site_packages) / root,
                arcname=root,
                recursive=True,
                filter=tarfile_filter,
            )
        for filename in ("__init__.py", "_mapping.py", "python.py"):
            arcname = str("pygments/lexers/" + filename)
            tar.add(Path(site_packages) / arcname, arcname=arcname,
                    filter=normalisiere_tar_info)

    print("Done.")


if __name__ == "__main__":
    main()
