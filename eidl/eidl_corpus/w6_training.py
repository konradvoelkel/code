"""Welt 6 – Training: lineare Schichten, Gradientenabstieg, SGD/Momentum/Adam, MLP, Mini-Batches (Kap. 5/8/13/14/26, Blatt 4).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel, Daten und
Prüfung sind aus der früheren Fassung übernommen; die steht in der Git-Geschichte.
"""
import numpy as np

from . import T, aufrufbar, gefordert, nachgerechnet, tensor_wie, to_np
from .data import make_moons, xor

W = "6 Training & Optimierer"

T(id="6.1", welt=W, titel="Wie viele Parameter hat eine Schicht?",
  quelle="assess (nn.Linear, 14 Code-Fragen); Kap. 5 (Linear wirkt auf die letzte Achse)",
  lernziel="`torch.nn.Linear(n, m)` hat n·m + m Parameter. Das Gewicht hat den Shape (m, n).",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Die Batch-Achse“",
  aufgabe="Eine Schicht `torch.nn.Linear(3, 2)` macht aus drei Merkmalen zwei. Wie viele Parameter "
          "hat sie, welchen Shape hat ihr Gewicht, und was kommt bei einer Eingabe mit dem Shape (5, "
          "7, 3) heraus?\n\n"
          "Sagen Sie es vorher. Dann ergänzen Sie, woher die Parameter kommen, und führen den Code "
          "aus: `lin.parameters()` liefert sie, `p.numel()` zählt die Einträge eines Tensors.",
  vorlage="lin = torch.nn.Linear(3, 2)\n"
          "out_shape = tuple(lin(torch.ones(4, 3)).shape)\nw_shape = tuple(lin.weight.shape)\n\n"
          "# alle Parameter: Gewicht und Bias\nn_param = sum(p.numel() for p in ...)\n\n"
          "# drei Achsen statt zwei\n"
          "out_shape_3d = tuple(lin(torch.ones(5, 7, 3)).shape)\n"
          "print(out_shape, w_shape, n_param, out_shape_3d)",
  hinweise=["Summiert wird über alle Parameter-Tensoren der Schicht, also über Gewicht und Bias.",
            "`n_param = sum(p.numel() for p in lin.parameters())`."],
  aufloesung="8 Parameter: 3·2 Gewichte und 2 Biases, allgemein n·m + m. Das Gewicht hat den Shape (2, "
             "3), eine Zeile je Ausgabe-Neuron, nicht (3, 2).\n\n"
             "Und aus (5, 7, 3) wird (5, 7, 2): Die Schicht wirkt nur auf die letzte Achse und lässt "
             "alle davor in Ruhe. Einen Batch muss man darum vorher nicht flachklopfen.",
  ops=["nn.Linear", "parameters", "numel"],
  signatur="out_shape, w_shape, out_shape_3d: Shape-Tupel; n_param: int",
  ref=lambda d: dict(out_shape=(4, 2), w_shape=(2, 3), n_param=8, out_shape_3d=(5, 7, 2)),
  torch="lin = torch.nn.Linear(3, 2)\n"
        "out_shape = tuple(lin(torch.ones(4, 3)).shape)\nw_shape = tuple(lin.weight.shape)\n\n"
        "# alle Parameter: Gewicht und Bias\n"
        "n_param = sum(p.numel() for p in lin.parameters())\n\n# drei Achsen statt zwei\n"
        "out_shape_3d = tuple(lin(torch.ones(5, 7, 3)).shape)\n"
        "print(out_shape, w_shape, n_param, out_shape_3d)",
  hinweiskette=True)

T(id="6.2", welt=W, titel="Eine Gerade per Gradientenabstieg",
  quelle="Kap. 8; DS-Skript lineare Regression",
  lernziel="Die Schleife macht vier Dinge: Forward, MSE, `backward()`, Update ohne Graph.",
  skript="Kapitel 8 „Gradientenabstieg“, Abschnitt „Der Algorithmus“",
  aufgabe="Die 20 Punkte in `x` und `y` liegen auf der Geraden y = 2x + 1. Findet der "
          "Gradientenabstieg w = 2 und b = 1, wenn er bei 0 startet?\n\n"
          "Im Editor steht die Schleife mit 50 Schritten, ohne Optimizer. Ergänzen Sie die beiden "
          "Schritte mit der Lernrate 0,5.",
  vorlage="w = torch.tensor(0.0, requires_grad=True)\n"
          "b = torch.tensor(0.0, requires_grad=True)\nfor schritt in range(50):\n"
          "    loss = ((w * x + b - y) ** 2).mean()\n    loss.backward()\n    with torch.no_grad():\n"
          "        # ein Schritt mit der Lernrate 0.5\n        w -= ...\n        b -= ...\n"
          "        w.grad.zero_()\n        b.grad.zero_()\nw, b = w.item(), b.item()\n"
          "print(w, b)",
  hinweise=["Ein Schritt ist Lernrate mal Gradient, also `0.5 * w.grad`.",
            "`w -= 0.5 * w.grad` und `b -= 0.5 * b.grad`."],
  aufloesung="Ja: Nach 50 Schritten steht w bei 2,000 und b bei 1,000. Diese Schleife ist das, was "
             "später jedes Training ist: Vorhersage, Loss, `backward()`, Schritt, Gradienten "
             "zurücksetzen.\n\n"
             "Die Falle steckt im Schritt. `w = w - 0.5 * w.grad` statt `w -= …` legt einen neuen Tensor "
             "an, der keinen Gradienten mehr bekommt. Im nächsten Durchgang bricht die Schleife dann mit "
             "einer Meldung ab, die nichts mit der Ursache zu tun hat.",
  ops=["backward", "detach", "mean"],
  signatur="x, y: (20,) mit y = 2x + 1 -> w ≈ 2, b ≈ 1",
  setup=lambda r: (lambda x: dict(x=x, y=2 * x + 1))(r.uniform(-1, 1, size=20)),
  rtol=1e-2,
  atol=1e-2,
  ref=lambda d: dict(w=2.0, b=1.0),
  torch="w = torch.tensor(0.0, requires_grad=True)\n"
        "b = torch.tensor(0.0, requires_grad=True)\nfor schritt in range(50):\n"
        "    loss = ((w * x + b - y) ** 2).mean()\n    loss.backward()\n    with torch.no_grad():\n"
        "        # ein Schritt mit der Lernrate 0.5\n        w -= 0.5 * w.grad\n"
        "        b -= 0.5 * b.grad\n        w.grad.zero_()\n        b.grad.zero_()\n"
        "w, b = w.item(), b.item()\n"
        "print(w, b)",
  hinweiskette=True)

