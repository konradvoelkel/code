"""Prototyp: die Pruefung von 7.7 so, dass eine leere Abbildung nicht mehr durchkommt.

Heute laeuft die Schleife `for name, (p, g) in ns["paare"].items()` ueber ein leeres Dict einfach
nicht -- `paare = {}` und `loss = 0.0` bestehen. Das ist kein Abkuerzungs-, sondern ein
Pruefungsfehler: auch wer ehrlich das falsche Dict uebergibt, bekommt „bestanden“.
"""
import sys
sys.path.insert(0, "eidl")
import numpy as np
import torch
from eidl.eidl_corpus import TASKS, als_tensoren, to_np

ERWARTETE_FORMEN = sorted([(4, 1, 3, 3), (4,), (3, 36), (3,)])   # conv.weight, conv.bias, lin.weight, lin.bias


def check_cnn_neu(ns, d):
    paare = ns.get("paare")
    assert isinstance(paare, dict) and paare, "`paare` ist leer – erwartet werden alle Parameter des Netzes"
    formen = sorted(tuple(p.shape) for p, _ in paare.values())
    assert formen == ERWARTETE_FORMEN, (
        f"`paare` enthält {len(paare)} Parameter mit den Formen {formen}; erwartet sind "
        f"Gewicht und Bias beider Schichten, also {ERWARTETE_FORMEN}")
    for name, (p, g) in paare.items():
        assert g is not None, f"{name}: kein Gradient"
        assert tuple(to_np(g).shape) == tuple(p.shape), f"{name}: grad-Shape {to_np(g).shape} ≠ {tuple(p.shape)}"
        assert np.abs(to_np(g)).sum() > 0, f"{name}: der Gradient ist überall 0 – ist der Tensor vom Graphen getrennt?"
    verlust = float(to_np(ns["loss"]))
    assert np.isfinite(verlust) and verlust > 0, f"loss = {verlust}, erwartet eine positive endliche Zahl"


t = next(x for x in TASKS if x.id == "7.7")
daten = t.make_data()

def lauf(code, name, pruefung):
    ns = {"torch": torch, "np": np}
    ns.update(als_tensoren(ns, daten))
    try:
        exec(code, ns)                 # noqa: S102
        pruefung(ns, daten)
        return f"  BESTEHT  {name}"
    except AssertionError as e:
        return f"  abgelehnt {name}: {str(e)[:80]}"
    except Exception as e:             # noqa: BLE001
        return f"  Fehler    {name}: {type(e).__name__}: {str(e)[:60]}"

ABK = {"leeres Dict (heutige Abkuerzung)": "paare = {}\nloss = 0.0"}

# Stand 13.11.2026: der Schluesselkonflikt in der Musterloesung ist repariert (Commit nach
# GRADER_001). `t.torch` praefixt die Namen, also enthaelt `paare` alle vier Parameter. KAPUTT
# stellt die alte Fassung wieder her, damit messbar bleibt, warum die heutige Pruefung geschwiegen
# hat: sie iteriert ueber das, was da ist, und sah nur 2 von 4 Parametern.
KAPUTT = t.torch.replace(
    "paare = {f'{teil}.{n}': (p, p.grad) for teil, modul in (('conv', conv), ('lin', lin))\n"
    "         for n, p in modul.named_parameters()}",
    "paare = {n: (p, p.grad) for n, p in list(conv.named_parameters()) + list(lin.named_parameters())}")
assert KAPUTT != t.torch, "die alte Fassung liess sich nicht herstellen – ist t.torch geaendert worden?"

print("--- heutige Pruefung ---")
print(lauf(t.torch, "Musterlösung (repariert)", t.check))
print(lauf(KAPUTT, "alte Musterlösung mit Schlüsselkonflikt", t.check))
for n, c in ABK.items():
    print(lauf(c, n, t.check))

print("--- vorgeschlagene Pruefung ---")
print(lauf(t.torch, "Musterlösung (repariert)", check_cnn_neu))
print(lauf(KAPUTT, "alte Musterlösung mit Schlüsselkonflikt", check_cnn_neu))
print(lauf(t.torch.replace("loss.backward()", "pass"), "repariert, aber ohne backward()", check_cnn_neu))
for n, c in ABK.items():
    print(lauf(c, n, check_cnn_neu))

print("--- Zahl der geprueften Parameter ---")
for name, code in (("repariert", t.torch), ("alt", KAPUTT)):
    ns = {"torch": torch, "np": np}
    ns.update(als_tensoren(ns, daten))
    exec(code, ns)                     # noqa: S102
    print(f"  {name}: {len(ns['paare'])} Paare, Namen {sorted(ns['paare'])}")
