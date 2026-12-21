"""Schreibt `frontend/public/eidl_felder.json`: die bearbeitbaren Textfelder jeder Aufgabe.

Die gebaute Seite zeigt nur den zusammengesetzten Text (`core/eidl_steps.py::_text`). Für die
Moderation mit `?mod=1` braucht der Browser die Felder einzeln -- genau die, die auch
`eidl/patch_korpus.py` zurückschreiben kann, und unter dem Namen, unter dem der Step in pages.json
ankommt (`step_name`).

    python -m scripts.generate_eidl_felder [ziel.json]

Die Datei wird nur geladen, wenn `?mod=1` in der Adresse steht; im Normalbetrieb kostet sie nichts.
Ihr Inhalt ist derselbe Text, der ohnehin auf den Seiten steht -- nichts Nichtöffentliches.
"""
import json
import sys
from pathlib import Path

from core.eidl_steps import sichtbare_tasks, step_name
from eidl_corpus import LISTENFELDER, TEXTFELDER


def felder() -> dict:
    aufgaben = {}
    for task in sichtbare_tasks():
        werte = {}
        for feld in TEXTFELDER:
            wert = getattr(task, feld)
            if feld in LISTENFELDER:
                werte[feld] = list(wert or [])
                # Die Moderation trennt die Elemente eines Listenfelds durch eine eigene Zeile
                # `---` (`src/eidl/Moderation.js`). Seit dem 19.11.2026 duerfen Elemente mehrzeilig
                # sein -- die Hinweisketten enden mit einem Codegeruest. Was dort nicht stehen darf,
                # ist der Trenner selbst: ein Element mit einer Zeile `---` kaeme als zwei zurueck.
                for element in werte[feld]:
                    if any(z.strip().startswith("---") for z in element.split("\n")):
                        raise SystemExit(f"{task.id}/{feld}: ein Element enthält eine Zeile `---`; das ist "
                                         f"der Trenner der Moderation, so kaeme es als zwei Elemente zurueck.")
            else:
                werte[feld] = wert or ""
        aufgaben[step_name(task)] = dict(id=task.id, welt=task.welt, quelle=task.quelle, felder=werte)
    return dict(format="eidl-felder/1", felder=list(TEXTFELDER), listenfelder=sorted(LISTENFELDER),
                aufgaben=aufgaben)


def main() -> None:
    ziel = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("frontend/public/eidl_felder.json")
    daten = felder()
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{ziel}: {len(daten['aufgaben'])} Aufgaben, {ziel.stat().st_size / 1024:.0f} kB")


if __name__ == "__main__":
    main()