T(id="6.3", welt=W, titel="Dieselbe Gerade mit einem Optimizer",
  quelle="assess (torch.optim.SGD); Kap. 8/26",
  lernziel="Die Reihenfolge ist `zero_grad()`, `backward()`, `step()`. Die Lernrate ist ein Hyperparameter.",
  skript="Kapitel 6 „Logistische Regression“",
  aufgabe="Dieselbe Gerade, jetzt mit einer Schicht `torch.nn.Linear(1, 1)` und dem Optimizer "
          "`torch.optim.SGD`. Die fünf Zeilen der Schleife kommen in jedem späteren Training wieder; "
          "im Skript heißen sie die Trainingsschleife von PyTorch. Welche zwei fehlen, und in welcher "
          "Reihenfolge? Den Schritt macht der Optimizer mit `opt.step()`.",
  vorlage="modell = torch.nn.Linear(1, 1)\n"
          "opt = torch.optim.SGD(modell.parameters(), lr=0.5)\nfor schritt in range(50):\n"
          "    opt.zero_grad()\n"
          "    loss = ((modell(x) - y) ** 2).mean()\n"
          "    # erst der Gradient, dann der Schritt\n    ...\n    ...\n"
          "w, b = modell.weight.item(), modell.bias.item()\n"
          "print(round(w, 3), round(b, 3))",
  hinweise=["Den Gradienten rechnet wie in 6.2 `backward()` aus, und erst danach kann der Optimizer "
            "einen Schritt machen.",
            "`loss.backward()` und danach `opt.step()`."],
  aufloesung="`loss.backward()` und `opt.step()`, und wieder kommen w = 2 und b = 1 heraus. `step()` "
             "ändert die Parameter an Ort und Stelle, ein `no_grad` braucht es nicht, und `zero_grad()` "
             "ersetzt die beiden `zero_()`-Zeilen aus 6.2.\n\n"
             "Die Lernrate ist ein Hyperparameter: Mit 0,01 statt 0,5 wären w und b nach 50 Schritten "
             "noch weit von 2 und 1 entfernt. Und fehlt `zero_grad()`, gibt es keinen Fehler; die "
             "Gradienten summieren sich, die Schritte werden größer, und das Training wird langsam "
             "seltsam statt laut kaputt.",
  ops=["nn.Linear", "optim.SGD", "zero_grad"],
  signatur="-> w ≈ 2, b ≈ 1",
  setup=lambda r: (lambda x: dict(x=x, y=2 * x + 1))(r.uniform(-1, 1, size=(20, 1))),
  rtol=1e-2,
  atol=1e-2,
  ref=lambda d: dict(w=2.0, b=1.0),
  torch="modell = torch.nn.Linear(1, 1)\n"
        "opt = torch.optim.SGD(modell.parameters(), lr=0.5)\nfor schritt in range(50):\n"
        "    opt.zero_grad()\n"
        "    loss = ((modell(x) - y) ** 2).mean()\n"
        "    # erst der Gradient, dann der Schritt\n    loss.backward()\n    opt.step()\n"
        "w, b = modell.weight.item(), modell.bias.item()\n"
        "print(round(w, 3), round(b, 3))",
  hinweiskette=True)

