"""Die Annahme hinter `frontend/src/vorlage.js` festhalten.

`_.template` aus lodash ist am 18.11.2026 durch zwanzig Zeilen ersetzt worden
(`frontend/src/vorlage.js`), weil die acht Aufrufstellen davon nur eine Faehigkeit benutzen:
`${name}` durch einen Wert ersetzen. Das ist eine **Annahme ueber die Texte**, und Annahmen
ueber Texte altern -- eine neunte Vorlage mit `<% if %>` wuerde sonst still falsch gerendert.

Darum diese Pruefung: kein Oberflaechentext darf lodash-Vorlagensyntax tragen.
"""
import json
import re
from pathlib import Path

import pytest

HIER = Path(__file__).resolve().parent.parent
TEXTE = HIER / "translations" / "ui_de.json"

# Die drei Formen, die lodash kennt und `vorlage.js` nicht:
#   <%  ... %>   Ablaufsteuerung
#   <%= ... %>   eingesetzt, nicht maskiert
#   <%- ... %>   eingesetzt und maskiert
LODASH_SYNTAX = re.compile(r"<%")


def _texte():
    return json.loads(TEXTE.read_text(encoding="utf-8"))


def test_keine_lodash_vorlagensyntax():
    schlecht = {k: v for k, v in _texte().items()
                if isinstance(v, str) and LODASH_SYNTAX.search(v)}
    assert not schlecht, (
        "Diese Texte benutzen lodash-Vorlagensyntax, die `frontend/src/vorlage.js` nicht kann:\n"
        + "\n".join(f"  {k}: {v!r}" for k, v in schlecht.items())
        + "\nEntweder auf ${name} umschreiben oder lodash/template zurueckholen "
          "(und dann auch diese Pruefung).")


@pytest.mark.parametrize("name", [
    "frontend.internal_error_start",
    "frontend.toc_steps",
    "frontend.assessment_passed_tests",
    "frontend.function_exercise",
    "frontend.function_exercise_goal",
    "frontend.non_function_exercise",
    "frontend.hints_progress",
    "frontend.repeated_frames_description",
])
def test_die_acht_vorlagen_haben_platzhalter(name):
    """Die acht Texte, die wirklich durch `_.template` laufen -- namentlich.

    Eine Vorlage ohne Platzhalter waere entweder ein Fehler in der Uebersetzung oder eine
    Aufrufstelle, die keine Vorlage mehr braucht. Beides soll auffallen.
    """
    texte = _texte()
    assert name in texte, f"{name} fehlt in {TEXTE.name}"
    assert re.search(r"\$\{\s*\w+\s*\}", texte[name]), \
        f"{name} hat keinen ${{name}}-Platzhalter: {texte[name]!r}"


def test_ersetzung_wie_lodash():
    """Dasselbe Ergebnis wie `_.template` -- nachgerechnet statt behauptet.

    Nachgebildet wird hier die Regel aus `vorlage.js`; dass der Browser sie genauso anwendet,
    misst `eidl/e2e/ui_befunde.js` an den gerenderten Texten.
    """
    def vorlage(text):
        return lambda daten: re.sub(r"\$\{\s*(\w+)\s*\}",
                                    lambda m: str(daten[m.group(1)]), text)

    assert vorlage("${done} von ${total} Aufgaben")({"done": 3, "total": 14}) \
        == "3 von 14 Aufgaben"
    assert vorlage("ohne Platzhalter")({}) == "ohne Platzhalter"
    with pytest.raises(KeyError):
        vorlage("${fehlt}")({})
