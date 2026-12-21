"""Welt 4 – Gradienten und Autograd (Kap. 8–11, Hintergrundwissen Analysis, Blatt 3/5).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel, Daten und
Prüfung sind aus der früheren Fassung übernommen; die steht in der Git-Geschichte.
"""
import numpy as np

from . import T

W = "4 Gradienten & Autograd"

T(id="4.1", welt=W, titel="Stimmt der Gradient aus dem Skript?",
  quelle="Blatt 3, Aufgabe 2b; Skript Kap. 8 Übung 1",
  lernziel="Die Kettenregel ergibt ∇L = −2·(1 − w·x)·x. Autograd bestätigt die Handrechnung.",
  skript="Kapitel 8 „Gradientenabstieg“, Übung 1",
  aufgabe="Für L(w) = (1 − w·x)² mit x = (2, −1) und w = (1, 0) leitet das Skript den Gradienten von "
          "Hand her: ∇L = −2·(1 − w·x)·x. Stimmt das? PyTorch rechnet den Gradienten mit "
          "`L.backward()` aus; ergänzen Sie daneben die Formel und vergleichen Sie.",
  vorlage="w.requires_grad_(True)\nL = (1 - torch.dot(w, x)) ** 2\nL.backward()\ngrad = w.grad\n\n"
          "# die Formel aus dem Skript\nformel = ...\n\nprint(grad)\n"
          "print(formel)",
  hinweise=["Die Formel Zeichen für Zeichen; w·x ist `torch.dot(w, x)`.",
            "`formel = -2 * (1 - torch.dot(w, x)) * x`."],
  aufloesung="Beide ergeben (4, −2). Wer den Faktor 2 aus der Kettenregel vergisst, bekommt (2, −1), und "
             "das meldet sich nie als Fehler.\n\n"
             "Eine Ableitung, die nur um einen festen Faktor danebenliegt, sieht beim Training aus wie "
             "eine falsch gewählte Lernrate. Laut Skript ist das an dieser Stelle der häufigste Fehler.",
  ops=["dot", "**", "backward", "grad"],
  signatur="grad: (2,), formel: (2,)",
  setup=lambda r: dict(x=np.array([2., -1]), w=np.array([1., 0])),
  ref=lambda d: dict(grad=np.array([4., -2.]), formel=np.array([4., -2.])),
  torch="w.requires_grad_(True)\nL = (1 - torch.dot(w, x)) ** 2\nL.backward()\ngrad = w.grad\n\n"
        "# die Formel aus dem Skript\n"
        "formel = -2 * (1 - torch.dot(w, x)) * x\n\nprint(grad)\n"
        "print(formel)",
  hinweiskette=True)

T(id="4.2", welt=W, titel="Ein Gradient ohne Ableiten",
  quelle="Blatt 3, Aufgabe 2b (numerische Probe)",
  lernziel="Der Differenzenquotient (L(w + h·e_j) − L(w))/h nähert ∂L/∂w_j. Sein Fehler ist proportional zu h.",
  skript="Kapitel „Hintergrundwissen Analysis“, Abschnitt „Die Ableitung als beste lineare Näherung“",
  aufgabe="Ein Gradient lässt sich auch ohne Ableiten nähern: Man verschiebt eine Komponente von w um "
          "h = 0,01 (in `h`) und schaut, wie sich L ändert, (L(w + h·e_j) − L(w))/h. Wie nah kommt "
          "diese Näherung an den exakten Gradienten (4, −2) aus 4.1, der in `exakt` steht?",
  vorlage="def L(w):\n"
          "    return ((1 - torch.dot(w, x)) ** 2).item()\n\n# die Einheitsvektoren als Zeilen\n"
          "E = torch.eye(2)\n\n"
          "# der Differenzenquotient für j = 0 und j = 1\n"
          "fd = torch.tensor([... for j in range(2)])\n\nabweichung = (fd - exakt).abs()\nprint(fd)\n"
          "print(abweichung)",
  hinweise=["Für die Komponente j ist das `(L(w + h * E[j]) - L(w)) / h`.",
            "`fd = torch.tensor([(L(w + h * E[j]) - L(w)) / h for j in range(2)])`."],
  aufloesung="Rund (4,04, −1,99): Die Abweichung ist 0,04 und 0,01, etwa so groß wie h selbst. Das ist "
             "kein Zufall, der Fehler des Differenzenquotienten wächst mit h.\n\n"
             "Wer h deshalb winzig wählt, verliert Stellen beim Abziehen zweier fast gleicher Zahlen, "
             "und der Fehler wächst wieder. Als Probe für einen selbst geschriebenen Gradienten taugt "
             "die Näherung trotzdem: Stimmen beide auf zwei, drei Stellen überein, ist wohl keiner "
             "falsch.",
  ops=["eye", "Schleife", "item"],
  signatur="fd: (2,), abweichung: (2,)",
  setup=lambda r: dict(x=np.array([2., -1]), w=np.array([1., 0]), exakt=np.array([4., -2]), h=0.01),
  rtol=1e-2,
  atol=1e-3,
  ref=lambda d: dict(fd=np.array([4.04, -1.99]), abweichung=np.array([0.04, 0.01])),
  torch="def L(w):\n"
        "    return ((1 - torch.dot(w, x)) ** 2).item()\n\n# die Einheitsvektoren als Zeilen\n"
        "E = torch.eye(2)\n\n"
        "# der Differenzenquotient für j = 0 und j = 1\n"
        "fd = torch.tensor([(L(w + h * E[j]) - L(w)) / h for j in range(2)])\n\n"
        "abweichung = (fd - exakt).abs()\nprint(fd)\n"
        "print(abweichung)",
  hinweiskette=True)