T(id="6.4", welt=W, titel="Wie weit trägt Momentum?",
  quelle="Skript Kap. 26 Übung 1–2",
  lernziel="Drei Schritte mit g = 1 ergeben ohne Momentum den Weg 0.3. Mit Momentum und β = 0.9 sind es 0.561.",
  skript="Kapitel 26 „Optimierer: Momentum, Adam, Muon“, Übung 1 bis 2",
  aufgabe="Ein Parameter bekommt dreimal hintereinander den Gradienten 1, mit der Lernrate 0,1. Ohne "
          "Momentum kommt er 0,3 weit. Wie weit kommt er mit Momentum β = 0,9?\n\n"
          "PyTorch rechnet dabei v ← β·v + g mit dem Start v = 0 und geht jedes Mal ρ·v weit. "
          "Ergänzen Sie die Rechnung von Hand; darunter macht der eingebaute Optimizer dasselbe.",
  vorlage="rho, beta = 0.1, 0.9\n"
          "weg_sgd = sum(rho * g for g in [1, 1, 1])\n\n# v merkt sich die alten Gradienten\n"
          "v, weg_momentum = 0.0, 0.0\nfor g in [1, 1, 1]:\n    v = ...\n    weg_momentum += rho * v\n\n"
          "# derselbe Weg mit dem Optimizer\nw = torch.zeros(1, requires_grad=True)\n"
          "opt = torch.optim.SGD([w], lr=rho, momentum=beta)\nfor _ in range(3):\n    opt.zero_grad()\n"
          "    w.sum().backward()\n    opt.step()\nweg_optim = -w.item()\n"
          "print(weg_sgd, weg_momentum, weg_optim)",
  hinweise=["Die Formel aus der Frage Zeichen für Zeichen, mit `beta` und dem aktuellen `g`.",
            "`v = beta * v + g`."],
  aufloesung="0,561, fast doppelt so weit, von Hand und mit dem Optimizer gleich: v wächst von 1 über "
             "1,9 auf 2,71. Das ist der ganze Trick im langen, flachen Tal.\n\n"
             "Im Skript steht die Formel mit einem Faktor mehr, v ← β·v + (1 − β)·g, der das Mittel "
             "normiert. Damit kämen 0,0561 heraus, ein Zehntel. Wer die Fassung aus dem Kapitel mit "
             "`torch.optim.SGD(momentum=0.9)` vergleicht, sucht den Fehler sonst bei sich.",
  ops=["Schleife", "optim.SGD(momentum)"],
  signatur="weg_sgd: (), weg_momentum: (), weg_optim: ()",
  ref=lambda d: dict(weg_sgd=0.3, weg_momentum=0.561, weg_optim=0.561),
  torch="rho, beta = 0.1, 0.9\n"
        "weg_sgd = sum(rho * g for g in [1, 1, 1])\n\n# v merkt sich die alten Gradienten\n"
        "v, weg_momentum = 0.0, 0.0\nfor g in [1, 1, 1]:\n    v = beta * v + g\n"
        "    weg_momentum += rho * v\n\n# derselbe Weg mit dem Optimizer\n"
        "w = torch.zeros(1, requires_grad=True)\n"
        "opt = torch.optim.SGD([w], lr=rho, momentum=beta)\nfor _ in range(3):\n    opt.zero_grad()\n"
        "    w.sum().backward()\n    opt.step()\nweg_optim = -w.item()\n"
        "print(weg_sgd, weg_momentum, weg_optim)",
  hinweiskette=True)

T(id="6.5", welt=W, titel="Wie weit geht ein Adam-Schritt?",
  quelle="Skript Kap. 26 (Adam)",
  lernziel="Adam führt m und v mit und korrigiert ihren Bias. Der erste Schritt ist etwa so lang wie die Lernrate, ganz "
                    "gleich wie groß der Gradient ist.",
  skript="Kapitel 26 „Optimierer: Momentum, Adam, Muon“, Abschnitt „Beides zusammen: Adam“",
  aufgabe="Die Gewichte `w` = (1, −2) bekommen den Gradienten `g` = (3, −0,01); in der zweiten "
          "Komponente ist er dreihundertmal kleiner. Bei SGD wäre auch der Schritt dort "
          "dreihundertmal kleiner. Wie weit bewegt ein einziger Schritt von `torch.optim.Adam` mit "
          "der Lernrate 0,1 die beiden Komponenten?\n\n"
          "Damit Adam genau `g` sieht, braucht es einen Loss mit diesem Gradienten. Ergänzen Sie "
          "ihn.",
  vorlage="w.requires_grad_(True)\nopt = torch.optim.Adam([w], lr=0.1)\n\n"
          "# ein Loss, dessen Gradient nach w genau g ist\nloss = ...\nloss.backward()\nopt.step()\n"
          "w_nach = w\n"
          "print(w_nach)",
  hinweise=["Leitet man w·g nach w ab, bleibt g übrig. Aus dem Vektor macht `.sum()` eine Zahl.",
            "`loss = (w * g).sum()`."],
  aufloesung="Beide um 0,1: `w_nach` = (0,9, −1,9). Im ersten Schritt ist nach der Bias-Korrektur m̂ = g "
             "und v̂ = g², der Schritt also ρ·g/(|g| + ε), fast genau ρ mit dem Vorzeichen von g. SGD "
             "mit derselben Lernrate ginge 0,3 und 0,001 weit.\n\n"
             "Darum bedeutet die Lernrate bei Adam etwas anderes als bei SGD: Jeder Parameter macht "
             "Schritte der Größenordnung ρ, ganz gleich, wie groß sein Gradient ist.",
  ops=["optim.Adam"],
  signatur="w_nach: (2,)",
  setup=lambda r: dict(w=np.array([1., -2]), g=np.array([3., -0.01])),
  rtol=1e-4,
  atol=1e-5,
  ref=lambda d: dict(w_nach=np.array([1.0 - 0.1, -2.0 + 0.1])),
  torch="w.requires_grad_(True)\nopt = torch.optim.Adam([w], lr=0.1)\n\n"
        "# ein Loss, dessen Gradient nach w genau g ist\nloss = (w * g).sum()\nloss.backward()\n"
        "opt.step()\nw_nach = w\n"
        "print(w_nach)",
  hinweiskette=True)


