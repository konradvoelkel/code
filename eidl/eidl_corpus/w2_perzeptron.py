"""Welt 2 – Perzeptron: Inferenz, Updateregel, Training, Evaluation (Kap. 2/3/12, Blatt 2/4).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach (Batch, Shape). Die frühere Fassung
steht in der Git-Geschichte.
"""
import numpy as np

from . import T, gefordert, linear_vorhersage, nachgerechnet
from .data import blobs, iris_setosa_versicolor, make_moons

W = "2 Perzeptron"

T(id="2.1", welt=W, titel="Die Stufe des Perzeptrons",
  quelle="Blatt 4, Aufgabe 2 (heaviside)",
  lernziel="Die Heaviside-Funktion ist eine Stufe. Bei x = 0 liefert sie 0.",
  skript="Kapitel 2 „Neuron und Perzeptron“, Abschnitt „Das Perzeptron“",
  aufgabe="Das Perzeptron entscheidet mit einer Stufe: Was größer als 0 ist, wird 1, alles andere 0. Ergänzen "
          "Sie in `torch.where` die Bedingung. In `x` stehen die Zahlen −2, −0,1, 0,1, 3 und 0: Was kommt bei "
          "der 0 heraus?",
  vorlage="def heaviside(x):\n    return torch.where(..., 1.0, 0.0)\n\nprint(x)\nh = heaviside(x)\nprint(h)",
  hinweise=["Die Bedingung ist ein Vergleich mit 0, wie die Maske in Aufgabe 1.9.",
            "`x > 0`: echt größer, damit die 0 selbst eine 0 ergibt."],
  aufloesung="Bei x = 0 kommt 0 heraus, weil die Bedingung ein echtes Größerzeichen hat. Im Skript steht die "
             "Inferenz als [w·x + b > 0]: Ein Punkt genau auf der Trenngeraden gehört zur Klasse 0.\n\n"
             "Für das Lernen hat die Stufe eine Schattenseite: Sie ist fast überall flach, ihre Ableitung ist "
             "dort 0. Darum lässt sich ein Netz aus Stufen nicht mit Gradienten trainieren, und später kommen "
             "glatte Aktivierungen an ihre Stelle.",
  ops=["where", ">"], signatur="x: (5,) -> h: (5,)",
  setup=lambda r: dict(x=np.array([-2.0, -0.1, 0.1, 3.0, 0.0])),
  ref=lambda d: dict(h=np.array([0., 0, 1, 1, 0])),
  torch="def heaviside(x):\n    return torch.where(x > 0, 1.0, 0.0)\n\nprint(x)\nh = heaviside(x)\nprint(h)",
  hinweiskette=True)

T(id="2.2", welt=W, titel="Der Bias als nulltes Gewicht",
  quelle="Blatt 2 Hinweis (Bias-Trick); Blatt 4 perceptron_infer",
  lernziel="Mit x₀ := 1 und w₀ := b wird w·x + b ein einziges Skalarprodukt.",
  skript="Kapitel 2 „Neuron und Perzeptron“, Abschnitt „Das Perzeptron“",
  aufgabe="Ein Perzeptron mit Bias b und Gewichten w sagt 1 voraus, wenn w·x + b > 0 ist. Mit einem Trick wird "
          "daraus ein einziges Skalarprodukt: Der Bias wird zum nullten Gewicht, und vor jeden Datenpunkt kommt "
          "eine 1.\n\n"
          "In `params` steht (b, w₁, w₂), in `X` stehen sechs Datenpunkte. Hängen Sie mit `torch.cat` die "
          "Spalte aus Einsen vor `X`; die Zeile darunter klassifiziert dann alle Punkte auf einmal.",
  vorlage="print(params)\neinsen = torch.ones(len(X), 1)\n\n# die Einsen vorn, Shape (6, 3)\n"
          "X1 = torch.cat(..., dim=1)\n\ny_pred = (X1 @ params > 0).float()\nprint(y_pred)",
  hinweise=["`torch.cat` bekommt eine Liste der Tensoren, die nebeneinanderstehen sollen, in dieser "
            "Reihenfolge.",
            "`torch.cat([einsen, X], dim=1)`."],
  aufloesung="Aus w·x + b wird (b, w₁, w₂) · (1, x₁, x₂): Der Bias ist ein Gewicht wie jedes andere, nur dass "
             "sein Eingang immer 1 ist.\n\n"
             "Damit braucht der Code keinen Sonderfall, und für einen ganzen Batch ist die Inferenz ein "
             "Matrixprodukt und ein Vergleich. Derselbe Trick kommt bei der logistischen Regression wieder.",
  ops=["cat", "ones", "@"], signatur="X: (6, 2), params: (3,) -> y_pred: (6,)",
  setup=lambda r: dict(X=r.normal(size=(6, 2)), params=np.array([-0.5, 1.0, 2.0])),
  ref=lambda d: dict(y_pred=((np.c_[np.ones(6), d["X"]] @ d["params"]) > 0).astype(float)),
  torch="print(params)\neinsen = torch.ones(len(X), 1)\n\n# die Einsen vorn, Shape (6, 3)\n"
        "X1 = torch.cat([einsen, X], dim=1)\n\ny_pred = (X1 @ params > 0).float()\nprint(y_pred)",
  hinweiskette=True)