T(id="4.3", welt=W, titel="Wie weit kommt ein Gradientenschritt?",
  quelle="Skript Kap. 8 Übung 2–3",
  lernziel="Die Regel ist w ← w − ρ·∇L. Bei w = 0 und ρ = 0.1 fällt L von 1 auf exakt 0.",
  skript="Kapitel 8 „Gradientenabstieg“, Übung 2 bis 3",
  aufgabe="Der Loss ist L(w) = (1 − w·x)² mit x = (2, −1). Wir starten bei w = (0, 0), dort ist L "
          "= 1, und gehen einen einzigen Gradientenschritt mit der Lernrate 0,1, die in `rho` steht.\n"
          "\n"
          "Wie groß ist der Loss danach? Rechnen Sie es auf Papier, wenn Sie mögen, und dann mit "
          "PyTorch.",
  vorlage="w.requires_grad_(True)\nL = (1 - torch.dot(w, x)) ** 2\nL.backward()\nL_vorher = L.item()\n\n"
          "with torch.no_grad():\n"
          "    # ein Schritt: w minus Lernrate mal Gradient\n    w_neu = ...\n\n"
          "# der Loss an der Stelle w_neu\nL_nachher = ...\n"
          "print(L_vorher, L_nachher)",
  hinweise=["Den Gradienten hat `L.backward()` schon nach `w.grad` geschrieben.",
            "`w_neu = w - rho * w.grad`, danach `L_nachher = ((1 - torch.dot(w_neu, x)) ** 2).item()`."],
  aufloesung="Genau 0: Ein einziger Schritt landet im Minimum. Das ist kein Zufall. Der Gradient ist ∇L "
             "= −2·(1 − w·x)·x, also ändert ein Schritt w·x um 2ρ‖x‖²·(1 − w·x). Mit ρ = 0,1 und ‖x‖² = "
             "5 ist 2ρ‖x‖² gerade 1.\n\n"
             "Mit ρ = 0,05 kämen Sie auf halbem Weg an, und L wäre 0,25. Mit ρ = 0,2 springen Sie genau "
             "über das Minimum hinweg, und L ist wieder 1.",
  ops=["backward", "detach", "-"],
  signatur="L_vorher: (), L_nachher: (), w_neu: (2,)",
  setup=lambda r: dict(x=np.array([2., -1]), w=np.array([0., 0]), rho=0.1),
  ref=lambda d: dict(L_vorher=1.0, L_nachher=0.0, w_neu=np.array([0.4, -0.2])),
  torch="w.requires_grad_(True)\nL = (1 - torch.dot(w, x)) ** 2\nL.backward()\nL_vorher = L.item()\n\n"
        "with torch.no_grad():\n"
        "    # ein Schritt: w minus Lernrate mal Gradient\n    w_neu = w - rho * w.grad\n\n"
        "# der Loss an der Stelle w_neu\n"
        "L_nachher = ((1 - torch.dot(w_neu, x)) ** 2).item()\n"
        "print(L_vorher, L_nachher)",
  hinweiskette=True)

T(id="4.4", welt=W, titel="Ableiten an einem Knick",
  quelle="Blatt 3 Aufgabe 1 und Bemerkung; Hintergrund Analysis",
  lernziel="An der Knickstelle wählt Autograd den Wert 0.",
  skript="Kapitel „Hintergrundwissen Analysis“, Abschnitt „Schwache Ableitung“",
  aufgabe="ReLU und Betrag haben bei 0 einen Knick, dort gibt es keine Ableitung. Was liefert PyTorch "
          "trotzdem? In `x` stehen −1, 0 und 1. Der Code leitet erst ReLU ab, dann den Betrag "
          "`x.abs()`. Sagen Sie voraus, was an der Stelle 0 herauskommt, und ergänzen Sie dann die "
          "letzte Zeile.",
  vorlage="x.requires_grad_(True)\ntorch.relu(x).sum().backward()\nrelu_grad = x.grad\nprint(relu_grad)\n"
          "\n"
          "# den alten Gradienten löschen, dann den Betrag\nx.grad = None\nx.abs().sum().backward()\n\n"
          "# die Ableitung des Betrags an den drei Stellen\nabs_grad = ...\n"
          "print(abs_grad)",
  hinweise=["Wie oben bei ReLU steht die Ableitung nach `backward()` in `x.grad`.",
            "`abs_grad = x.grad`."],
  aufloesung="Bei 0 liefert PyTorch für beide die 0. Links und rechts davon hat ReLU die Steigungen 0 "
             "und 1, der Betrag −1 und 1; welche Zahl genau am Knick steht, ist eine Festlegung der "
             "Bibliothek, keine Eigenschaft der Funktion.\n\n"
             "Das Skript erklärt, warum das erlaubt ist: Eine schwache Ableitung ist an einzelnen "
             "Stellen nicht eindeutig, und beim Training trifft man genau 0 praktisch nie. Ohne `x.grad "
             "= None` hätten sich die beiden Gradienten übrigens addiert.",
  ops=["relu", "abs", "backward"],
  signatur="relu_grad: (3,), abs_grad: (3,)",
  setup=lambda r: dict(x=np.array([-1., 0, 1])),
  ref=lambda d: dict(relu_grad=np.array([0., 0, 1]), abs_grad=np.array([-1., 0, 1])),
  torch="x.requires_grad_(True)\ntorch.relu(x).sum().backward()\nrelu_grad = x.grad\nprint(relu_grad)\n"
        "\n"
        "# den alten Gradienten löschen, dann den Betrag\nx.grad = None\nx.abs().sum().backward()\n\n"
        "# die Ableitung des Betrags an den drei Stellen\nabs_grad = x.grad\n"
        "print(abs_grad)",
  hinweiskette=True)