def _check_acc(schwelle):
    def check(ns, d):
        # Der Grader schickt X selbst durch `modell` und rechnet die Genauigkeit nach. Vorher bestand
        # `acc = 1.0` ohne jedes Netz (Grader-Durchgang 001).
        modell = aufrufbar(ns, "modell", "ruft das Modell selbst mit X auf")
        gefordert(ns, "acc")
        y = np.asarray(d["y"], dtype=np.float64)
        aus = to_np(modell(tensor_wie(ns, d["X"]))).astype(np.float64).reshape(-1)
        if aus.shape != y.shape:
            raise AssertionError(f"`modell(X)` gibt {aus.shape}, erwartet {y.shape} – eine Zahl je Punkt")
        # Zwei Konventionen sind erlaubt: Wahrscheinlichkeiten mit Schwelle 0.5, Logits mit Schwelle 0.
        werte = {g: float(((aus > g).astype(np.float64) == y).mean()) for g in (0.0, 0.5)}
        gemeldet = float(to_np(ns["acc"]))
        # 1e-6, nicht 0: der Studierendencode rechnet den Mittelwert in float32, der Grader in float64.
        passend = [v for v in werte.values() if abs(v - gemeldet) < 1e-6]
        if not passend:
            # So genau, dass die gezeigte Zahl besteht (Regel 1): `:.3f` bei 10⁻⁶ ging bei Vierteln
            # und Fuenfzigsteln gut und haette bei drei Punkten (0,333…) gelogen.
            def genau(x):
                return next((f"{x:.{k}g}" for k in range(3, 17) if abs(float(f"{x:.{k}g}") - x) < 5e-7), repr(x))
            raise AssertionError(
                f"`acc` ist {genau(gemeldet)}. Ruft man das Modell selbst auf, kommt "
                f"{genau(werte[0.5])} mit der Schwelle 0.5 heraus oder {genau(werte[0.0])} mit der Schwelle 0. "
                f"Die Zahl muss zu dem passen, was das Modell tut.")
        acc = max(passend)
        if acc < schwelle - 1e-6:
            raise AssertionError(
                f"Das Modell trifft {round(acc * len(y))} von {len(y)} Punkten (Genauigkeit {acc:.2f}); verlangt "
                f"ist {schwelle:.2f}. Trainieren Sie länger, mit anderer Lernrate oder einem anderen Startwert.")
    return check


T(id="6.6", welt=W, titel="Ein Netz lernt XOR",
  quelle="Kap. 12/13; assess (nn.Sequential, nn.ReLU, nn.Sigmoid, BCELoss)",
  lernziel="Zwei Schichten und eine Nichtlinearität lösen XOR.",
  skript="Kapitel 12 „Netze von Hand bauen“, Abschnitt „Weiter so? XOR“",
  aufgabe="In 5.3 haben Sie die Gewichte für XOR von Hand gewählt. Findet das Training sie auch "
          "selbst? In `X` stehen die vier Punkte, in `y` ihre Labels.\n\n"
          "Das Netz im Editor hat zwei lineare Schichten; ergänzen Sie die Nichtlinearität "
          "dazwischen. Danach wird `modell` an den vier Punkten aufgerufen, und alle vier müssen "
          "stimmen.",
  vorlage="torch.manual_seed(1)\nmodell = torch.nn.Sequential(\n    torch.nn.Linear(2, 8),\n"
          "    # die Nichtlinearität dazwischen\n    ...,\n    torch.nn.Linear(8, 1),\n"
          "    torch.nn.Sigmoid(),\n    torch.nn.Flatten(0))\n"
          "opt = torch.optim.Adam(modell.parameters(), lr=0.2)\nfor epoch in range(50):\n"
          "    opt.zero_grad()\n"
          "    loss = torch.nn.BCELoss()(modell(X), y)\n    loss.backward()\n    opt.step()\n"
          "vorhersage = (modell(X) > 0.5).float()\nacc = (vorhersage == y).float().mean()\n"
          "print(acc)",
  hinweise=["Die ReLU als Schicht heißt `torch.nn.ReLU()`.",
            "`torch.nn.ReLU(),` an der Stelle von `...`."],
  aufloesung="Alle vier stimmen, `acc` ist 1. Mit zwei Schichten und einer ReLU dazwischen findet Adam "
             "passende Gewichte.\n\n"
             "Ohne die ReLU wären die beiden linearen Schichten zusammen eine einzige, und die trifft "
             "höchstens drei der vier Punkte; mit demselben Startwert kommt hier sogar nur einer heraus. "
             "Tiefe allein macht ein Netz nicht mächtiger. Und dass es passende Gewichte gibt, heißt "
             "nicht, dass das Training sie findet; das Skript nennt das die zweite Frage.",
  ops=["nn.Linear", "relu", "sigmoid", "nn.BCELoss", "Adam"],
  signatur="X: (4, 2) -> modell, acc = 1.0 (der Grader ruft modell selbst auf)",
  setup=lambda r: dict(zip(("X", "y"), xor())),
  check=_check_acc(1.0),
  torch="torch.manual_seed(1)\nmodell = torch.nn.Sequential(\n    torch.nn.Linear(2, 8),\n"
        "    # die Nichtlinearität dazwischen\n    torch.nn.ReLU(),\n    torch.nn.Linear(8, 1),\n"
        "    torch.nn.Sigmoid(),\n    torch.nn.Flatten(0))\n"
        "opt = torch.optim.Adam(modell.parameters(), lr=0.2)\nfor epoch in range(50):\n"
        "    opt.zero_grad()\n"
        "    loss = torch.nn.BCELoss()(modell(X), y)\n    loss.backward()\n    opt.step()\n"
        "vorhersage = (modell(X) > 0.5).float()\nacc = (vorhersage == y).float().mean()\n"
        "print(acc)",
  hinweiskette=True)

