"""Befund 2 des Audits vom 13.11.2026: HTML aus Studierendencode in der Grader-Rueckmeldung.

Der Weg, den diese Probe wirklich abfaehrt (keine Nachbildung):

    eidl/eidl_corpus.ruft()  ->  AssertionError
    core/eidl_steps._hinweis_fuer()
    core/utils.highlighted_markdown()        <- Markdown, reicht rohes HTML durch
    frontend/src/App.js  dangerouslySetInnerHTML

Die CSP faengt `<script>` und `onerror=` ab. Sie faengt `<meta http-equiv=refresh>` NICHT ab:
das leitet den Tab auf eine fremde Adresse um. Darum muss der Text escaped auf die Seite.

Gemessen wird viererlei, und der vierte Punkt ist der, der die Probe ehrlich haelt:

1. Der Fehlertext einer Funktion der Studierenden kommt escaped an.
2. Unser eigenes Markdown funktioniert weiter (sonst waere der Fix zu grob).
3. Der Weg in Backticks (core/eidl_steps.py:143) war schon sicher und bleibt es.
4. Gegenprobe: dieselbe Meldung OHNE fehlertext() kommt roh durch. Faellt dieser Punkt aus,
   misst die Probe nichts mehr -- dann hat jemand highlighted_markdown geaendert, und die
   Punkte 1 bis 3 bestuenden auch ohne den Fix.

    PYTHONPATH=.:eidl .venv/bin/python eidl/grader_proben/rueckmeldung_html.py
"""
import os
os.environ.setdefault("FUTURECODER_LANGUAGE", "de")
import sys
sys.path.insert(0, "eidl")
import numpy as np
import torch

from eidl.eidl_corpus import ruft, fehlertext
from core.eidl_steps import _hinweis_fuer
from core.utils import highlighted_markdown

# Keine Schadwirkung, nur nachweisbar: ein Element, das die CSP durchlaesst.
BOESE = '<meta http-equiv="refresh" content="0;url=https://example.org/">'

fehler = 0
def sagt(gut, text):
    global fehler
    if not gut:
        fehler += 1
    print(f"{'OK  ' if gut else 'FEHL'} {text}")


def html_der_rueckmeldung(ausnahme: Exception) -> str:
    """Genau das, was der Browser bekommt, wenn die Funktion der Studierenden abbricht."""
    def f(x):
        raise ausnahme
    ns = {"torch": torch, "f": f}
    try:
        ruft(ns, "f", "ruft deine Funktion auf", np.array([1.0, 2.0]))
    except AssertionError as e:
        return highlighted_markdown(_hinweis_fuer(str(e)))
    raise SystemExit("ruft() hat nicht abgebrochen -- die Probe misst nichts")


# 1. Der eigentliche Fix
h = html_der_rueckmeldung(RuntimeError(BOESE))
sagt("<meta" not in h, f"kein rohes <meta in der Rueckmeldung ({len(h)} Zeichen)")
sagt("&lt;meta" in h, "der Text ist escaped und damit fuer den Studierenden lesbar")
sagt("RuntimeError" in h, "die Fehlerart steht weiterhin da")

# 2. Unser eigenes Markdown darf der Fix nicht treffen
eigen = highlighted_markdown("Die Funktion `is_orthogonal(v, w)` fehlt – **wirklich**")
sagt("<code>is_orthogonal(v, w)</code>" in eigen, "Backticks werden weiterhin zu <code>")
sagt("<strong>wirklich</strong>" in eigen, "Fettschrift wird weiterhin gerendert")

# 3. Der Weg in Backticks (eidl_steps.py:143) -- war schon sicher, muss es bleiben
in_backticks = highlighted_markdown(f"Das Ergebnis laesst sich nicht pruefen: `RuntimeError: {BOESE}`")
sagt("<meta" not in in_backticks, "Markdown escaped Codespannen weiterhin selbst")

# 4. Gegenprobe: ohne fehlertext() kaeme es roh durch
e = RuntimeError(BOESE)
ohne_fix = highlighted_markdown(_hinweis_fuer(f"`f(...)` bricht ab: {type(e).__name__}: {e}"))
sagt("<meta" in ohne_fix,
     "ohne fehlertext() steht das <meta roh in der Seite -- die Probe kann also fehlschlagen")
sagt(fehlertext(e) != f"{type(e).__name__}: {e}", "fehlertext() veraendert den Text ueberhaupt")

print()
print("Alle Punkte bestanden." if fehler == 0 else f"{fehler} Punkt(e) fehlgeschlagen.")
sys.exit(1 if fehler else 0)