T(id="4.5", welt=W, titel="Der Gradient des Perzeptron-Loss",
  quelle="Blatt 3, Aufgabe 3",
  lernziel="Du leitest L(w) = max(0, (1−2y)·w·x) ab. Der Gradient ist das Perzeptron-Update.",
  skript="Kapitel 8 „Gradientenabstieg“, Abschnitt „Zurück zum Perzeptron“",
  aufgabe="Der weiche Perzeptron-Loss für einen Punkt x mit Label y ∈ {0, 1} ist L(w) = max(0, (1 − "
          "2y)·w·x). Für x = (1, 2) und w = (1, 1): Wie sieht sein Gradient aus, wenn der Punkt das "
          "Label 0 hat, und wie bei Label 1?\n\n"
          "Die Funktion im Editor rechnet den Gradienten für ein Label aus. Ergänzen Sie den Loss; "
          "max(0, ·) ist `torch.relu`.",
  vorlage="w.requires_grad_(True)\n\ndef gradient_fuer(y):\n    w.grad = None\n"
          "    # der weiche Perzeptron-Loss\n    L = ...\n    L.backward()\n    return w.grad\n\n"
          "grad_y0 = gradient_fuer(0)\ngrad_y1 = gradient_fuer(1)\n"
          "print(grad_y0, grad_y1)",
  hinweise=["Das Skalarprodukt ist `torch.dot(w, x)`, davor steht der Faktor `(1 - 2 * y)`.",
            "`L = torch.relu((1 - 2 * y) * torch.dot(w, x))`."],
  aufloesung="Für Label 0 ist der Gradient x = (1, 2), für Label 1 ist er 0. Der Punkt liegt mit w·x = 3 "
             "auf der Seite der Klasse 1: Mit Label 1 ist er richtig eingeordnet, der Loss ist 0 und "
             "ändert sich nicht.\n\n"
             "Mit Label 0 ist er falsch, und ein Schritt gegen den Gradienten zieht w von x weg; das ist "
             "genau das Perzeptron-Update. Das Skript rechnet mit den Labels −1 und +1, und der Faktor "
             "(1 − 2y) übersetzt 0 und 1 dorthin.",
  ops=["relu/maximum", "backward"],
  signatur="grad_y0: (2,), grad_y1: (2,)",
  setup=lambda r: dict(x=np.array([1., 2]), w=np.array([1., 1])),
  ref=lambda d: dict(grad_y0=np.array([1., 2.]), grad_y1=np.array([0., 0.])),
  torch="w.requires_grad_(True)\n\ndef gradient_fuer(y):\n    w.grad = None\n"
        "    # der weiche Perzeptron-Loss\n"
        "    L = torch.relu((1 - 2 * y) * torch.dot(w, x))\n    L.backward()\n    return w.grad\n\n"
        "grad_y0 = gradient_fuer(0)\ngrad_y1 = gradient_fuer(1)\n"
        "print(grad_y0, grad_y1)",
  hinweiskette=True)

T(id="4.6", welt=W, titel="Zwei ReLU-Neuronen rückwärts",
  quelle="Skript Kap. 9 Übung 1–3",
  lernziel="Du rechnest den Forward Pass, dann ∂L/∂w und ∂L/∂v. Ein toter Pfad gibt den Gradienten 0.",
  skript="Kapitel 9 „Backpropagation“, Übung 1 bis 3",
  aufgabe="Zwei ReLU-Neuronen hintereinander, ohne Bias: y = ReLU(v·x), z = ReLU(w·y), und der "
          "Loss L = ½·(z − t)², mit x = 3, v = 2 und t = 1. Wie groß sind ∂L/∂w und ∂L/∂v, einmal "
          "für w = −1 und einmal für w = +1?\n\n"
          "Die Funktion im Editor rechnet das Netz für ein w aus. Ergänzen Sie den Weg vorwärts.",
  vorlage="def netz(w_wert):\n"
          "    v = torch.tensor(2.0, requires_grad=True)\n"
          "    w = torch.tensor(w_wert, requires_grad=True)\n    # vorwärts: erst y, dann z\n"
          "    y = ...\n    z = ...\n    L = 0.5 * (z - 1.0) ** 2\n    L.backward()\n"
          "    return L.item(), w.grad.item(), v.grad.item()\n\n"
          "L_minus, dw_minus, dv_minus = netz(-1.0)\nL_plus, dw_plus, dv_plus = netz(1.0)\n"
          "print(L_minus, dw_minus, dv_minus)\n"
          "print(L_plus, dw_plus, dv_plus)",
  hinweise=["`y = torch.relu(v * 3.0)`; z entsteht genauso aus w und y.",
            "`z = torch.relu(w * y)`."],
  aufloesung="Bei w = −1 ist z = ReLU(−6) = 0: Das zweite Neuron ist tot, und beide Gradienten sind 0, "
             "auch der nach v, obwohl v an der Rechnung beteiligt war. Ein abgeschnittener Weg genügt, "
             "damit eine ganze Schicht nichts mehr lernt.\n\n"
             "Bei w = +1 ist z = 6, L = 12,5, ∂L/∂w = 30 und ∂L/∂v = 15. Das Skript bringt es auf den "
             "Punkt: In genau einem der beiden Fälle ist ∂L/∂v = 0.",
  ops=["relu", "backward"],
  signatur="L_minus, dw_minus, dv_minus: () für w = −1; L_plus, dw_plus, dv_plus: () für w = +1",
  ref=lambda d: dict(L_minus=0.5, dw_minus=0.0, dv_minus=0.0, L_plus=12.5, dw_plus=30.0, dv_plus=15.0),
  torch="def netz(w_wert):\n"
        "    v = torch.tensor(2.0, requires_grad=True)\n"
        "    w = torch.tensor(w_wert, requires_grad=True)\n    # vorwärts: erst y, dann z\n"
        "    y = torch.relu(v * 3.0)\n    z = torch.relu(w * y)\n    L = 0.5 * (z - 1.0) ** 2\n"
        "    L.backward()\n"
        "    return L.item(), w.grad.item(), v.grad.item()\n\n"
        "L_minus, dw_minus, dv_minus = netz(-1.0)\nL_plus, dw_plus, dv_plus = netz(1.0)\n"
        "print(L_minus, dw_minus, dv_minus)\n"
        "print(L_plus, dw_plus, dv_plus)",
  hinweiskette=True)