T(id="6.7", welt=W, titel="Training in Batches",
  quelle="Blatt 4 Aufgabe 2 (Fortsetzung); assess batch-achse (DataLoader)",
  lernziel="Du mischst die Daten, bildest Batches der Größe 50 und läufst über Epochen. Am Ende steht eine nichtlineare "
                    "Grenze.",
  skript="Kapitel 8 „Gradientenabstieg“, Abschnitt „Nicht-stochastischer Gradientenabstieg??“",
  aufgabe="Die 100 Punkte in `X` liegen in zwei ineinandergreifenden Halbmonden, mit den Labels 0 und "
          "1 in `y`. Ein kleines Netz soll mindestens 95 von ihnen richtig einordnen, trainiert in "
          "Batches von 50 Punkten über 20 Epochen. Wie viele Schritte macht der Optimizer dabei?\n\n"
          "Ergänzen Sie, worüber die innere Schleife läuft. Geprüft wird `modell` an allen 100 "
          "Punkten.",
  vorlage="torch.manual_seed(0)\nmodell = torch.nn.Sequential(\n"
          "    torch.nn.Linear(2, 16), torch.nn.ReLU(),\n"
          "    torch.nn.Linear(16, 1), torch.nn.Flatten(0))\n"
          "opt = torch.optim.Adam(modell.parameters(), lr=0.1)\n"
          "daten = torch.utils.data.TensorDataset(X, y)\nloader = torch.utils.data.DataLoader(\n"
          "    daten, batch_size=50, shuffle=True)\nverlust = torch.nn.BCEWithLogitsLoss()\n\n"
          "schritte = 0\nfor epoch in range(20):\n    # über die Batches\n    for xb, yb in ...:\n"
          "        opt.zero_grad()\n        loss = verlust(modell(xb), yb)\n        loss.backward()\n"
          "        opt.step()\n        schritte += 1\n"
          "acc = ((modell(X) > 0).float() == y).float().mean()\n"
          "print(schritte, acc)",
  hinweise=["Die Batches liefert der DataLoader `loader`; er mischt in jeder Epoche neu.",
            "`for xb, yb in loader:`."],
  aufloesung="40 Schritte: zwei Batches je Epoche, 20 Epochen. Am Ende trifft das Netz 95 der 100 "
             "Punkte. Epoche, Batch und Mischen sind die drei Wörter, die in jedem Trainingsskript "
             "stehen.\n\n"
             "Das Netz endet ohne Sigmoidfunktion; seine Ausgaben sind Logits, darum `BCEWithLogitsLoss` "
             "und die Schwelle 0. Gemischt wird, damit nicht jeder Batch nur eine Klasse sieht: Lägen "
             "die Daten nach Klasse sortiert, lernte das Netz abwechselnd zwei Dinge und vergäße sie "
             "gleich wieder.",
  ops=["permutation", "Slicing", "Adam", "nn.BCEWithLogitsLoss"],
  signatur="X: (100, 2), Batches à 50 -> modell, acc ≥ 0.95 (der Grader ruft modell selbst auf)",
  setup=lambda r: dict(zip(("X", "y"), make_moons(r, n=100, noise=0.1))),
  check=_check_acc(0.95),
  torch="torch.manual_seed(0)\nmodell = torch.nn.Sequential(\n"
        "    torch.nn.Linear(2, 16), torch.nn.ReLU(),\n"
        "    torch.nn.Linear(16, 1), torch.nn.Flatten(0))\n"
        "opt = torch.optim.Adam(modell.parameters(), lr=0.1)\n"
        "daten = torch.utils.data.TensorDataset(X, y)\nloader = torch.utils.data.DataLoader(\n"
        "    daten, batch_size=50, shuffle=True)\nverlust = torch.nn.BCEWithLogitsLoss()\n\n"
        "schritte = 0\nfor epoch in range(20):\n    # über die Batches\n    for xb, yb in loader:\n"
        "        opt.zero_grad()\n        loss = verlust(modell(xb), yb)\n        loss.backward()\n"
        "        opt.step()\n        schritte += 1\n"
        "acc = ((modell(X) > 0).float() == y).float().mean()\n"
        "print(schritte, acc)",
  hinweiskette=True)

