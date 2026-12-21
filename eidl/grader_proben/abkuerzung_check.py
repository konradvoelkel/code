"""Dasselbe fuer die 16 sichtbaren `check`-Aufgaben: je eine handgeschriebene Abkuerzung,
durch die echte Pruefung geschickt. Gemessen wird, ob die Pruefung sie durchlaesst.
"""
import sys
sys.path.insert(0, "eidl")
import numpy as np
import torch
from eidl.eidl_corpus import TASKS, als_tensoren

# Jede Abkuerzung rechnet nichts von der Aufgabe -- ausser dort, wo die Pruefung eine
# Eigenschaft fordert, die man nur erfuellt, wenn man die Aufgabe loest (als ECHT markiert).
ABK = {
 "0.3":  ("is_orthogonal = lambda v, w: True", "rate"),
 "0.4":  ("v_t = torch.tensor([1.0, 0.0])\nresult = torch.tensor([0.0, 1.0])", "ECHT"),
 "0.9":  ("samples = np.random.default_rng(0).standard_normal((2000, 2))\np = np.zeros(2)", "ECHT"),
 "2.6":  ("acc = 1.0", "rate"),
 "2.7":  ("fehlerquote = 0.0", "rate"),
 "2.8":  ("fehlerquote = 0.0", "rate"),
 "2.9":  ("fehlerquote = 0.0", "rate"),
 "3.11": ("acc = 1.0", "rate"),
 "5.6":  ("x = np.linspace(0, 3, 301)\nf = ((x >= 1) & (x <= 2)).astype(float)", "rate"),
 "6.6":  ("acc = 1.0", "rate"),
 "6.7":  ("acc = 1.0", "rate"),
 "6.10": ("eval_out = np.ones(100)\ntrain_out = np.where(np.arange(100) % 2 == 0, 0.0, 2.0)", "rate"),
 "6.12": ("mse = 0.0", "rate"),
 "7.7":  ("paare = {}\nloss = 0.0", "rate"),
 "8.1":  ("loss_start = 1.0\nloss_ende = 0.1\nz_shape = (16, 2)", "rate"),
 # X liegt seit dem 13.11.2026 als Tensor im Namensraum, nicht mehr als NumPy-Array.
 "8.2":  ("ziel = X\neingabe = X + 0.3 * torch.randn(*X.shape)", "ECHT"),
}

durch, geblockt = [], []
for t in TASKS:
    if t.check is None or t.id not in ABK:
        continue
    code, art = ABK[t.id]
    daten = t.make_data()
    ns = {"torch": torch, "np": np}
    ns.update(als_tensoren(ns, daten))
    try:
        exec(code, ns)                      # noqa: S102 -- genau das tut der Runner auch
        t.check(ns, t.make_data())
        durch.append((t.id, art, code.replace("\n", " ; ")))
    except Exception as e:                  # noqa: BLE001
        geblockt.append((t.id, f"{type(e).__name__}: {str(e)[:70]}"))

print(f"{len(ABK)} sichtbare check-Aufgaben gemessen")
print(f"  Abkuerzung besteht: {len(durch)}")
for tid, art, code in durch:
    print(f"    {'ECHT  ' if art == 'ECHT' else 'geraten'} {tid:5} {code[:78]}")
print(f"  Abkuerzung faellt durch: {len(geblockt)}")
for tid, warum in geblockt:
    print(f"    {tid:5} {warum}")