T(id="2.3", welt=W, titel="Wie oft liegt der Klassifikator falsch?",
  quelle="Blatt 4, Aufgabe 2",
  lernziel="Die Zahl der Fehlklassifikationen ist der einfachste Erfolgsmaßstab.",
  skript="Kapitel 3 „Das Perzeptron trainieren“, Abschnitt „Die Lernregel“",
  aufgabe="Ein Klassifikator hat für fünf Punkte die Labels in `label` vorhergesagt, die richtigen stehen in "
          "`true_label`. An wie vielen Stellen liegt er falsch? `!=` vergleicht Stelle für Stelle, `.sum()` "
          "zählt, wie oft dabei `True` herauskommt, und `.item()` macht daraus eine gewöhnliche Zahl.",
  vorlage="print(label)\nprint(true_label)\n\n# an wie vielen Stellen unterscheiden sie sich?\nfehler = ...\n"
          "print(fehler)",
  hinweise=["`label != true_label` liefert an jeder Stelle `True` oder `False`.",
            "`(label != true_label).sum().item()` zählt die `True`."],
  aufloesung="Zwei Fehler, an der zweiten und an der vierten Stelle. Diese Zahl ist der einfachste "
             "Erfolgsmaßstab, und das Skript misst damit Fehlerrate und Genauigkeit.\n\n"
             "Zum Trainieren taugt sie nicht: Sie springt in ganzen Schritten, und eine kleine Änderung der "
             "Gewichte ändert sie meist gar nicht. Ihre Ableitung ist fast überall 0. Darum braucht das "
             "Training später einen glatteren Loss (Verlust).",
  ops=["!=", "sum", "item"], signatur="label, true_label: (5,) -> fehler: int",
  setup=lambda r: dict(label=np.array([1, 0, 1, 1, 0]), true_label=np.array([1, 1, 1, 0, 0])),
  ref=lambda d: dict(fehler=int((d["label"] != d["true_label"]).sum())),
  torch="print(label)\nprint(true_label)\n\n# an wie vielen Stellen unterscheiden sie sich?\n"
        "fehler = (label != true_label).sum().item()\nprint(fehler)",
  hinweiskette=True)