T(id="6.8", welt=W, titel="Wie groß ist der letzte Batch?",
  quelle="assess tensoren/batch-achse-konvention (DataLoader, batch_size)",
  lernziel="Es gibt ⌈N/B⌉ Batches. Der letzte hat N mod B Einträge.",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Die Batch-Achse“",
  aufgabe="50 Datenpunkte, Batchgröße 16: Wie viele Batches liefert der DataLoader, und wie groß ist "
          "der letzte? Sagen Sie es vorher, dann ergänzen Sie die Liste und führen den Code aus.",
  vorlage="X = torch.zeros(50, 3)\nloader = torch.utils.data.DataLoader(\n    X, batch_size=16)\n\n"
          "# wie viele Datenpunkte jeder Batch hat\ngroessen = [... for b in loader]\n"
          "print(groessen)",
  hinweise=["Die Zahl der Punkte in einem Batch ist die Länge seiner ersten Achse.",
            "`b.shape[0]`."],
  aufloesung="[16, 16, 16, 2]: drei volle Batches und ein Rest von 50 − 48 = 2. Der DataLoader wirft den "
             "Rest nicht weg, er kommt als letzter, kleinerer Batch; nur mit `drop_last=True` fällt er "
             "weg.\n\n"
             "Wer fest mit 16 rechnet, etwa beim Mitteln eines Loss über die Batches, bekommt keinen "
             "Fehler, sondern ein leicht falsches Ergebnis, das niemandem auffällt.",
  ops=["Slicing", "shape"],
  signatur="groessen: Liste mit einer Zahl je Batch",
  ref=lambda d: dict(groessen=[16, 16, 16, 2]),
  torch="X = torch.zeros(50, 3)\nloader = torch.utils.data.DataLoader(\n    X, batch_size=16)\n\n"
        "# wie viele Datenpunkte jeder Batch hat\n"
        "groessen = [b.shape[0] for b in loader]\n"
        "print(groessen)",
  hinweiskette=True)

T(id="6.9", welt=W, titel="Wo stecken die Parameter eines Autoencoders?",
  quelle="Skript Kap. 14 Übung 1",
  lernziel="Zähle für 784 → 128 → 32 → 128 → 784 die Summe aus n·m + m. Der Encoder ist der erste Teil davon.",
  skript="Kapitel 14 „Autoencoder“, Übung 1",
  aufgabe="Ein Autoencoder 784 → 128 → 32 → 128 → 784 dampft ein Bild mit 784 Pixeln auf 32 Zahlen "
          "ein und baut es wieder auf. Wie viele Parameter hat er, und wie viele davon stecken im "
          "Encoder? Das Skript nennt zur Kontrolle: zwischen 200 000 und 250 000.\n\n"
          "Ergänzen Sie die letzte Schicht des Decoders.",
  vorlage="enc = torch.nn.Sequential(\n"
          "    torch.nn.Linear(784, 128), torch.nn.ReLU(),\n    torch.nn.Linear(128, 32))\n"
          "dec = torch.nn.Sequential(\n"
          "    torch.nn.Linear(32, 128), torch.nn.ReLU(),\n    ...)\n\ndef zaehle(m):\n"
          "    return sum(p.numel() for p in m.parameters())\n\nencoder = zaehle(enc)\n"
          "gesamt = encoder + zaehle(dec)\n"
          "print(encoder, gesamt)",
  hinweise=["Der Decoder spiegelt den Encoder: von 128 zurück auf 784.",
            "`torch.nn.Linear(128, 784)`."],
  aufloesung="209 968 Parameter, davon 104 608 im Encoder. Fast alles steckt in der ersten und der "
             "letzten Schicht, je gut 100 000; die beiden Schichten am Flaschenhals kosten zusammen nur "
             "8 352.\n\n"
             "Von Hand geht es mit n·m + m je Schicht, die erste etwa hat 784·128 + 128 = 100 480. Wer "
             "das einmal ausgerechnet hat, sieht einem Layout an, welche Änderung Speicher kostet und "
             "welche nur anders aussieht.",
  ops=["nn.Linear", "parameters", "numel"],
  signatur="gesamt: int, encoder: int",
  ref=lambda d: dict(gesamt=2 * (784 * 128 + 128 * 32) + 128 + 32 + 128 + 784, encoder=784 * 128 + 128 + 128 * 32 + 32),
  torch="enc = torch.nn.Sequential(\n"
        "    torch.nn.Linear(784, 128), torch.nn.ReLU(),\n    torch.nn.Linear(128, 32))\n"
        "dec = torch.nn.Sequential(\n"
        "    torch.nn.Linear(32, 128), torch.nn.ReLU(),\n    torch.nn.Linear(128, 784))\n\n"
        "def zaehle(m):\n"
        "    return sum(p.numel() for p in m.parameters())\n\nencoder = zaehle(enc)\n"
        "gesamt = encoder + zaehle(dec)\n"
        "print(encoder, gesamt)",
  hinweiskette=True)


