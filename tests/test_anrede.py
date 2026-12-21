"""Der Kurs siezt, überall, wo Studierende lesen (umgestellt bis zum 27.11.2026).

Gelesen werden die Oberfläche (`translations/ui_de.json`), die Kapitel- und Willkommenstexte
(`core/chapters/`), Startseite und Über-Seite (`deploy/site_texte.py`, `deploy/texte/`), die
sichtbaren Felder jeder Aufgabe (Titel, Frage, Gerüst, Hinweise, Auflösung, Skriptverweis) und alle
Meldungen der Prüfungen. Lernziel, Quelle und Signatur sieht niemand außer der Pflege; sie bleiben
draußen. Gefangen werden die Pronomen, nicht die Imperative: „Klick“ statt „Klicken Sie“ findet
dieser Test nicht, das bleibt dem Lesen.
"""
import ast
import json
import re
import sys
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WURZEL / "eidl"))

DU = re.compile(r"\b(du|dein|deine|deinen|deinem|deiner|deines|dich|dir)\b", re.IGNORECASE)
SICHTBAR = {"titel", "aufgabe", "vorlage", "hinweise", "aufloesung", "skript"}


def _strings(pfad: Path):
    """Alle String-Literale einer Python-Datei außer Docstrings; in T(...)-Aufrufen nur die
    sichtbaren Felder."""
    baum = ast.parse(pfad.read_text(encoding="utf-8"))
    aus = set()
    for k in ast.walk(baum):
        if isinstance(k, (ast.Module, ast.FunctionDef, ast.ClassDef)) and k.body \
                and isinstance(k.body[0], ast.Expr) and isinstance(k.body[0].value, ast.Constant):
            aus.add(id(k.body[0].value))
        if isinstance(k, ast.Call) and getattr(k.func, "id", "") == "T":
            for a in k.keywords:
                if a.arg not in SICHTBAR:
                    aus.update(id(x) for x in ast.walk(a.value))
    for k in ast.walk(baum):
        if isinstance(k, ast.Constant) and isinstance(k.value, str) and id(k) not in aus:
            yield k.lineno, k.value


def _quellen():
    ui = json.loads((WURZEL / "translations/ui_de.json").read_text(encoding="utf-8"))
    for schluessel, text in ui.items():
        yield f"ui_de.json {schluessel}", text
    for md in sorted((WURZEL / "deploy/texte").glob("*.md")):
        for i, zeile in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            yield f"{md.name}:{i}", zeile
    pyfiles = (sorted((WURZEL / "core/chapters").glob("*.py")) + [WURZEL / "deploy/site_texte.py"]
               + sorted((WURZEL / "eidl/eidl_corpus").glob("w*.py"))
               + [WURZEL / "eidl/eidl_corpus/__init__.py", WURZEL / "core/eidl_steps.py"])
    for py in pyfiles:
        # Die Willkommensseite steht in einem Klassen-Docstring: dort ist er sichtbarer Text.
        if py.parent.name == "chapters":
            for k in ast.walk(ast.parse(py.read_text(encoding="utf-8"))):
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    yield f"{py.name}:{k.lineno}", k.value
        else:
            for zeile, text in _strings(py):
                yield f"{py.relative_to(WURZEL)}:{zeile}", text


def test_nirgends_ein_du():
    treffer = [(wo, m.group(0), text[max(0, m.start() - 30):m.end() + 30].replace("\n", " "))
               for wo, text in _quellen() for m in [DU.search(text)] if m]
    assert treffer == [], "\n".join(f"{wo}: „{wort}“ in …{ausschnitt}…" for wo, wort, ausschnitt in treffer)


@pytest.mark.parametrize("text", ["Hast du `requires_grad=True` gesetzt?", "In deinem Code fehlt etwas."])
def test_gegenprobe_faengt_ein_du(text):
    # Faellt diese Probe um, prueft der Test darueber nichts mehr.
    assert DU.search(text)
