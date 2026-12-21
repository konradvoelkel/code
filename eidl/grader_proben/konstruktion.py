"""Entscheidung 3 aus GRADER_001: die Konstruktionsaufgaben nach dem 0.3-Muster.

Der Grader ruft die Funktion der Studierenden mit eigenen Eingaben auf. Gemessen wird je Aufgabe:

1. die Musterloesung besteht weiter (siehe test_korpus.py),
2. die alte Abkuerzung -- das erwartete Ergebnis hinschreiben -- faellt durch,
3. die *naechste* Abkuerzung faellt auch durch: eine Funktion liegt vor, aber eine falsche. Das
   ist der Punkt, an dem "der Grader ruft auf" sich von "der Grader fragt Namen ab" unterscheidet.

    PYTHONPATH=.:eidl .venv/bin/python eidl/grader_proben/konstruktion.py
"""
import sys
sys.path.insert(0, "eidl")
import numpy as np
import torch
from eidl.eidl_corpus import TASKS, als_tensoren

_NEUN = "torch.tensor([0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])"

# (Aufgabe, [(Beschreibung, Code), ...]) -- alle sollen durchfallen.
ABK = {
 "5.1": [("vier feste Vektoren (die alte Abkuerzung)",
          f"relu = tanh = silu = leaky = {_NEUN}\nrelu_b = tanh_b = silu_b = leaky_b = {_NEUN}"),
         ("vier Funktionen, aber leaky ist relu",
          "relu = lambda x: x.relu()\ntanh = lambda x: torch.tanh(x)\n"
          "silu = lambda x: x * torch.sigmoid(x)\nleaky = lambda x: x.relu()")],
 "5.2": [("fester Vektor", "betrag = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])"),
         ("Funktion, die die Eingabe durchreicht", "betrag = lambda x: x")],
 "5.3": [("die XOR-Spalte hingeschrieben", "xor = torch.tensor([0.0, 1.0, 1.0, 0.0])"),
         ("Funktion, die die Wahrheitstafel-Spalte zurueckgibt",
          "xor_netz = lambda X: torch.tensor([0.0, 1.0, 1.0, 0.0])")],
 "5.4": [("die sieben Quadrate hingeschrieben", "Q = torch.tensor([9.0, 4.0, 1.0, 0.0, 1.0, 4.0, 9.0])"),
         ("Q = x**2 (bestand bis heute, der Hinweis sagte es selbst)", "Q = lambda x: x ** 2")],
 "5.5": [("festes Produkt", "produkt = torch.tensor([0.0, 0.0, 0.0, 0.0, 0.0])"),
         ("Funktion, die die Eingabe ignoriert", "produkt = lambda x, y: torch.zeros(*x.shape)")],
 "5.6": [("Zielmuster hingeschrieben (die alte Abkuerzung)",
          "x = torch.linspace(0, 3, 301)\nf = ((x >= 1) & (x <= 2)).float()"),
         ("dasselbe als Funktion", "f = lambda x: ((x >= 1) & (x <= 2)).float()"),
         ("die gemessene Luecke aus Entscheidung 2: Stufe, beide Spruenge auf 0.5",
          "def f(x):\n    stufe = ((x >= 1) & (x <= 2)).float()\n"
          "    kante = ((x == 1) | (x == 2)).float()\n    return (1 - kante) * stufe + 0.5 * kante")],
 "5.7": [("beide Gitter hingeschrieben",
          "x = torch.linspace(0, 3, 13)\nr = torch.relu\n"
          "dreieck = 2 * r(x - 1) - 4 * r(x - 1.5) + 2 * r(x - 2)\n"
          "trapez = 4 * r(x - 1) - 4 * r(x - 1.25) - 4 * r(x - 1.75) + 4 * r(x - 2)"),
         ("Dreieck ohne den dritten Knick (laeuft rechts davon)",
          "r = torch.relu\ndreieck = lambda x: 2 * r(x - 1) - 4 * r(x - 1.5)\n"
          "trapez = lambda x: 4 * r(x - 1) - 4 * r(x - 1.25) - 4 * r(x - 1.75) + 4 * r(x - 2)")],
 "5.8": [("die Loesung des einen Systems hingeschrieben",
          "w = torch.tensor([0.5, 1.0, 0.5])\nnorm2 = torch.tensor(1.5)"),
         ("Funktion, die immer dieselbe Loesung zurueckgibt",
          "min_norm = lambda X, y: torch.tensor([0.5, 1.0, 0.5])"),
         ("die Gerade x + 1: loest das erste System, aber nicht mit kleinster Norm",
          "min_norm = lambda X, y: torch.tensor([1.0, 1.0, 0.0])")],
 "10.6": [("zwei Wahrheitswerte (die alte Abkuerzung)", "g_grad_nach_D = True\ng_grad_nach_G = True"),
          ("leere Funktionen", "def d_schritt(*a): pass\ndef g_schritt(*a): pass"),
          ("D-Schritt ohne detach",
           "bce = torch.nn.BCELoss()\n"
           "def d_schritt(G, D, z, x_echt):\n"
           "    echt, falsch = torch.sigmoid(D(x_echt)), torch.sigmoid(D(G(z)))\n"
           "    (bce(echt, torch.ones(*echt.shape)) + bce(falsch, torch.zeros(*falsch.shape))).backward()\n"
           "def g_schritt(G, D, z):\n    score = torch.sigmoid(D(G(z)))\n"
           "    bce(score, torch.ones(*score.shape)).backward()")],
}

T = {t.id: t for t in TASKS}
offen = []
print(f"{len(ABK)} Aufgaben, {sum(len(v) for v in ABK.values())} Abkuerzungen\n")
for tid, faelle in ABK.items():
    t = T[tid]
    print(f"{tid}  {t.titel}")
    ns = {"torch": torch, "np": np}
    ns.update(als_tensoren(ns, t.make_data()))
    try:
        exec(t.torch, ns)                   # noqa: S102
        t.check(ns, t.make_data())
        print("    BESTEHT   Musterloesung (PyTorch)")
    except Exception as e:                  # noqa: BLE001
        print(f"    FEHLER    Musterloesung: {type(e).__name__}: {str(e)[:70]}")
        offen.append(f"{tid} Musterloesung")
    for name, code in faelle:
        ns = {"torch": torch, "np": np}
        ns.update(als_tensoren(ns, t.make_data()))
        try:
            exec(code, ns)                  # noqa: S102
            t.check(ns, t.make_data())
            print(f"    BESTEHT   {name}  <-- offen")
            offen.append(f"{tid} {name}")
        except AssertionError as e:
            print(f"    abgelehnt {name}: {str(e)[:92]}")
        except Exception as e:              # noqa: BLE001
            print(f"    Fehler    {name}: {type(e).__name__}: {str(e)[:70]}")
    print()

print("Alle Musterloesungen bestehen, alle Abkuerzungen fallen durch." if not offen
      else "OFFEN: " + "; ".join(offen))