def _check_dropout(ns, d):
    ev, tr = to_np(ns["eval_out"]), to_np(ns["train_out"])
    assert np.allclose(ev, 1.0), ("`eval_out` soll aus lauter Einsen bestehen: Im Auswertungsmodus ist "
                                  "Dropout die Identität.")
    anteil = (tr == 0).mean()
    assert 0.4 < anteil < 0.6 and np.allclose(tr[tr != 0], 2.0), (
        f"In `train_out` sind {anteil * 100:.0f} % der Einträge 0. Im Trainingsmodus ist es etwa die Hälfte, und "
        f"die übrigen sind mit 1/(1 − p) = 2 multipliziert.")


T(id="6.10", welt=W, titel="Dropout im Training und bei der Auswertung",
  quelle="assess (train/eval); Kap. 26",
  lernziel="Im Training setzt Dropout Einträge auf 0 und skaliert den Rest mit 1/(1−p). Bei der Auswertung ist Dropout "
                    "die Identität.",
  skript="Kapitel 14 „Autoencoder“, Abschnitt „Tricks bei der Modellarchitektur“",
  aufgabe="Eine Dropout-Schicht mit p = 0,5 bekommt 1000 Einsen. Was kommt heraus, einmal im "
          "Auswertungsmodus und einmal im Training?\n\n"
          "`drop.eval()` schaltet in den Auswertungsmodus, `drop.train()` zurück ins Training. "
          "Ergänzen Sie den Schalter.",
  vorlage="x = torch.ones(1000)\ndrop = torch.nn.Dropout(0.5)\n\ndrop.eval()\neval_out = drop(x)\n\n"
          "# zurück in den Trainingsmodus\n...\ntrain_out = drop(x)\nprint(eval_out.unique())\n"
          "print(train_out.unique())",
  hinweise=["Nach `drop.eval()` bleibt die Schicht im Auswertungsmodus, bis man sie zurückschaltet.",
            "`drop.train()`."],
  aufloesung="Bei der Auswertung kommen die Einsen unverändert heraus: Dort ist Dropout die Identität. "
             "Im Training ist etwa die Hälfte 0, und die übrigen sind 2. Die überlebenden Einträge "
             "werden mit 1/(1 − p) multipliziert, damit die Summe im Mittel gleich bleibt.\n\n"
             "Wer den Schalter vergisst, misst eine Genauigkeit, die bei jedem Aufruf anders ausfällt, "
             "und kaputt ist dabei nichts.",
  ops=["dropout", "train/eval"],
  signatur="eval_out: (1000,), train_out: (1000,)",
  check=_check_dropout,
  torch="x = torch.ones(1000)\ndrop = torch.nn.Dropout(0.5)\n\ndrop.eval()\neval_out = drop(x)\n\n"
        "# zurück in den Trainingsmodus\ndrop.train()\ntrain_out = drop(x)\nprint(eval_out.unique())\n"
        "print(train_out.unique())",
  hinweiskette=True)

T(id="6.11", welt=W, titel="Wann wird die Lernrate zu groß?",
  quelle="Kap. 8 (Schlucht, Lernrate); Widget Gradientenabstieg",
  lernziel="Für f(w) = w² konvergiert ρ = 0.1. Bei ρ = 1.1 explodiert die Folge.",
  skript="Kapitel 8 „Gradientenabstieg“, Abschnitt „Der Algorithmus“",
  aufgabe="Für f(w) = w² mit dem Start w = 1: Was steht nach 20 Gradientenschritten in w, einmal mit "
          "der Lernrate 0,1 und einmal mit 1,1? Rechnen Sie zuerst aus, womit ein einzelner Schritt w "
          "multipliziert.\n\n"
          "Ergänzen Sie den Schritt in der Funktion `gd`.",
  vorlage="def gd(rho, schritte=20):\n"
          "    w = torch.tensor(1.0, requires_grad=True)\n    for _ in range(schritte):\n"
          "        (w * w).backward()\n        with torch.no_grad():\n            w -= ...\n"
          "            w.grad.zero_()\n    return w.item()\n\nw_klein, w_gross = gd(0.1), gd(1.1)\n"
          "print(w_klein, w_gross)",
  hinweise=["Ein Schritt ist w ← w − ρ·f′(w); den Gradienten hat `backward()` nach `w.grad` "
            "geschrieben.",
            "`w -= rho * w.grad`."],
  aufloesung="Mit 0,1 bleibt 0,0115 übrig, mit 1,1 sind es 38,3. Ein Schritt macht aus w den Wert (1 − "
             "2ρ)·w: bei ρ = 0,1 den Faktor 0,8, bei ρ = 1,1 den Faktor −1,2. Das Vorzeichen wechselt "
             "dann in jedem Schritt, und der Betrag wächst, 1,2²⁰ ≈ 38.\n\n"
             "Das ist das Springen über das Tal aus dem Skript, als Zahl statt als Bild. Es erklärt "
             "auch, warum ein divergierendes Training oft hin und her springt, bevor es `nan` wird.",
  ops=["backward", "detach", "Schleife"],
  signatur="w_klein: (), w_gross: () – jeweils w nach 20 Schritten",
  rtol=1e-3,
  ref=lambda d: dict(w_klein=0.8 ** 20, w_gross=(-1.2) ** 20),
  torch="def gd(rho, schritte=20):\n"
        "    w = torch.tensor(1.0, requires_grad=True)\n    for _ in range(schritte):\n"
        "        (w * w).backward()\n        with torch.no_grad():\n            w -= rho * w.grad\n"
        "            w.grad.zero_()\n    return w.item()\n\nw_klein, w_gross = gd(0.1), gd(1.1)\n"
        "print(w_klein, w_gross)",
  hinweiskette=True)