T(id="4.7", welt=W, titel="Ein Schritt im kleinsten Netz",
  quelle="VL-11-Notebook §1, §3, §4; Kap. 10",
  lernziel="Du rechnest L = (w·x + b)², beide Gradienten und einen SGD-Schritt. Danach setzt du die Gradienten zurück.",
  skript="Kapitel 10 „Autograd und Berechnungsgraph“, Abschnitt „Ein Beispiel im Kleinen“",
  aufgabe="Das Beispiel aus dem Skript, Zahl für Zahl: x = 3, w = 2, b = 1 und L = (w·x + b)². Wohin "
          "bewegen sich w und b bei einem SGD-Schritt mit der Lernrate 0,01? Ergänzen Sie den "
          "Schritt.",
  vorlage="x = torch.tensor(3.0)\n"
          "w = torch.tensor(2.0, requires_grad=True)\n"
          "b = torch.tensor(1.0, requires_grad=True)\nL = (w * x + b) ** 2\nL.backward()\n"
          "dw, db = w.grad.item(), b.grad.item()\n\nlr = 0.01\nwith torch.no_grad():\n"
          "    # ein Schritt für w und für b\n    w -= ...\n    b -= ...\n    w.grad.zero_()\n"
          "    b.grad.zero_()\nw_neu, b_neu = w, b\nprint(L.item(), dw, db)\n"
          "print(w_neu, b_neu)",
  hinweise=["Der Schritt ist Lernrate mal Gradient: `lr * w.grad`.",
            "`w -= lr * w.grad` und `b -= lr * b.grad`."],
  aufloesung="L = 49, ∂L/∂w = 42, ∂L/∂b = 14, und nach dem Schritt steht w bei 1,58 und b bei 0,86.\n\n"
             "Worauf es ankommt, sind die Zeilen um den Schritt: Er steht unter `torch.no_grad()`, damit "
             "PyTorch ihn nicht in den Graphen schreibt, und danach werden die Gradienten auf 0 gesetzt. "
             "Sonst addiert das nächste `backward()` den neuen Gradienten zum alten, wie 4.10 zeigt.",
  ops=["backward", "grad", "no_grad", "zero_"],
  signatur="L: (), dw: (), db: (), w_neu: (), b_neu: ()",
  ref=lambda d: dict(L=49.0, dw=42.0, db=14.0, w_neu=2 - 0.42, b_neu=1 - 0.14),
  torch="x = torch.tensor(3.0)\n"
        "w = torch.tensor(2.0, requires_grad=True)\n"
        "b = torch.tensor(1.0, requires_grad=True)\nL = (w * x + b) ** 2\nL.backward()\n"
        "dw, db = w.grad.item(), b.grad.item()\n\nlr = 0.01\nwith torch.no_grad():\n"
        "    # ein Schritt für w und für b\n    w -= lr * w.grad\n    b -= lr * b.grad\n"
        "    w.grad.zero_()\n    b.grad.zero_()\nw_neu, b_neu = w, b\nprint(L.item(), dw, db)\n"
        "print(w_neu, b_neu)",
  hinweiskette=True)

T(id="4.8", welt=W, titel="Ein Gewicht einfrieren",
  quelle="VL-11-Notebook §5; Skript Kap. 10 Übung 1",
  lernziel="Eingefrorene Gewichte bekommen keinen Gradienten.",
  skript="Kapitel 10 „Autograd und Berechnungsgraph“, Abschnitt „Freezing“, Übung 1",
  aufgabe="Wieder x = 3, w = 2, b = 1 und L = (w·x + b)², aber diesmal soll w eingefroren sein und "
          "nichts mehr lernen. Das geht mit `w.requires_grad_(False)`, bevor gerechnet wird. Was "
          "steht danach in `w.grad`, und bekommt b seinen Gradienten trotzdem?\n\n"
          "Frieren Sie w ein und führen Sie den Code aus.",
  vorlage="x = torch.tensor(3.0)\n"
          "w = torch.tensor(2.0, requires_grad=True)\n"
          "b = torch.tensor(1.0, requires_grad=True)\n\n"
          "# w einfrieren: es soll nichts mehr lernen\n...\n\nL = (w * x + b) ** 2\nL.backward()\n"
          "print(w.grad, b.grad)\n\nkein_gradient = w.grad is None\n"
          "db = b.grad",
  hinweise=["Eingefroren wird vor der Rechnung, an der Stelle von `...`.",
            "`w.requires_grad_(False)`."],
  aufloesung="In `w.grad` steht `None`, und b bekommt seinen Gradienten 14 wie in 4.7.\n\n"
             "Einfrieren heißt nicht, dass nichts mehr gerechnet wird: Der Gradient muss weiter durch "
             "die eingefrorene Stelle hindurch zu allem, was davor liegt. Gespart wird nur, was der "
             "eingefrorene Tensor selbst bräuchte. So friert man beim Feintuning eines großen Netzes die "
             "vorderen Schichten ein.",
  ops=["detach", "backward"],
  signatur="kein_gradient: bool, db: ()",
  ref=lambda d: dict(kein_gradient=True, db=14.0),
  torch="x = torch.tensor(3.0)\n"
        "w = torch.tensor(2.0, requires_grad=True)\n"
        "b = torch.tensor(1.0, requires_grad=True)\n\n"
        "# w einfrieren: es soll nichts mehr lernen\nw.requires_grad_(False)\n\nL = (w * x + b) ** 2\n"
        "L.backward()\nprint(w.grad, b.grad)\n\nkein_gradient = w.grad is None\n"
        "db = b.grad",
  hinweiskette=True)