T(id="2.4", welt=W, titel="Ein Schritt der Perzeptronregel",
  quelle="Skript Kap. 3 Übung 1–2",
  lernziel="Die Regel lautet w¹ = w⁰ + ρ·(y − f(x))·x. Die Aktivierung steigt dabei um ρ·‖x‖².",
  skript="Kapitel 3 „Das Perzeptron trainieren“, Abschnitt „Die Lernregel“, Übung 1 bis 2",
  aufgabe="Der Punkt x = (2, 1) hat das Label y = 1. Das Perzeptron startet mit w⁰ = (−3, 1), die Lernrate ist "
          "ρ = 0,5. Klassifiziert es den Punkt richtig? Wenn nicht, korrigiert die Perzeptronregel "
          "w¹ = w⁰ + ρ·(y − f(x))·x das Gewicht.\n\n"
          "Gehen Sie einen Schritt und sehen Sie nach, um wie viel die Aktivierung w·x dabei wächst.",
  vorlage="# die Vorhersage vor dem Schritt\nf = (torch.dot(w0, x) > 0).float()\n\n# ein Schritt der Regel\n"
          "w1 = ...\n\ndelta = torch.dot(w1, x) - torch.dot(w0, x)\nprint(f, w1, delta)",
  hinweise=["Vor dem Schritt ist w⁰·x = −5, also f(x) = 0. Was wird damit aus y − f(x)?",
            "`w1 = w0 + rho * (y - f) * x`."],
  aufloesung="w¹ = (−2, 1,5), und die Aktivierung wächst um 2,5. Das ist kein Zufall der Zahlen: Ein Schritt "
             "ändert w·x um ρ·‖x‖², hier 0,5 · 5, ganz gleich, wie schlecht das alte w war.\n\n"
             "Nach k Schritten ist w·x also um k·ρ·‖x‖² gewachsen, und irgendwann ist es positiv. Das ist der "
             "Kern des Konvergenzarguments im Skript.",
  ops=["dot", "+", "*"], signatur="x, w0: (2,), y, rho -> w1: (2,), delta",
  setup=lambda r: dict(x=np.array([2., 1]), w0=np.array([-3., 1]), y=1.0, rho=0.5),
  ref=lambda d: dict(w1=np.array([-2.0, 1.5]), delta=0.5 * 5),
  torch="# die Vorhersage vor dem Schritt\nf = (torch.dot(w0, x) > 0).float()\n\n# ein Schritt der Regel\n"
        "w1 = w0 + rho * (y - f) * x\n\ndelta = torch.dot(w1, x) - torch.dot(w0, x)\nprint(f, w1, delta)",
  hinweiskette=True)

T(id="2.5", welt=W, titel="Wie viele Schritte bis zur richtigen Klasse?",
  quelle="Skript Kap. 3 Übung 3; Blatt 3 Aufgabe 4",
  lernziel="Die Zahl der Updates lässt sich aus ρ·‖x‖² ausrechnen.",
  skript="Kapitel 3 „Das Perzeptron trainieren“, Abschnitt „Die Lernregel“, Übung 3",
  aufgabe="Derselbe Punkt, derselbe Start wie in 2.4. Wie viele Schritte w ← w + ρ·x braucht es, bis w·x > 0 "
          "gilt und der Punkt richtig klassifiziert ist? Die Schleife im Editor zählt mit; ergänzen Sie den "
          "Schritt.",
  vorlage="w = w0\nschritte = 0\nwhile torch.dot(w, x) <= 0:\n    # ein Schritt\n    w = ...\n    schritte += 1\n"
          "print(schritte)",
  hinweise=["Der Punkt hat das Label 1 und wird falsch klassifiziert; bei jedem Schritt kommt ρ·x dazu.",
            "`w = w + rho * x`."],
  aufloesung="Drei. Die Aktivierung startet bei −5 und wächst je Schritt um 2,5: −2,5, dann 0, dann 2,5. Nach "
             "zwei Schritten steht sie genau auf 0, und das reicht nicht, denn die Regel verlangt w·x > 0 mit "
             "echtem Größerzeichen.\n\n"
             "Ausrechnen lässt sich die Zahl auch ohne Schleife: die kleinste ganze Zahl k mit −5 + 2,5·k > 0.",
  ops=["while", "dot"], signatur="x, w0: (2,), rho -> schritte: int",
  setup=lambda r: dict(x=np.array([2., 1]), w0=np.array([-3., 1]), rho=0.5),
  ref=lambda d: dict(schritte=3),
  torch="w = w0\nschritte = 0\nwhile torch.dot(w, x) <= 0:\n    # ein Schritt\n    w = w + rho * x\n"
        "    schritte += 1\nprint(schritte)",
  hinweiskette=True)


def _check_train(ns, d):
    # Der Grader rechnet die Genauigkeit aus `w` nach, statt der gemeldeten Zahl zu glauben
    # (Grader-Durchgang 001: `acc = 1.0` bestand).
    gefordert(ns, "w", "acc")
    y = np.asarray(d["y"], dtype=np.float64)
    acc = float((linear_vorhersage(ns["w"], d["X"], 3) == y).mean())
    nachgerechnet(ns["acc"], acc, "acc")
    assert acc == 1.0, f"Trainingsgenauigkeit {acc:.2f}, auf linear trennbaren Daten muss 1.0 herauskommen"


