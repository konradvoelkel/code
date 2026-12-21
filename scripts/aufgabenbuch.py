#!/usr/bin/env python3
"""Die Aufgaben des Kurses als Buch: Markdown für Agenten, HTML und PDF zum Durchblättern.

    .venv/bin/python scripts/aufgabenbuch.py                 # alle drei Fassungen nach eidl/aufgabenbuch/
    .venv/bin/python scripts/aufgabenbuch.py --welt 1 2      # nur Welt 1 und 2
    .venv/bin/python scripts/aufgabenbuch.py --pdf           # dazu die PDFs (Playwright über NODE_PATH)

WOZU (19.11.2026). Drei Leser, drei Fassungen:

  text      Was die Studierende auf der Seite liest -- Einführung, dann je Aufgabe die Frage und das
            Gerüst aus dem Editor (seit dem 27.11.2026; vorher der alte Text bis „Definiere:“).
            Keine Hinweise, keine Musterlösung. Für einen Agenten, der daraus Lösungen
            schreibt; die laufen danach gegen PyTorch:
                python eidl/test_korpus.py --loesungen ORDNER
            Was dort scheitert, ist ein Befund über den Code oder über den Text. Das ist dieselbe Frage
            wie die der Personas aus Strang A („reicht der Text?"), nur ohne Simulation einer
            Studierenden: ein Agent, der PyTorch kann, prüft, ob der Text EINDEUTIG ist.
  hinweise  Dazu die Hinweise, je Aufgabe in der Reihenfolge der Knöpfe. Für die Kettenprobe: führen
            Text und Hinweise allein zu einer bestehenden Lösung?
  review    Dazu die Musterlösung („Lösung zeigen"). Für Menschen, als PDF.

Was im Buch steht, kommt aus denselben Funktionen wie die Seite (`_text`, `_hints` aus
`core/eidl_steps.py`), gerendert mit dem Markdown des Kurses (`core.utils.highlighted_markdown`). Ein
Buch, das seinen Text selbst zusammensetzt, prüfte am Ende einen Text, den keine Studierende sieht.

Die Ausgabe liegt unter `eidl/aufgabenbuch/` und ist nicht versioniert: sie ist aus dem Korpus erzeugt.
"""
import argparse
import contextlib
import html
import io
import json
import os
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HIER))
os.environ.setdefault("FUTURECODER_LANGUAGE", "de")
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    from core.eidl_steps import _hints, _text, sichtbare_tasks
    from core.utils import highlighted_markdown

ZIEL = HIER / "eidl" / "aufgabenbuch"
FASSUNGEN = ("text", "hinweise", "review")
TITEL = {"text": "Aufgabentexte", "hinweise": "Aufgabentexte mit Hinweisen",
         "review": "Aufgabentexte mit Hinweisen und Musterlösungen"}

ARBEITSWEISE = """\
## Für wer Lösungen schreibt

Jede Aufgabe ist ein kleines Python-Programm, das im Browser in einer PyTorch-Umgebung läuft.

- **Vorhanden** sind `torch`, `np` (NumPy) und die Eingabedaten, die das Gerüst benutzt, schon als
  Tensor. Die Werte siehst du im Kurs mit `print(...)`.
- **Verlangt** ist, was im Gerüst noch fehlt: Wo `...` steht, gehört Code hin. Danach liest der Grader
  die Namen aus dem Gerüst aus und vergleicht sie mit seiner eigenen Rechnung; manche Aufgaben rechnen
  dabei mit eigenen Daten nach (etwa eine Funktion mit anderen Eingaben).
- **Nichts sonst**: kein Dateizugriff, kein Netz, keine Pakete außer `torch` und `numpy`.

Eine Lösung je Aufgabe als Datei `<nummer>.py` in einem Ordner (`1.11.py`, `2.6.py`, …). Geprüft wird
der Ordner mit

    python eidl/test_korpus.py --loesungen ORDNER

gegen PyTorch, dasselbe, mit dem der Kurs im Browser rechnet.
Schreib die Lösung nur aus dem Text, nicht aus Wissen über diesen Kurs, und notiere zu jeder Aufgabe,
wo der Text dich hat raten lassen.
"""


def ohne_kopf(text):
    """`_text` beginnt mit `<h2 class="aufgabe-titel" …>Titel</h2>`, einer Leerzeile und
    „*Im Skript: …*" (seit dem 23.11.2026; vorher „**Titel**"). Der Titel steht im Buch schon als
    Überschrift, also fällt die erste Zeile weg."""
    zeilen = text.split("\n")
    if zeilen and zeilen[0].startswith('<h2 class="aufgabe-titel"'):
        zeilen = zeilen[1:]
    return "\n".join(zeilen).lstrip("\n")


def einfuehrung():
    seiten = HIER / "frontend" / "src" / "book" / "seiten" / "Willkommen.json.load_by_url"
    if not seiten.exists():
        return None
    return [s["text"] for s in json.loads(seiten.read_text(encoding="utf-8"))["steps"]]


def stand():
    try:
        h = subprocess.run(["git", "-C", str(HIER), "rev-parse", "--short", "HEAD"], capture_output=True,
                           text=True, check=True).stdout.strip()
        sauber = not subprocess.run(["git", "-C", str(HIER), "status", "--porcelain", "eidl/eidl_corpus",
                                     "core/eidl_steps.py"], capture_output=True, text=True).stdout.strip()
        return f"{date.today().isoformat()}, Stand {h}" + ("" if sauber else " mit ungespeicherten Änderungen am Korpus")
    except (OSError, subprocess.CalledProcessError):
        return date.today().isoformat()