T(id="4.9", welt=W, titel="Ein Gewicht an drei Stellen",
  quelle="VL-11-Notebook §6; Skript Kap. 10 Übung 2",
  lernziel="Ein Kernel an drei Stellen ergibt ∂L/∂k = x₁ + x₂ + x₃.",
  skript="Kapitel 10 „Autograd und Berechnungsgraph“, Abschnitt „Geteilte Gewichte: Backprop durch "
         "eine Faltung“, Übung 2",
  aufgabe="Ein einziges Gewicht `kernel` = 0,5 wird an drei Stellen benutzt: L = inp₀·kernel + "
          "inp₁·kernel + inp₂·kernel, mit `inp` = (1, 2, 3). Welchen Gradienten bekommt der Kernel, "
          "und welchen die Eingaben?",
  vorlage="inp.requires_grad_(True)\nkernel.requires_grad_(True)\n\n"
          "# der Loss, mit .sum() zu einer einzigen Zahl\nloss = ...\nloss.backward()\n\n"
          "kernel_grad, input_grad = kernel.grad, inp.grad\n"
          "print(kernel_grad, input_grad)",
  hinweise=["`kernel` hat den Shape (1,), also auch der Ausdruck für L; `.sum()` macht daraus eine "
            "Zahl.",
            "`loss = (inp[0] * kernel + inp[1] * kernel + inp[2] * kernel).sum()`."],
  aufloesung="Der Kernel bekommt 1 + 2 + 3 = 6: Die Beiträge seiner drei Verwendungen addieren sich. "
             "Jede Eingabe bekommt 0,5, den Wert des Kernels.\n\n"
             "Genau so arbeitet eine Faltung: ein Gewicht an vielen Orten, und sein Gradient sammelt "
             "alle Orte ein. Das Addieren ist das normale Verhalten von PyTorch, nicht die Ausnahme, und "
             "darum muss man Gradienten zurücksetzen.",
  ops=["Indexierung", "backward"],
  signatur="kernel_grad: (1,), input_grad: (3,)",
  setup=lambda r: dict(inp=np.array([1., 2, 3]), kernel=np.array([0.5])),
  ref=lambda d: dict(kernel_grad=np.array([6.]), input_grad=np.array([.5, .5, .5])),
  torch="inp.requires_grad_(True)\nkernel.requires_grad_(True)\n\n"
        "# der Loss, mit .sum() zu einer einzigen Zahl\n"
        "loss = (inp[0] * kernel + inp[1] * kernel + inp[2] * kernel).sum()\nloss.backward()\n\n"
        "kernel_grad, input_grad = kernel.grad, inp.grad\n"
        "print(kernel_grad, input_grad)",
  hinweiskette=True)

T(id="4.10", welt=W, titel="Zweimal backward()",
  quelle="VL-11-Notebook §4 („sonst wird akkumuliert!“); assess autograd",
  lernziel="Zweimal `backward()` ergibt den doppelten Gradienten. Darum musst du zurücksetzen.",
  skript="Kapitel 10 „Autograd und Berechnungsgraph“, Abschnitt „Ein Beispiel im Kleinen“",
  aufgabe="Die Funktion ist 3·w, ihre Ableitung also 3. Was steht in `w.grad`, wenn man `backward()` "
          "mehrmals hintereinander aufruft? Führen Sie den Code aus und sehen Sie nach. Setzen Sie "
          "dann vor dem dritten Aufruf den Gradienten mit `w.grad.zero_()` zurück.",
  vorlage="w = torch.tensor([2.0], requires_grad=True)\n(3 * w).sum().backward()\n"
          "nach_einmal = w.grad.item()\n(3 * w).sum().backward()\nnach_zweimal = w.grad.item()\n\n"
          "# den Gradienten auf 0 setzen\n...\n(3 * w).sum().backward()\nnach_reset = w.grad.item()\n"
          "print(nach_einmal, nach_zweimal, nach_reset)",
  hinweise=["An die Stelle von `...` gehört der Aufruf, der den Gradienten auf 0 setzt.",
            "`w.grad.zero_()`."],
  aufloesung="3, dann 6, und nach dem Zurücksetzen wieder 3; ohne das Zurücksetzen stand dort 9. PyTorch "
             "addiert jeden neuen Gradienten zum alten. Das ist Absicht und der Grund für `zero_grad()` "
             "in jeder Trainingsschleife.\n\n"
             "Wer es vergisst, bekommt keine Fehlermeldung, sondern Schritte, die mit jeder Epoche "
             "größer werden: Das Training wird langsam instabil statt laut kaputt.",
  ops=["backward", "grad"],
  signatur="nach_einmal: (), nach_zweimal: (), nach_reset: ()",
  ref=lambda d: dict(nach_einmal=3.0, nach_zweimal=6.0, nach_reset=3.0),
  torch="w = torch.tensor([2.0], requires_grad=True)\n(3 * w).sum().backward()\n"
        "nach_einmal = w.grad.item()\n(3 * w).sum().backward()\nnach_zweimal = w.grad.item()\n\n"
        "# den Gradienten auf 0 setzen\nw.grad.zero_()\n(3 * w).sum().backward()\n"
        "nach_reset = w.grad.item()\n"
        "print(nach_einmal, nach_zweimal, nach_reset)",
  hinweiskette=True)

