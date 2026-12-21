"""Die Lücke aus dem Gerüst wird als Lücke gemeldet (27.11.2026, Kapitel 5 und 6).

Vorher brach `x * ...` im Rumpf einer Funktion mit einem TypeError über 'ellipsis' ab, und eine
nackte `...`-Zeile anstelle von `loss.backward()` lief ohne Fehler durch; beide Male sprach die
Meldung von etwas anderem. `_luecken` in `core/eidl_steps.py` findet die Zeilen im Quelltext.
Fällt diese Datei um, sieht eine Studierende mit einem unveränderten Gerüst wieder eine Meldung,
die nicht auf die Lücke zeigt.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eidl"))

from core.eidl_steps import _luecken  # noqa: E402
from eidl_corpus import TASKS  # noqa: E402


def test_formen_der_luecke():
    code = "a = ...\nfor i in r:\n    ...\nf(x * ...)\nb = M[...]\nc = x[..., 0]\n"
    assert _luecken(code) == [1, 3, 4, 5]


def test_jedes_geruest_hat_eine_luecke_und_keine_loesung():
    mit_vorlage = [t for t in TASKS if t.vorlage]
    assert mit_vorlage
    ohne = [t.id for t in mit_vorlage if not _luecken(t.vorlage)]
    in_loesung = [t.id for t in mit_vorlage if _luecken(t.torch)]
    assert ohne == [] and in_loesung == []
