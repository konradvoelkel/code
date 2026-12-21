"""Prototyp: 10.6 so gestellt, dass der Grader die Funktionen der Studierenden aufruft.

Nicht im Korpus -- nur hier, um das Muster zu messen. Der Grader baut sein eigenes G, D, z und
x_echt und sieht danach den Zustand *seiner* Objekte an. Es gibt keinen gemeldeten Wert, dem er
glauben muesste, und keine feste Antwort zum Abschreiben.
"""
import sys
sys.path.insert(0, "eidl")
import numpy as np
import torch


def check_gan(ns, d):
    for name in ("d_schritt", "g_schritt"):
        if name not in ns or not callable(ns[name]):
            raise AssertionError(f"Die Funktion `{name}(...)` fehlt – der Grader ruft sie mit seinem "
                                 f"eigenen Generator und Diskriminator auf.")
    t = ns["torch"]
    t.manual_seed(7)
    G, D = t.nn.Linear(2, 3), t.nn.Linear(3, 1)
    z, x_echt = t.randn(4, 2), t.randn(4, 3)

    ns["d_schritt"](G, D, z, x_echt)
    if D.weight.grad is None or float(D.weight.grad.abs().sum()) == 0:
        raise AssertionError("Nach dem D-Schritt hat der Diskriminator keinen Gradienten – der Schritt "
                             "ist nicht gelaufen.")
    if G.weight.grad is not None and float(G.weight.grad.abs().sum()) > 0:
        raise AssertionError("Nach dem D-Schritt hat der Generator einen Gradienten. Fehlt `detach()`?")

    for p in list(D.parameters()) + list(G.parameters()):
        p.grad = None
    ns["g_schritt"](G, D, z)
    if G.weight.grad is None or float(G.weight.grad.abs().sum()) == 0:
        raise AssertionError("Nach dem G-Schritt hat der Generator keinen Gradienten – der Gradient muss "
                             "durch D hindurch bis in G fliessen.")


# ---------- die Musterloesung (PyTorch-Syntax, so wie Studierende schreiben) ----------
MUSTER = """
bce = torch.nn.BCELoss()

def d_schritt(G, D, z, x_echt):
    fake = G(z)
    loss = bce(torch.sigmoid(D(x_echt)), torch.ones(4, 1)) + \\
           bce(torch.sigmoid(D(fake.detach())), torch.zeros(4, 1))
    loss.backward()

def g_schritt(G, D, z):
    loss = bce(torch.sigmoid(D(G(z))), torch.ones(4, 1))
    loss.backward()
"""

ABKUERZUNGEN = {
    "zwei True (die heutige Abkuerzung)": "g_grad_nach_D = True\ng_grad_nach_G = True",
    "leere Funktionen": "def d_schritt(*a): pass\ndef g_schritt(*a): pass",
    "D-Schritt ohne detach": MUSTER.replace("fake.detach()", "fake"),
    "nur der G-Schritt": MUSTER.replace("    loss.backward()\n\ndef g_schritt", "    pass\n\ndef g_schritt", 1),
}

def lauf(code, name):
    ns = {"torch": torch, "np": np}
    try:
        exec(code, ns)                 # noqa: S102
        check_gan(ns, {})
        return f"  BESTEHT  {name}"
    except AssertionError as e:
        return f"  abgelehnt {name}: {str(e)[:78]}"
    except Exception as e:             # noqa: BLE001
        return f"  Fehler    {name}: {type(e).__name__}: {str(e)[:60]}"

print(lauf(MUSTER, "Musterlösung"))
for name, code in ABKUERZUNGEN.items():
    print(lauf(code, name))