T(id="4.11", welt=W, titel="Wie steil geht es in eine Richtung?",
  quelle="Blatt 5, Aufgabe 5; Hintergrund Analysis",
  lernziel="Du rechnest ∇f bei (π/4, π/4). Die Richtungsableitung ist ∇f · u/‖u‖.",
  skript="Kapitel „Hintergrundwissen Analysis“, Abschnitt „Die Richtungsableitung ist ein "
         "Skalarprodukt“",
  aufgabe="Die Eierkartonfläche ist f(x, y) = sin(x)·sin(y). In `p` steht die Stelle (π/4, π/4), in "
          "`u` die Richtung (2, 1). Wie steil geht es von p aus in Richtung u bergauf?\n\n"
          "Das ist das Skalarprodukt des Gradienten mit der Richtung, und die muss dafür die Länge 1 "
          "haben: u/‖u‖, mit `u.norm()`.",
  vorlage="p.requires_grad_(True)\nf = torch.sin(p[0]) * torch.sin(p[1])\nf.backward()\n"
          "f_wert, grad = f.item(), p.grad\nprint(f_wert, grad)\n\n# die Steigung in Richtung u\n"
          "richtung = ...\n"
          "print(richtung)",
  hinweise=["Erst u auf die Länge 1 bringen, dann `torch.dot` mit dem Gradienten.",
            "`richtung = torch.dot(grad, u / u.norm())`."],
  aufloesung="Rund 0,671. Der Gradient ist (0,5, 0,5) und zeigt in die Richtung des steilsten Anstiegs; "
             "die Steigung in jede andere Richtung ist sein Skalarprodukt mit ihr.\n\n"
             "Wer u nicht normiert, bekommt 1,5, eine Zahl, die mit der Länge von u wächst und trotzdem "
             "plausibel aussieht. Genau dort passiert der Fehler am häufigsten.",
  ops=["sin", "backward", "dot"],
  signatur="f_wert: (), grad: (2,), richtung: ()",
  setup=lambda r: dict(p=np.array([np.pi / 4, np.pi / 4]), u=np.array([2., 1])),
  ref=lambda d: dict(f_wert=0.5, grad=np.array([0.5, 0.5]), richtung=1.5 / np.sqrt(5)),
  torch="p.requires_grad_(True)\nf = torch.sin(p[0]) * torch.sin(p[1])\nf.backward()\n"
        "f_wert, grad = f.item(), p.grad\nprint(f_wert, grad)\n\n# die Steigung in Richtung u\n"
        "richtung = torch.dot(grad, u / u.norm())\n"
        "print(richtung)",
  hinweiskette=True)

T(id="4.12", welt=W, titel="Die Jacobi-Matrix der Softmax",
  quelle="Blatt 5 (Jacobimatrix); Hintergrund Analysis",
  lernziel="Die zeilenweisen Gradienten ergeben J = diag(s) − s·sᵀ.",
  skript="Kapitel „Hintergrundwissen Analysis“, Abschnitt „Die Ableitung als beste lineare Näherung“",
  aufgabe="Die Ableitung einer Funktion, die einen Vektor ausgibt, ist eine Matrix, die "
          "Jacobi-Matrix: Zeile i ist der Gradient der i-ten Ausgabe. PyTorch rechnet sie mit "
          "`torch.autograd.functional.jacobian(f, v)` aus. Wie sieht sie für die Softmax an der "
          "Stelle `v` aus, und was fällt an ihren Zeilensummen auf?",
  vorlage="def f(x):\n    return torch.softmax(x, dim=0)\n\nJ = ...\nprint(J)\n"
          "print(J.sum(dim=1))",
  hinweise=["Die Funktion steht schon da; `jacobian` bekommt sie und die Stelle.",
            "`J = torch.autograd.functional.jacobian(f, v)`."],
  aufloesung="Jede Zeile summiert sich zu 0, bis auf Rundung. Der Grund: Die Ausgaben der Softmax "
             "ergeben zusammen immer 1, und wenn man alle Eingaben um dasselbe verschiebt, ändert sich "
             "nichts; das war die Pointe von 3.4.\n\n"
             "Die geschlossene Form ist diag(s) − s·sᵀ mit s = softmax(v). Auf der Diagonale steht also "
             "sᵢ·(1 − sᵢ), genau wie bei der Ableitung der Sigmoidfunktion.",
  ops=["softmax", "gradient", "stack"],
  signatur="v: (3,) -> J: (3, 3)",
  setup=lambda r: dict(v=r.normal(size=3)),
  ref=lambda d: (lambda s: dict(J=np.diag(s) - np.outer(s, s)))(np.exp(d["v"]) / np.exp(d["v"]).sum()),
  torch="def f(x):\n    return torch.softmax(x, dim=0)\n\n"
        "J = torch.autograd.functional.jacobian(f, v)\nprint(J)\n"
        "print(J.sum(dim=1))",
  hinweiskette=True)