T(id="2.6", welt=W, titel="Die Regel über einen ganzen Datensatz",
  quelle="Blatt 2 Aufgabe 1; Blatt 4 Aufgabe 2 (Trainingsschleife)",
  lernziel="Über Epochen und Datenpunkte laufen und die Updateregel anwenden. Bei trennbaren Daten konvergiert sie.",
  skript="Kapitel 3 „Das Perzeptron trainieren“, Abschnitt „Die Lernregel“",
  aufgabe="Jetzt läuft die Regel über einen ganzen Datensatz: 40 Punkte in `X`, Labels 0 und 1 in `y`. Die "
          "Schleife im Editor geht die Punkte einzeln durch, Epoche für Epoche, und hört auf, sobald eine "
          "Epoche ohne Fehler bleibt. Es fehlt das Update für einen falsch klassifizierten Punkt.",
  vorlage="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nw = torch.zeros(3)\nrho = 0.1\n\n"
          "for epoche in range(10):\n    fehler = 0\n    for i in range(len(X)):\n"
          "        f = float(torch.dot(X1[i], w) > 0)\n        if f != y[i]:\n            # die Perzeptronregel\n"
          "            w = ...\n            fehler += 1\n    print(epoche, fehler)\n    if fehler == 0:\n"
          "        break\n\nacc = ((X1 @ w > 0).float() == y).float().mean()",
  hinweise=["Die Regel aus 2.4, mit dem i-ten Punkt `X1[i]` und seinem Label `y[i]`.",
            "`w = w + rho * (y[i] - f) * X1[i]`."],
  aufloesung="In der zweiten Epoche macht das Perzeptron keinen Fehler mehr, und die Schleife hört auf. "
             "Gerechnet wird nur bei Fehlern: Bei richtiger Klassifikation ist y − f(x) = 0, und es passiert "
             "nichts.\n\n"
             "Dass die Schleife überhaupt endet, liegt an den Daten. Sie sind linear trennbar, und für diesen "
             "Fall beweist das Skript, dass die Regel nach endlich vielen Fehlern eine trennende Gerade findet. "
             "Auf nicht trennbaren Daten liefe dieselbe Schleife endlos; darum steht oben eine Obergrenze von "
             "zehn Epochen.",
  ops=["for", "dot", "cat"], signatur="X: (40, 2), y: (40,) -> w: (3,), acc",
  setup=lambda r: dict(zip(("X", "y"), blobs(r, n=40))), check=_check_train,
  torch="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nw = torch.zeros(3)\nrho = 0.1\n\n"
        "for epoche in range(10):\n    fehler = 0\n    for i in range(len(X)):\n"
        "        f = float(torch.dot(X1[i], w) > 0)\n        if f != y[i]:\n            # die Perzeptronregel\n"
        "            w = w + rho * (y[i] - f) * X1[i]\n            fehler += 1\n    print(epoche, fehler)\n"
        "    if fehler == 0:\n        break\n\nacc = ((X1 @ w > 0).float() == y).float().mean()",
  hinweiskette=True)


def _check_err(limit, n_gewichte=3, ab=0):
    """`ab` ist der erste Punkt, auf dem gemessen wird -- bei 2.7 und 2.9 der Testteil."""
    def check(ns, d):
        # Nachgerechnet aus `w`, nicht geglaubt: `fehlerquote = 0.0` bestand vorher.
        gefordert(ns, "w", "fehlerquote")
        if ns["fehlerquote"] is Ellipsis:
            raise AssertionError("Bei `fehlerquote` steht noch `...`: Dort fehlt noch etwas.")
        y = np.asarray(d["y"], dtype=np.float64)[ab:]
        err = float((linear_vorhersage(ns["w"], d["X"], n_gewichte)[ab:] != y).mean())
        nachgerechnet(ns["fehlerquote"], err, "fehlerquote")
        assert 0 <= err <= limit, f"Fehlerquote {err:.2f} > {limit}"
    return check


