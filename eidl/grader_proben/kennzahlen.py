"""Entscheidung 2 aus GRADER_001: die zwoelf Pruefungen, die einer gemeldeten Kennzahl glaubten.

Gemessen wird dreierlei, je Aufgabe:

1. die Musterloesung besteht weiter (siehe test_korpus.py),
2. die alte Abkuerzung -- nur die Zahl hinschreiben -- faellt durch,
3. die *naechste* Abkuerzung faellt auch durch: ein Artefakt liegt vor, aber ein erfundenes.
   Das ist der Punkt, an dem Nachrechnen sich von „Namen abfragen“ unterscheidet.

    PYTHONPATH=.:eidl .venv/bin/python eidl/grader_proben/kennzahlen.py
"""
import sys
sys.path.insert(0, "eidl")
import numpy as np
import torch
from eidl.eidl_corpus import TASKS, als_tensoren

# (Aufgabe, [(Beschreibung, Code), ...]) -- alle sollen durchfallen.
ABK = {
 "2.6":  [("nur die Zahl", "acc = 1.0"),
          ("w erfunden, Zahl behauptet", "w = torch.zeros(3)\nacc = 1.0")],
 "2.7":  [("nur die Zahl", "fehlerquote = 0.0"),
          ("w erfunden, Zahl behauptet", "w = torch.zeros(3)\nfehlerquote = 0.0")],
 "2.8":  [("nur die Zahl", "fehlerquote = 0.0"),
          ("w erfunden, Zahl behauptet", "w = torch.zeros(5)\nfehlerquote = 0.0")],
 "2.9":  [("nur die Zahl", "fehlerquote = 0.0"),
          ("w erfunden, Zahl behauptet", "w = torch.zeros(3)\nfehlerquote = 0.0")],
 "3.11": [("nur die Zahl", "acc = 1.0"),
          ("w erfunden, Zahl behauptet", "w = torch.zeros(3)\nacc = 1.0")],
 "6.6":  [("nur die Zahl", "acc = 1.0"),
          ("Modell, das alles auf 1 sagt", "modell = lambda t: torch.ones(4)\nacc = 1.0")],
 "6.7":  [("nur die Zahl", "acc = 1.0"),
          ("Modell, das alles auf 1 sagt", "modell = lambda t: torch.ones(100)\nacc = 1.0")],
 "6.12": [("nur die Zahl", "mse = 0.0"),
          ("Netz, das 0 ausgibt", "netz = lambda t: t * 0.0\nmse = 0.0")],
 "7.7":  [("leere Abbildung", "paare = {}\nloss = 0.0"),
          ("zwei Parameter statt vier (der alte Schluesselkonflikt)",
           "conv, lin = torch.nn.Conv2d(1, 4, 3), torch.nn.Linear(4 * 3 * 3, 3)\n"
           "logits = lin(torch.nn.Flatten()(torch.nn.MaxPool2d(2)(torch.relu(conv(torch.tensor(X))))))\n"
           "loss = torch.nn.CrossEntropyLoss()(logits, torch.tensor(y))\nloss.backward()\n"
           "paare = {n: (p, p.grad) for n, p in list(conv.named_parameters()) + list(lin.named_parameters())}")],
 "8.1":  [("drei Zahlen behauptet", "loss_start = 1.0\nloss_ende = 0.1\nz_shape = (16, 2)"),
          ("Encoder/Decoder, die nichts lernen, dazu ein grosses loss_start",
           "torch.manual_seed(0)\nencode, decode = torch.nn.Linear(6, 2), torch.nn.Linear(2, 6)\n"
           "Xt = torch.tensor(X)\nloss_start = 100.0\n"
           "loss_ende = torch.nn.MSELoss()(decode(encode(Xt)), Xt).item()\nz_shape = (16, 2)")],
}
# 6.10 steht bewusst nicht in der Liste: dort ist die Abkuerzung die Loesung. Wer 1000 Einsen so
# umschreibt, dass die Haelfte 0 ist und der Rest genau 2, hat Dropout verstanden -- wie bei 0.4,
# 0.9 und 8.2 fragt die Pruefung nach einer Eigenschaft, die man nur mit der Sache erfuellt.

# Diese Luecke war am 13.11.2026 offen und ist hier stehen geblieben, damit sie gemessen bleibt:
# wer das Zielmuster hinschrieb und beide Sprungstellen auf 0.5 setzte, bestand 5.6. Entscheidung 3
# hat sie am selben Tag geschlossen -- 5.6 nimmt jetzt eine Funktion, und der Grader fragt dicht
# neben der Kante nach. Der Fall steht hier in der Fassung, die es nach der Umstellung noch gibt
# (eine Funktion statt eines Vektors); die ganze Messung dazu steht in konstruktion.py.
LUECKEN = {
 "5.6": [("Stufe als Funktion, beide Spruenge auf 0.5 gesetzt",
          "def f(x):\n    stufe = ((x >= 1) & (x <= 2)).float()\n"
          "    kante = ((x == 1) | (x == 2)).float()\n    return (1 - kante) * stufe + 0.5 * kante")],
}

T = {t.id: t for t in TASKS}
offen = []
print(f"{len(ABK)} Aufgaben, {sum(len(v) for v in ABK.values())} Abkuerzungen\n")
for tid, faelle in ABK.items():
    t = T[tid]
    print(f"{tid}  {t.titel}")
    # 1. Musterloesung
    ns = {"torch": torch, "np": np}
    ns.update(als_tensoren(ns, t.make_data()))
    try:
        exec(t.torch, ns)                   # noqa: S102
        t.check(ns, t.make_data())
        print("    BESTEHT   Musterloesung (PyTorch)")
    except Exception as e:                  # noqa: BLE001
        offen.append((tid, "Musterloesung scheitert", f"{type(e).__name__}: {e}"))
        print(f"    FEHLER    Musterloesung: {type(e).__name__}: {str(e)[:70]}")
    # 2./3. Abkuerzungen
    for was, code in faelle:
        ns = {"torch": torch, "np": np}
        ns.update(als_tensoren(ns, t.make_data()))
        try:
            exec(code, ns)                  # noqa: S102
            t.check(ns, t.make_data())
            offen.append((tid, was, "besteht"))
            print(f"    BESTEHT!  {was}")
        except AssertionError as e:
            print(f"    abgelehnt {was}: {str(e)[:72]}")
        except Exception as e:              # noqa: BLE001
            offen.append((tid, was, f"unsaubere Meldung {type(e).__name__}"))
            print(f"    FEHLER    {was}: {type(e).__name__}: {str(e)[:60]}")

print("\nBekannte Luecke aus Entscheidung 2, inzwischen von Entscheidung 3 geschlossen:")
for tid, faelle in LUECKEN.items():
    t = T[tid]
    for was, code in faelle:
        ns = {"torch": torch, "np": np}
        ns.update(als_tensoren(ns, t.make_data()))
        try:
            exec(code, ns)                  # noqa: S102
            t.check(ns, t.make_data())
            print(f"  {tid:5} besteht weiter: {was}")
        except Exception as e:              # noqa: BLE001
            print(f"  {tid:5} faellt inzwischen durch: {was} ({str(e)[:50]})")

print()
if offen:
    print(f"OFFEN: {len(offen)}")
    for tid, was, warum in offen:
        print(f"  {tid:5} {was}: {warum}")
else:
    print("Alle Musterloesungen bestehen, alle Abkuerzungen fallen durch.")