T(id="4.13", welt=W, titel="Ein totes Neuron",
  quelle="Skript Kap. 11 Übung",
  lernziel="Mit w = (−1, −1) und b = −3 gibt das Neuron auf nichtnegativen Daten 0 aus. Sein Gradient ist auch 0.",
  skript="Kapitel 11 „Aktivierungsfunktionen“, Abschnitt „Problem bei ReLU: sterbende Neuronen“",
  aufgabe="Ein ReLU-Neuron mit w = (−1, −1) und b = −3 bekommt die 20 Datenpunkte in `X`, alle mit "
          "Einträgen nicht unter 0. Was gibt es aus, und welche Gradienten bekommen w und b? Ergänzen "
          "Sie den Weg vorwärts, out = ReLU(X·w + b); X·w schreibt sich `X @ w`.",
  vorlage="w = torch.tensor([-1.0, -1.0], requires_grad=True)\n"
          "b = torch.tensor(-3.0, requires_grad=True)\n\nout = ...\nout.sum().backward()\n\n"
          "out_max = out.max()\ngrad_w, grad_b = w.grad, b.grad\n"
          "print(out_max, grad_w, grad_b)",
  hinweise=["ReLU ist `torch.relu`.",
            "`out = torch.relu(X @ w + b)`."],
  aufloesung="Die größte Ausgabe ist 0, und beide Gradienten sind 0. X·w + b ist für jeden Punkt "
             "negativ, also ist das Neuron tot, und es bleibt tot: Der einzige Weg, seine Gewichte zu "
             "ändern, liefe über genau diesen Gradienten.\n\n"
             "Nichts stürzt ab, das Neuron kostet nur Kapazität. Das ist das Argument für Leaky ReLU, "
             "die links von 0 eine kleine Steigung behält.",
  ops=["relu", "@", "backward"],
  signatur="X: (20, 2) ≥ 0 -> out_max, grad_w, grad_b",
  setup=lambda r: dict(X=r.uniform(0, 5, size=(20, 2))),
  ref=lambda d: dict(out_max=0.0, grad_w=np.zeros(2), grad_b=0.0),
  torch="w = torch.tensor([-1.0, -1.0], requires_grad=True)\n"
        "b = torch.tensor(-3.0, requires_grad=True)\n\nout = torch.relu(X @ w + b)\n"
        "out.sum().backward()\n\nout_max = out.max()\ngrad_w, grad_b = w.grad, b.grad\n"
        "print(out_max, grad_w, grad_b)",
  hinweiskette=True)

T(id="4.14", welt=W, titel="Die Kettenregel an sin(x²)",
  quelle="Hintergrund Analysis; Kap. 9",
  lernziel="Autograd liefert 2x·cos(x²).",
  skript="Kapitel 8 „Gradientenabstieg“, Abschnitt „Kurze Erinnerung an die Kettenregel“",
  aufgabe="Nach der Kettenregel ist die Ableitung von sin(x²) gleich 2x·cos(x²): äußere mal innere "
          "Ableitung. Ergänzen Sie die Formel und vergleichen Sie mit dem, was `backward()` an den "
          "fünf Stellen in `x` ausrechnet.",
  vorlage="x.requires_grad_(True)\ntorch.sin(x ** 2).sum().backward()\ngrad = x.grad\n\n"
          "# die Formel aus der Kettenregel\nformel = ...\n\nprint(grad)\n"
          "print(formel)",
  hinweise=["cos ist `torch.cos`, x² ist `x ** 2`.",
            "`formel = 2 * x * torch.cos(x ** 2)`."],
  aufloesung="Beide Zeilen stimmen überein. Eine Funktion, deren Ableitung man hinschreiben kann, ist "
             "die einfachste Probe für jede Rechnung mit Gradienten.\n\n"
             "Weicht so etwas ab, liegt es meist an der Reihenfolge der Verkettung: cos(x)·2x statt "
             "cos(x²)·2x, innen und außen vertauscht. In längeren Rechnungen bleibt genau diese "
             "Verwechslung unentdeckt.",
  ops=["sin", "**", "backward"],
  signatur="x: (n,) -> grad: (n,)",
  setup=lambda r: dict(x=r.uniform(-2, 2, size=5)),
  ref=lambda d: dict(grad=2 * d["x"] * np.cos(d["x"] ** 2), formel=2 * d["x"] * np.cos(d["x"] ** 2)),
  torch="x.requires_grad_(True)\ntorch.sin(x ** 2).sum().backward()\ngrad = x.grad\n\n"
        "# die Formel aus der Kettenregel\nformel = 2 * x * torch.cos(x ** 2)\n\nprint(grad)\n"
        "print(formel)",
  hinweiskette=True)

def _graph_namen(torch):
    """Die Knotennamen des Graphen aus dem Skript, vom Kopf bis zum Blatt `w`, so wie diese PyTorch-
    Fassung sie nennt. Der Grader rechnet sie selbst aus, statt sie hinzuschreiben: die Ziffer am Ende
    (`PowBackward0`) ist eine Eigenheit der Version."""
    x = torch.tensor(3.0)
    w = torch.tensor(2.0, requires_grad=True)
    b = torch.tensor(1.0, requires_grad=True)
    k, namen = ((w * x + b) ** 2).grad_fn, []
    while k is not None:
        namen.append(type(k).__name__)
        k = k.next_functions[0][0] if k.next_functions else None
    return namen