T(id="2.7", welt=W, titel="Alle Updates einer Epoche auf einmal",
  quelle="Blatt 4 (Minibatch-Bonus); Blatt 2 Aufgabe 3 (Train-Test-Split)",
  lernziel="Die Updateregel vektorisiert als w += ρ·Xᵀ·(y − ŷ); gemessen wird auf einem Testset.",
  skript="Kapitel 3 „Das Perzeptron trainieren“, Abschnitt „Die Lernregel“",
  aufgabe="Statt Punkt für Punkt lässt sich die Regel auch für alle Punkte einer Epoche auf einmal anwenden: "
          "w ← w + ρ·Xᵀ·(y − ŷ). Trainiert wird auf den ersten 60 Punkten, gemessen auf den letzten 20, dem "
          "Testset, das das Modell nie gesehen hat. Ergänzen Sie das Update.",
  vorlage="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nX_tr, y_tr = X1[:60], y[:60]\n"
          "X_te, y_te = X1[60:], y[60:]\nw = torch.zeros(3)\nrho = 0.01\n\nfor epoche in range(50):\n"
          "    y_hat = (X_tr @ w > 0).float()\n    # alle Updates einer Epoche\n    w = ...\n\n"
          "y_te_hat = (X_te @ w > 0).float()\nfehlerquote = (y_te_hat != y_te).float().mean()\nprint(fehlerquote)",
  hinweise=["Die Formel mit `X_tr`, `y_tr` und `y_hat`; die Transponierte schreibt sich `X_tr.T`.",
            "`w = w + rho * X_tr.T @ (y_tr - y_hat)`."],
  aufloesung="Die Fehlerquote auf den 20 Testpunkten ist 0. Das Produkt Xᵀ·(y − ŷ) sammelt die Beiträge aller "
             "falsch klassifizierten Punkte ein, denn für die richtigen steht in y − ŷ eine 0.\n\n"
             "Gemessen wird auf Daten, die das Modell nicht gesehen hat: Die Trainingsgenauigkeit sagt nur, "
             "dass die Schleife gelaufen ist, nicht, dass das Modell etwas kann. Hier sind die Punktwolken gut "
             "getrennt, und beides ist fehlerfrei.",
  ops=["@", ".T", "Train-Test-Split"], signatur="X: (80, 2), y: (80,) -> w: (3,), fehlerquote",
  setup=lambda r: dict(zip(("X", "y"), blobs(r, n=80, std=0.9))), check=_check_err(0.1, ab=60),
  torch="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nX_tr, y_tr = X1[:60], y[:60]\n"
        "X_te, y_te = X1[60:], y[60:]\nw = torch.zeros(3)\nrho = 0.01\n\nfor epoche in range(50):\n"
        "    y_hat = (X_tr @ w > 0).float()\n    # alle Updates einer Epoche\n"
        "    w = w + rho * X_tr.T @ (y_tr - y_hat)\n\n"
        "y_te_hat = (X_te @ w > 0).float()\nfehlerquote = (y_te_hat != y_te).float().mean()\nprint(fehlerquote)",
  hinweiskette=True)

T(id="2.8", welt=W, titel="Iris: zwei Arten, eine Ebene?",
  quelle="Blatt 2, Aufgabe 4",
  lernziel="Ein Perzeptron auf echten Daten mit vier Merkmalen.",
  skript="Kapitel 2 „Neuron und Perzeptron“",
  aufgabe="Die ersten echten Daten: 100 Blüten mit je vier Merkmalen (Länge und Breite von Kelch- und "
          "Kronblatt) und zwei Arten, setosa (0) und versicolor (1). Lassen sie sich mit einer Ebene trennen?\n\n"
          "Im Editor steht dasselbe Training wie in 2.7, diesmal auf allen 100 Blüten. Es fehlt nur die Zahl "
          "der Gewichte.",
  vorlage="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\n\n# ein Gewicht je Spalte von X1\nw = torch.zeros(...)\n"
          "rho = 0.01\n\nfor epoche in range(100):\n    y_hat = (X1 @ w > 0).float()\n"
          "    w = w + rho * X1.T @ (y - y_hat)\n\ny_hat = (X1 @ w > 0).float()\n"
          "fehlerquote = (y_hat != y).float().mean()\n"
          "print(fehlerquote)",
  hinweise=["`X` hat vier Spalten; `X1` hat mit der Einserspalte eine mehr.",
            "`w = torch.zeros(5)`."],
  aufloesung="Fehlerquote 0: setosa und versicolor sind linear trennbar, im vierdimensionalen Raum der Merkmale "
             "liegt eine Ebene zwischen ihnen. Fehlerfrei ist das Perzeptron hier ab der achten Epoche.\n\n"
             "Der Code ist derselbe wie für die künstlichen Punktwolken, nur die Zahl der Gewichte ist "
             "gewachsen: vier Merkmale und der Bias. Mit der dritten Art, virginica, ginge es nicht mehr so "
             "glatt, denn versicolor und virginica überlappen.",
  ops=["zeros", "@", ".T"], signatur="X: (100, 4), y: (100,) -> w: (5,), fehlerquote",
  setup=lambda r: dict(zip(("X", "y"), iris_setosa_versicolor())), check=_check_err(0.0, n_gewichte=5),
  torch="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\n\n# ein Gewicht je Spalte von X1\nw = torch.zeros(5)\n"
        "rho = 0.01\n\nfor epoche in range(100):\n    y_hat = (X1 @ w > 0).float()\n"
        "    w = w + rho * X1.T @ (y - y_hat)\n\ny_hat = (X1 @ w > 0).float()\n"
          "fehlerquote = (y_hat != y).float().mean()\n"
        "print(fehlerquote)",
  hinweiskette=True)