def _check_approx(ns, d):
    # Der Grader legt sein eigenes Gitter an und misst den Fehler deines Netzes darauf.
    netz = aufrufbar(ns, "netz", "schickt ein eigenes Gitter durch das Netz")
    gefordert(ns, "mse")
    x = np.linspace(-np.pi, np.pi, 16, dtype=np.float32).reshape(16, 1)
    aus = to_np(netz(tensor_wie(ns, x))).astype(np.float64).reshape(-1)
    if aus.shape != (16,):
        raise AssertionError(f"`netz(x)` gibt {aus.shape} für eine Eingabe (16, 1), erwartet (16, 1) oder (16,)")
    mse = float(((aus - np.sin(x.astype(np.float64)).reshape(-1)) ** 2).mean())
    nachgerechnet(ns["mse"], mse, "mse", rtol=0.25, atol=1e-4)
    assert mse < 0.02, (f"Der mittlere quadratische Fehler von `netz` ist {mse:.4f}, verlangt ist weniger "
                        f"als 0.02. Trainieren Sie länger oder mit einem anderen Startwert.")


T(id="6.12", welt=W, titel="Reichen acht ReLUs für den Sinus?",
  quelle="Kap. 13 (universelle Approximation)",
  lernziel="Ein 1–8–1-Netz mit ReLU nähert sin auf [−π, π] an.",
  skript="Kapitel 13 „Universelle Approximation“, Abschnitt „Wer wählt die Lösung? Der "
         "Gradientenabstieg“",
  aufgabe="Ein Netz mit einer versteckten Schicht aus acht ReLU-Neuronen soll sin(x) auf [−π, π] "
          "annähern, an 16 Stellen. Acht ReLUs sind acht Knicke. Reicht das für einen mittleren "
          "quadratischen Fehler unter 0,02?\n\n"
          "Ergänzen Sie den Fehler nach dem Training. Geprüft wird `netz` an denselben 16 Stellen, "
          "und `mse` muss dazu passen.",
  vorlage="torch.manual_seed(0)\nnetz = torch.nn.Sequential(\n"
          "    torch.nn.Linear(1, 8), torch.nn.ReLU(),\n    torch.nn.Linear(8, 1))\n"
          "x = torch.linspace(-np.pi, np.pi, 16).reshape(16, 1)\nziel = torch.sin(x)\n"
          "opt = torch.optim.Adam(netz.parameters(), lr=0.15)\nfor epoch in range(50):\n"
          "    opt.zero_grad()\n"
          "    mse = torch.nn.MSELoss()(netz(x), ziel)\n    mse.backward()\n    opt.step()\n\n"
          "# der Fehler nach dem letzten Schritt\nmse = ...\n"
          "print(mse)",
  hinweise=["Das `mse` aus der Schleife stammt von vor dem letzten Schritt. Rechnen Sie es nach der "
            "Schleife noch einmal aus, genauso wie in der Schleife.",
            "`mse = torch.nn.MSELoss()(netz(x), ziel)`."],
  aufloesung="Ja, knapp: Der Fehler ist 0,019. Ohne die ReLU bliebe eine Gerade übrig, mit einem Fehler "
             "von 0,24.\n\n"
             "Der Satz über universelle Approximation sagt, dass es ein Netz gibt, das sin beliebig gut "
             "trifft. Er sagt nicht, dass der Gradientenabstieg es findet; hier findet er eins, mit "
             "diesem Startwert. Bleibt der Fehler über 0,02, sind Startwert, Lernrate und Epochenzahl "
             "die Stellschrauben, nicht die Netzgröße.",
  ops=["nn.Linear", "relu", "Adam", "mean"],
  signatur="netz, mse: () – der Grader schickt sein eigenes Gitter durch netz, der Fehler muss unter 0.02 liegen",
  check=_check_approx,
  torch="torch.manual_seed(0)\nnetz = torch.nn.Sequential(\n"
        "    torch.nn.Linear(1, 8), torch.nn.ReLU(),\n    torch.nn.Linear(8, 1))\n"
        "x = torch.linspace(-np.pi, np.pi, 16).reshape(16, 1)\nziel = torch.sin(x)\n"
        "opt = torch.optim.Adam(netz.parameters(), lr=0.15)\nfor epoch in range(50):\n"
        "    opt.zero_grad()\n"
        "    mse = torch.nn.MSELoss()(netz(x), ziel)\n    mse.backward()\n    opt.step()\n\n"
        "# der Fehler nach dem letzten Schritt\n"
        "mse = torch.nn.MSELoss()(netz(x), ziel)\n"
        "print(mse)",
  hinweiskette=True)