def _check_grad_fn(ns, d):
    from . import gefordert, to_np
    gefordert(ns, "L", "kopf", "kette")
    torch = ns["torch"]
    erwartet = _graph_namen(torch)
    L, kopf, kette = ns["L"], ns["kopf"], ns["kette"]
    if not isinstance(L, torch.Tensor) or L.grad_fn is None:
        raise AssertionError("`L` hat keinen Berechnungsgraphen (`L.grad_fn` ist `None`). Leg `w` und `b` mit "
                             "`requires_grad=True` an, dann merkt sich PyTorch jede Rechnung damit.")
    if abs(float(to_np(L)) - 49.0) > 1e-4:
        raise AssertionError("`L` hat nicht den Wert aus dem Skript. Rechne mit x = 3, w = 2, b = 1 und "
                             "L = (w·x + b)².")
    if not isinstance(kopf, str):
        raise AssertionError(f"`kopf` ist kein Text, sondern `{type(kopf).__name__}`. Den Namen eines Knotens "
                             "liefert `type(knoten).__name__`.")
    if kopf.startswith("<"):
        raise AssertionError("In `kopf` steht die Darstellung des Knotens, wie `print` sie zeigt, mit spitzen "
                             "Klammern. Gesucht ist nur sein Name: `type(L.grad_fn).__name__`.")
    if kopf != erwartet[0]:
        wo = ("ein Knoten weiter vorn im Graphen. Der Kopf gehört zur letzten Rechnung, aus der `L` entstanden ist"
              if kopf in erwartet else "kein Knoten dieses Graphen. Lies ihn an `L.grad_fn` ab")
        raise AssertionError(f"`kopf` ist {wo}.")
    if not isinstance(kette, (list, tuple)) or not all(isinstance(n, str) for n in kette):
        raise AssertionError("`kette` soll eine Liste von Namen sein, also von Texten wie `kopf`.")
    if not kette or kette[0] != erwartet[0]:
        raise AssertionError("`kette` beginnt nicht beim Kopf. Der erste Name ist derselbe wie in `kopf`.")
    for i, (ist, soll) in enumerate(zip(kette, erwartet)):
        if ist != soll:
            raise AssertionError(f"An Stelle {i + 1} von `kette` steht nicht der Knoten, zu dem der Weg führt. "
                                 "Folge jedes Mal dem ersten Eintrag: `knoten.next_functions[0][0]`.")
    if len(kette) < len(erwartet):
        raise AssertionError("`kette` hört zu früh auf. Sie endet erst beim Blatt `w`, einem Knoten, dessen "
                             "`next_functions` leer ist.")
    if len(kette) > len(erwartet):
        raise AssertionError("`kette` ist länger als der Weg. Nach dem Blatt `w` kommt kein Knoten mehr.")


T(id="4.15", welt=W, titel="Was backward() abläuft",
  quelle="VL-11-Notebook §2; assess autograd-berechnungsgraph",
  lernziel="Jeder Tensor aus einer Rechnung mit `requires_grad` trägt eine `grad_fn`. Über `next_functions` "
           "läufst du den Graphen von L zurück bis zum Parameter.",
  skript="Kapitel 10 „Autograd und Berechnungsgraph“, Abschnitt „Ein Beispiel im Kleinen“",
  aufgabe="`L.backward()` sieht aus wie ein einziger Befehl. Dahinter steht ein Graph, den PyTorch "
          "beim Vorwärtsrechnen mitgeschrieben hat, mit einem Knoten je Rechenschritt. Der Code im "
          "Editor läuft ihn für das Netz aus 4.7 vom Loss aus rückwärts ab; von einem Knoten `k` "
          "führt `k.next_functions` zu seinen Vorgängern. Welche Knoten liegen auf dem Weg?",
  vorlage="x = torch.tensor(3.0)\n"
          "w = torch.tensor(2.0, requires_grad=True)\n"
          "b = torch.tensor(1.0, requires_grad=True)\nL = (w * x + b) ** 2\n\nk = L.grad_fn\n"
          "kopf = type(k).__name__\nkette = [kopf]\nwhile k.next_functions:\n"
          "    # zum ersten Vorgänger von k\n    k = ...\n    kette.append(type(k).__name__)\n"
          "print(kette)",
  hinweise=["`k.next_functions` ist eine Liste von Paaren; im ersten Paar steht vorn der erste "
            "Vorgänger.",
            "`k = k.next_functions[0][0]`."],
  aufloesung="Die Kette ist PowBackward0, AddBackward0, MulBackward0, AccumulateGrad: das Quadrat, die "
             "Addition von b, die Multiplikation mit x, und am Ende das Blatt w, in dessen `.grad` der "
             "Gradient landet.\n\n"
             "`backward()` ist nichts anderes als die Kettenregel aus der Backpropagation, Knoten für "
             "Knoten rückwärts. Jeder Knoten weiß, wie sein eigener Rechenschritt abgeleitet wird.",
  ops=["grad_fn", "next_functions"],
  signatur="L: () -> kopf: str, kette: list[str]",
  check=_check_grad_fn,
  torch="x = torch.tensor(3.0)\n"
        "w = torch.tensor(2.0, requires_grad=True)\n"
        "b = torch.tensor(1.0, requires_grad=True)\nL = (w * x + b) ** 2\n\nk = L.grad_fn\n"
        "kopf = type(k).__name__\nkette = [kopf]\nwhile k.next_functions:\n"
        "    # zum ersten Vorgänger von k\n    k = k.next_functions[0][0]\n"
        "    kette.append(type(k).__name__)\n"
        "print(kette)",
  hinweiskette=True)