T(id="2.9", welt=W, titel="Zwei Halbmonde",
  quelle="Blatt 4, Aufgabe 2",
  lernziel="Auf nicht linear trennbaren Daten stößt ein linearer Klassifikator an seine Grenze.",
  skript="Kapitel 2 „Neuron und Perzeptron“",
  aufgabe="In `X` liegen zwei ineinandergreifende Halbmonde, Labels 0 und 1. Trainiert wird wie in 2.7 auf den "
          "ersten 70 Punkten, gemessen auf den letzten 30. Wie gut kann eine Gerade das? Ergänzen Sie die "
          "Messung auf dem Testset.",
  vorlage="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nX_tr, y_tr = X1[:70], y[:70]\n"
          "X_te, y_te = X1[70:], y[70:]\nw = torch.zeros(3)\nrho = 0.01\n\nfor epoche in range(100):\n"
          "    y_hat = (X_tr @ w > 0).float()\n    w = w + rho * X_tr.T @ (y_tr - y_hat)\n\n"
          "# Anteil falscher Vorhersagen auf X_te\nfehlerquote = ...\nprint(fehlerquote)",
  hinweise=["Wie am Ende von 2.7: mit `X_te @ w > 0` vorhersagen, mit `y_te` vergleichen, den Mittelwert "
            "nehmen.",
            "`fehlerquote = ((X_te @ w > 0).float() != y_te).float().mean()`."],
  aufloesung="Rund 0,23: Fast jeder vierte Testpunkt liegt falsch, und auch auf den Trainingspunkten sind es "
             "noch 13 %. Keine Gerade trennt zwei ineinandergreifende Halbmonde, und mehr Epochen helfen nicht; "
             "die Schleife kommt nie zur Ruhe.\n\n"
             "Das ist dieselbe Grenze wie bei XOR, nur mit mehr Punkten. Darüber hinaus kommt erst ein Netz mit "
             "einer zweiten Schicht, und das braucht eine ableitbare Aktivierung statt der Stufe.",
  ops=["@", "mean"], signatur="X: (100, 2), y: (100,) -> w: (3,), fehlerquote",
  setup=lambda r: dict(zip(("X", "y"), make_moons(r, n=100, noise=0.1))), check=_check_err(0.3, ab=70),
  torch="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nX_tr, y_tr = X1[:70], y[:70]\n"
        "X_te, y_te = X1[70:], y[70:]\nw = torch.zeros(3)\nrho = 0.01\n\nfor epoche in range(100):\n"
        "    y_hat = (X_tr @ w > 0).float()\n    w = w + rho * X_tr.T @ (y_tr - y_hat)\n\n"
        "# Anteil falscher Vorhersagen auf X_te\nfehlerquote = ((X_te @ w > 0).float() != y_te).float().mean()\n"
        "print(fehlerquote)",
  hinweiskette=True)