def bausteine(tasks, fassung):
    """Liefert das Buch als Folge von (art, inhalt): art ist 'h1', 'h2', 'md' oder 'code'."""
    teile = [("h1", f"EiDL interaktiv – {TITEL[fassung]}"), ("md", f"*{stand()}, {len(tasks)} Aufgaben.*")]
    if fassung == "text":
        teile.append(("md", ARBEITSWEISE))
    intro = einfuehrung()
    if intro:
        teile.append(("h1", "Einführung, wie sie im Kurs steht"))
        teile += [("html", s) for s in intro]
    welt = None
    for t in tasks:
        if t.welt != welt:
            welt = t.welt
            teile.append(("h1", f"Welt {welt}"))
        teile.append(("h2", f"{t.id} {t.titel}"))
        teile.append(("md", ohne_kopf(_text(t))))
        teile.append(("md", "Im Editor steht dazu:"))
        teile.append(("code", t.vorlage))
        if fassung in ("hinweise", "review"):
            for i, h in enumerate(_hints(t), 1):
                teile.append(("h3", f"Hinweis {i}"))
                teile.append(("md", h))
        if fassung == "review":
            teile.append(("h3", "Musterlösung"))
            teile.append(("code", t.torch))
            teile.append(("md", f"*Quelle: {t.quelle}*"))
    return teile


def als_markdown(teile):
    aus = []
    for art, inhalt in teile:
        if art == "h1":
            aus.append(f"# {inhalt}\n")
        elif art == "h2":
            aus.append(f"## {inhalt}\n")
        elif art == "h3":
            aus.append(f"### {inhalt}\n")
        elif art == "code":
            aus.append("```python\n" + inhalt.rstrip() + "\n```\n")
        elif art == "html":
            # Die Einführung liegt nur gerendert vor; für Markdown-Leser reicht ihr Text.
            aus.append(re.sub(r"\n{3,}", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", inhalt))).strip() + "\n")
        else:
            aus.append(inhalt.rstrip() + "\n")
    return "\n".join(aus)


STIL = """
:root { color-scheme: light; }
body { font: 11pt/1.45 "Source Serif 4", Georgia, serif; color: #1d1d1f; background: #fff;
       max-width: 46em; margin: 2em auto; padding: 0 16px; }
h1 { font: 600 1.6em/1.2 system-ui, sans-serif; margin: 1.6em 0 .6em; break-before: page; }
h1:first-of-type { break-before: auto; }
h2 { font: 600 1.2em/1.25 system-ui, sans-serif; margin: 1.8em 0 .4em; padding-top: .4em;
     border-top: 1px solid #c9c9cf; break-after: avoid; }
h3 { font: 600 .95em system-ui, sans-serif; margin: 1em 0 .3em; color: #4a4a55; break-after: avoid; }
code { font: .9em ui-monospace, "DejaVu Sans Mono", monospace; background: #f1f1f4; padding: 0 .2em;
       border-radius: 3px; }
pre { background: #f6f6f8; border: 1px solid #dedee3; border-radius: 4px; padding: .6em .8em;
      overflow-x: auto; break-inside: avoid; }
pre code { background: none; padding: 0; }
p:has(+ pre) { break-after: avoid; }
pre { break-before: auto; }
@page { size: A4; margin: 18mm 16mm; }
"""


def als_html(teile, titel):
    aus = [f"<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\"><title>{html.escape(titel)}</title>"
           f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><style>{STIL}</style></head><body>"]
    for art, inhalt in teile:
        if art in ("h1", "h2", "h3"):
            aus.append(f"<{art}>{html.escape(inhalt)}</{art}>")
        elif art == "code":
            # Eingerueckt, nicht eingezaeunt: der Renderer des Kurses kennt keine ```-Bloecke und macht
            # daraus eine Zeile Inline-Code (Strang A, Runde 1 §3, derselbe Fehler bei den Hinweisen).
            aus.append(highlighted_markdown("\n".join("    " + z for z in inhalt.rstrip().splitlines())))
        elif art == "html":
            aus.append(inhalt)
        else:
            aus.append(highlighted_markdown(inhalt))
    aus.append("</body></html>")
    return "\n".join(aus)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--welt", nargs="*", help="nur diese Welten, etwa 0 1 2")
    ap.add_argument("--fassung", nargs="*", choices=FASSUNGEN, default=list(FASSUNGEN))
    ap.add_argument("--pdf", action="store_true", help="dazu PDFs drucken (braucht playwright über NODE_PATH)")
    ap.add_argument("--ziel", type=Path, default=ZIEL)
    args = ap.parse_args()

    tasks = [t for t in sichtbare_tasks() if not args.welt or t.welt.split()[0] in args.welt]
    args.ziel.mkdir(parents=True, exist_ok=True)
    geschrieben = []
    for f in args.fassung:
        teile = bausteine(tasks, f)
        name = f"aufgabenbuch_{f}"
        (args.ziel / f"{name}.md").write_text(als_markdown(teile), encoding="utf-8")
        (args.ziel / f"{name}.html").write_text(als_html(teile, f"EiDL – {TITEL[f]}"), encoding="utf-8")
        geschrieben += [args.ziel / f"{name}.md", args.ziel / f"{name}.html"]
        if args.pdf:
            pdf = args.ziel / f"{name}.pdf"
            subprocess.run(["node", str(HIER / "scripts" / "aufgabenbuch_pdf.js"), str(args.ziel / f"{name}.html"),
                            str(pdf)], check=True)
            geschrieben.append(pdf)
    for p in geschrieben:
        print(f"{p.relative_to(HIER)}  {p.stat().st_size:>9,} Bytes".replace(",", " "))
    print(f"{len(tasks)} Aufgaben.")


if __name__ == "__main__":
    main()