T(id="2.10", welt=W, titel="AND und NAND von Hand",
  quelle="Skript Kap. 12 Übung",
  lernziel="Gewichte für AND selbst wählen; NAND entsteht durch Vorzeichenwechsel.",
  skript="Kapitel 12 „Netze von Hand bauen“, Übung 1 bis 2",
  aufgabe="Die vier Zeilen von `X` sind die Eingaben (0, 0), (0, 1), (1, 0) und (1, 1). Wählen Sie ein Gewicht "
          "`w` und einen Bias `b`, sodass das Perzeptron [X·w + b > 0] die AND-Tafel ausgibt: 1 nur bei "
          "(1, 1). Was passiert, wenn man danach alle Vorzeichen umdreht?",
  vorlage="w = torch.tensor([..., ...])\nb = ...\n\nand_out = (X @ w + b > 0).float()\n"
          "nand_out = (X @ (-w) - b > 0).float()\nprint(and_out, nand_out)",
  hinweise=["Beide Gewichte positiv. Der Bias muss so liegen, dass eine einzelne Eins unter der Schwelle "
            "bleibt und zwei Einsen darüber kommen.",
            "Zum Beispiel `w = torch.tensor([1.0, 1.0])` und `b = -1.5`."],
  aufloesung="Mit w = (1, 1) und einem Bias echt zwischen −2 und −1 schneidet die Gerade nur die Ecke (1, 1) ab. "
             "Dreht man alle Vorzeichen um, tauschen die beiden Seiten der Geraden die Plätze, und aus AND wird "
             "NAND: 0 nur bei (1, 1).\n\n"
             "Aus AND, NAND und OR lässt sich XOR zusammensetzen, das ein einzelnes Perzeptron nicht kann. "
             "Dafür braucht es zwei Schichten.",
  ops=["@", ">"], signatur="X: (4, 2) -> and_out, nand_out: (4,)",
  setup=lambda r: dict(X=np.array([[0., 0], [0, 1], [1, 0], [1, 1]])),
  ref=lambda d: dict(and_out=np.array([0., 0, 0, 1]), nand_out=np.array([1., 1, 1, 0])),
  torch="w = torch.tensor([1.0, 1.0])\nb = -1.5\n\nand_out = (X @ w + b > 0).float()\n"
        "nand_out = (X @ (-w) - b > 0).float()\nprint(and_out, nand_out)",
  hinweiskette=True)

T(id="2.11", welt=W, titel="Wo verläuft die Grenze?",
  quelle="Blatt 1 Aufgabe 10, Blatt 4 (Visualisierung)",
  lernziel="Ein Gitter als Batch klassifizieren und in Gitterform zurückbringen.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Orthogonalität“",
  aufgabe="Wie sieht die Entscheidungsgrenze eines Perzeptrons aus? Man schickt ein Gitter von Punkten hindurch "
          "und schaut, wo eine 1 herauskommt. Im Editor entsteht ein 5×5-Gitter über [−2, 2] × [−2, 2] als "
          "Batch von 25 Punkten, klassifiziert mit [3x + 4y − 5 > 0]. Bringen Sie das Ergebnis mit `reshape` "
          "zurück in die Gitterform.",
  vorlage="xs = torch.linspace(-2, 2, 5)\ngx, gy = torch.meshgrid(xs, xs, indexing=\"xy\")\n\n# 25 Punkte, Shape (25, 2)\n"
          "P = torch.stack([gx.flatten(), gy.flatten()], dim=1)\n\n"
          "w_g = torch.tensor([3.0, 4.0])\nklasse = (P @ w_g - 5 > 0).float()\n\n# wieder als 5×5-Gitter\nZ = ...\nprint(Z)",
  hinweise=["`klasse` hat den Shape (25,); das Gitter hat 5 Zeilen und 5 Spalten.",
            "`Z = klasse.reshape(5, 5)`."],
  aufloesung="In `Z` stehen fast überall Nullen und unten rechts eine Ecke aus Einsen, getrennt entlang der "
             "Geraden 3x + 4y = 5. Zeile i gehört zum i-ten y-Wert, Spalte j zum j-ten x-Wert.\n\n"
             "So entsteht jedes Bild einer Entscheidungsgrenze: das Gitter als Batch, der Batch durch das "
             "Modell, das Ergebnis zurück in Gitterform. Der Gewichtsvektor (3, 4) steht dabei senkrecht auf "
             "der Grenze und zeigt zu den Einsen.",
  ops=["linspace", "meshgrid", "reshape"], signatur="-> Z: (5, 5)",
  ref=lambda d: (lambda g: dict(Z=((3 * g[0] + 4 * g[1] - 5) > 0).astype(float)))(np.meshgrid(np.linspace(-2, 2, 5), np.linspace(-2, 2, 5))),
  torch="xs = torch.linspace(-2, 2, 5)\ngx, gy = torch.meshgrid(xs, xs, indexing=\"xy\")\n\n# 25 Punkte, Shape (25, 2)\n"
        "P = torch.stack([gx.flatten(), gy.flatten()], dim=1)\n\n"
        "w_g = torch.tensor([3.0, 4.0])\nklasse = (P @ w_g - 5 > 0).float()\n\n# wieder als 5×5-Gitter\n"
        "Z = klasse.reshape(5, 5)\nprint(Z)",
  hinweiskette=True)
