"""Welt 7 – Faltung, Pooling, CNNs (Kap. 21, VL-10-Notebook, assess faltung-cnn).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel, Daten und
Prüfung sind aus der früheren Fassung übernommen; die steht in der Git-Geschichte.
"""
import numpy as np

from . import T, gefordert

W = "7 Faltung & CNN"


def _xcorr2d(img, k):
    H, Wd = img.shape
    kh, kw = k.shape
    return np.array([[(img[i:i + kh, j:j + kw] * k).sum() for j in range(Wd - kw + 1)] for i in range(H - kh + 1)])


T(id="7.1", welt=W, titel="Faltung von Hand und mit conv1d",
  quelle="Skript Kap. 21 Übung 1",
  lernziel="Die Faltung ist (f∗g)(x) = Σ f(k)·g(x−k). Eine Faltungsschicht rechnet die Kreuzkorrelation,"
           " also musst du den Kernel spiegeln.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Übung 1",
  aufgabe="Die Faltung ist (f∗g)(x) = Σ f(k)·g(x − k), summiert über k = −1, 0, 1, mit dem Filter f = "
          "(½, 0, −½) und dem Signal g = (3, 1, 4, 1, 5). Was kommt bei x = 1, 2 und 3 heraus? Die "
          "erste Rechnung im Editor folgt der Definition.\n\n"
          "`conv1d` rechnet an jeder Stelle Σ kernel[j]·g[x + j], also ohne Spiegelung. Ergänzen Sie, "
          "in welcher Reihenfolge der Filter hineingeht, damit dasselbe herauskommt; `.flip(0)` dreht "
          "einen Vektor um.",
  vorlage="# nach der Definition, mit f(k) = f[k + 1]\nvon_hand = torch.stack([\n"
          "    sum(f[k + 1] * g[x - k] for k in (-1, 0, 1))\n    for x in (1, 2, 3)])\n\n"
          "# conv1d rechnet ohne Spiegelung\nF = torch.nn.functional\nkernel = ...\n"
          "aus = F.conv1d(g.reshape(1, 1, 5),\n"
          "               kernel.reshape(1, 1, 3))\nfaltung = aus.flatten()\n"
          "print(von_hand, faltung)",
  hinweise=["Die Definition läuft mit x − k rückwärts durch das Signal, `conv1d` mit x + j vorwärts. "
            "Einer der beiden muss umgedreht werden.",
            "`kernel = f.flip(0)`."],
  aufloesung="(0,5, 0, 0,5) auf beiden Wegen. Mit dem ungespiegelten Filter käme (−0,5, 0, −0,5) heraus, "
             "genau das umgekehrte Vorzeichen.\n\n"
             "Bibliotheken rechnen die Kreuzkorrelation ohne Spiegelung und nennen sie trotzdem "
             "Convolution. Für gelernte Filter ist das gleichgültig, das Netz lernt die gespiegelte "
             "Fassung mit. Wer einen Filter von Hand setzt und die Definition treffen will, muss ihn "
             "selbst spiegeln.",
  ops=["conv2d", "flip", "reshape"],
  signatur="von_hand: (3,), faltung: (3,) – (f∗g)(x) für x = 1, 2, 3",
  setup=lambda r: dict(g=np.array([3., 1, 4, 1, 5]), f=np.array([0.5, 0., -0.5])),
  ref=lambda d: dict(von_hand=np.array([0.5, 0, 0.5]), faltung=np.array([0.5, 0, 0.5])),
  torch="# nach der Definition, mit f(k) = f[k + 1]\nvon_hand = torch.stack([\n"
        "    sum(f[k + 1] * g[x - k] for k in (-1, 0, 1))\n    for x in (1, 2, 3)])\n\n"
        "# conv1d rechnet ohne Spiegelung\nF = torch.nn.functional\nkernel = f.flip(0)\n"
        "aus = F.conv1d(g.reshape(1, 1, 5),\n"
        "               kernel.reshape(1, 1, 3))\nfaltung = aus.flatten()\n"
        "print(von_hand, faltung)",
  hinweiskette=True)

T(id="7.2", welt=W, titel="Max- und Average-Pooling",
  quelle="Skript Kap. 21 Übung 2; VL-10-Notebook (1d Pooling)",
  lernziel="Max-Pooling nimmt je Block den größten Wert, Average-Pooling den Mittelwert. Was nicht mehr "
           "für einen vollen Block reicht, fällt weg.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Abschnitt „Pooling ≈ Binning“",
  aufgabe="Max-Pooling mit der Poolgröße 2 nimmt aus jedem Block von zwei Werten den größten. Was "
          "kommt für g = (3, 1, 4, 1, 5) heraus, und was passiert mit dem fünften Wert?\n\n"
          "Ergänzen Sie dazu Average-Pooling mit der Poolgröße 3 auf die 12 Werte in `s`; die "
          "Funktion heißt `F.avg_pool1d`.",
  vorlage="F = torch.nn.functional\n"
          "# Pooling will drei Achsen: (Batch, Kanal, Länge)\n"
          "g = torch.tensor([3.0, 1.0, 4.0, 1.0, 5.0])\nG = g.reshape(1, 1, 5)\n"
          "S = s.reshape(1, 1, 12)\n\nmaxpool = F.max_pool1d(G, 2).flatten()\n"
          "# Average-Pooling mit der Poolgröße 3\navgpool = ...\nprint(maxpool)\nprint(s.reshape(4, 3))\n"
          "print(avgpool)",
  hinweise=["Wie bei `F.max_pool1d`: die Eingabe mit drei Achsen, die Poolgröße, und `.flatten()` macht "
            "wieder einen Vektor daraus.",
            "`avgpool = F.avg_pool1d(S, 3).flatten()`."],
  aufloesung="(3, 4): die Blöcke (3, 1) und (4, 1). Die 5 fällt weg, weil sie keinen vollen Block mehr "
             "füllt. Bei `s` sind es vier Blöcke zu je drei Werten, und `avgpool` ist der Mittelwert "
             "jeder Zeile von `s.reshape(4, 3)`.\n\n"
             "Pooling ist Dimensionsreduktion ohne einen einzigen Parameter; das Skript nennt es "
             "Binning. Max-Pooling macht das Netz außerdem ein Stück translationsinvariant: Wo im Block "
             "das Maximum lag, ist gleichgültig.",
  ops=["max_pool2d", "avg_pool2d"],
  signatur="g: (5,) -> maxpool: (2,); s: (12,) -> avgpool: (4,)",
  setup=lambda r: dict(s=r.normal(size=12)),
  ref=lambda d: dict(maxpool=np.array([3., 4.]), avgpool=d["s"].reshape(4, 3).mean(1)),
  torch="F = torch.nn.functional\n"
        "# Pooling will drei Achsen: (Batch, Kanal, Länge)\n"
        "g = torch.tensor([3.0, 1.0, 4.0, 1.0, 5.0])\nG = g.reshape(1, 1, 5)\n"
        "S = s.reshape(1, 1, 12)\n\nmaxpool = F.max_pool1d(G, 2).flatten()\n"
        "# Average-Pooling mit der Poolgröße 3\navgpool = F.avg_pool1d(S, 3).flatten()\n"
        "print(maxpool)\nprint(s.reshape(4, 3))\n"
        "print(avgpool)",
  hinweiskette=True)

T(id="7.3", welt=W, titel="Welcher Shape kommt aus einem kleinen CNN?",
  quelle="Skript Kap. 21 Übung 3",
  lernziel="28×28 → Conv5 → Pool2 → Conv5 → Pool2 ergibt je Bild (16, 4, 4). Nach dem Flatten sind das "
           "256 Werte.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Übung 3",
  aufgabe="Ein Bild mit 28×28 Pixeln geht durch zwei Blöcke aus Faltung (Kernel 5, ohne Padding, 16 "
          "Kanäle) und Max-Pooling (Größe 2). Welche Seitenlänge bleibt am Ende, und wie viele Werte "
          "kommen nach dem Flatten in der ersten linearen Schicht an? Rechnen Sie es vorher aus.\n\n"
          "Ergänzen Sie den zweiten Block.",
  vorlage="c1 = torch.nn.Conv2d(1, 16, kernel_size=5)\n"
          "c2 = torch.nn.Conv2d(16, 16, kernel_size=5)\npool = torch.nn.MaxPool2d(2)\n"
          "x = torch.zeros(1, 1, 28, 28)\n\n"
          "# zwei Blöcke: erst Faltung, dann Pooling\nh = pool(c1(x))\nh = ...\nshape = tuple(h.shape)\n\n"
          "# Werte je Bild nach dem Flatten\n"
          "n_flat = torch.nn.Flatten()(h).shape[1]\n"
          "print(shape, n_flat)",
  hinweise=["Der zweite Block ist wie der erste, nur mit `c2` statt `c1`, und er bekommt `h`.",
            "`h = pool(c2(h))`."],
  aufloesung="(1, 16, 4, 4) und 256: 28 → 24 → 12 → 8 → 4. Jede Faltung ohne Padding schrumpft die Seite "
             "um k − 1 = 4, jedes Pooling halbiert sie, und die Kanalzahl bestimmt allein die Faltung.\n\n"
             "Diese Zahl muss man ausrechnen, bevor man die erste lineare Schicht hinschreibt; das "
             "Skript nennt sie den häufigsten Shape-Fehler beim Bau eines CNN. Mit Kernel 3 statt 5 "
             "wären es 16·5·5 = 400.",
  ops=["nn.Conv2d", "max_pool2d", "flatten", "shape"],
  signatur="shape: Shape-Tupel nach der zweiten Pooling-Schicht, n_flat: int",
  ref=lambda d: dict(shape=(1, 16, 4, 4), n_flat=256),
  torch="c1 = torch.nn.Conv2d(1, 16, kernel_size=5)\n"
        "c2 = torch.nn.Conv2d(16, 16, kernel_size=5)\npool = torch.nn.MaxPool2d(2)\n"
        "x = torch.zeros(1, 1, 28, 28)\n\n"
        "# zwei Blöcke: erst Faltung, dann Pooling\nh = pool(c1(x))\nh = pool(c2(h))\n"
        "shape = tuple(h.shape)\n\n# Werte je Bild nach dem Flatten\n"
        "n_flat = torch.nn.Flatten()(h).shape[1]\n"
        "print(shape, n_flat)",
  hinweiskette=True)

T(id="7.4", welt=W, titel="Die Ausgabegröße einer Faltung",
  quelle="Kap. 21 (Tipp zur Übung 3); assess faltung-cnn",
  lernziel="Du schreibst ⌊(n + 2p − k)/s⌋ + 1 als Funktion und prüfst die Formel an den Shapes echter "
           "Faltungsschichten.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Abschnitt „Ausgabegröße einer "
         "Faltungsschicht“",
  aufgabe="Die Ausgabegröße einer Faltung ist ⌊(n + 2p − k)/s⌋ + 1, mit der Seitenlänge n, dem Kernel "
          "k, dem Padding p und dem Stride s. Was ergibt sie für die vier Fälle (n, k, p, s) im "
          "Editor? Einer lässt die Größe unverändert: welcher?\n\n"
          "Ergänzen Sie die Formel. Darunter werden dieselben Größen an echten Schichten abgelesen, "
          "und beide Listen müssen übereinstimmen.",
  vorlage="def ausgabe(n, k, p=0, s=1):\n"
          "    # ⌊(n + 2p − k)/s⌋ + 1 als ganze Zahl\n    return ...\n\n"
          "faelle = [(32, 3, 0, 1), (32, 3, 1, 2),\n"
          "          (32, 3, 1, 1), (32, 5, 2, 4)]\nformel = [ausgabe(*f) for f in faelle]\n\n"
          "# dieselben Größen an echten Schichten\necht = []\nfor n, k, p, s in faelle:\n"
          "    conv = torch.nn.Conv2d(1, 1, k,\n"
          "                           stride=s, padding=p)\n    bild = torch.zeros(1, 1, n, n)\n"
          "    echt.append(conv(bild).shape[-1])\nprint(formel)\n"
          "print(echt)",
  hinweise=["In Python rundet die ganzzahlige Division `//` ab; mit `/` bekämen Sie eine Kommazahl.",
            "`return (n + 2 * p - k) // s + 1`."],
  aufloesung="30, 16, 32 und 8, mit der Formel wie an den echten Schichten. Der dritte Fall bleibt bei "
             "32: Mit p = (k − 1)/2 und Stride 1 gleicht das Padding den Rand aus; das heißt „same“.\n\n"
             "Ohne Padding schrumpft das Bild um k − 1. Ein Stride über 1 verkleinert schon in der "
             "Faltung, und dort zählt die Abrundung: (32 + 2 − 3)/2 = 15,5 wird 15, plus 1 ergibt 16. "
             "Pooling folgt derselben Formel.",
  ops=["nn.Conv2d(stride, padding)", "shape"],
  signatur="ausgabe(n, k, p, s) -> int; geprüft werden formel: vier Zahlen aus der Formel und echt: dieselben vier aus echten Conv-Shapes",
  ref=lambda d: dict(formel=[30, 16, 32, 8], echt=[30, 16, 32, 8]),
  torch="def ausgabe(n, k, p=0, s=1):\n"
        "    # ⌊(n + 2p − k)/s⌋ + 1 als ganze Zahl\n    return (n + 2 * p - k) // s + 1\n\n"
        "faelle = [(32, 3, 0, 1), (32, 3, 1, 2),\n"
        "          (32, 3, 1, 1), (32, 5, 2, 4)]\nformel = [ausgabe(*f) for f in faelle]\n\n"
        "# dieselben Größen an echten Schichten\necht = []\nfor n, k, p, s in faelle:\n"
        "    conv = torch.nn.Conv2d(1, 1, k,\n"
        "                           stride=s, padding=p)\n    bild = torch.zeros(1, 1, n, n)\n"
        "    echt.append(conv(bild).shape[-1])\nprint(formel)\n"
        "print(echt)",
  hinweiskette=True)

T(id="7.5", welt=W, titel="Eine Zeitreihe mit einem Gauß-Kernel glätten",
  quelle="VL-10-Notebook (gaussian_1d, conv1d auf dem ASML-Kurs)",
  lernziel="Ein normierter Gauß-Kernel glättet die Reihe. Die Summe seiner Gewichte ist 1.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Abschnitt „Beispiel: "
         "ASML-Aktienkurs“",
  aufgabe="Ein Gauß-Kernel mit sieben Werten und σ = 1,5 soll die Zeitreihe in `signal` glätten. Die "
          "sieben Gaußwerte exp(−t²/(2σ²)) für t = −3 bis 3 ergeben zusammen nicht 1. Was geschähe "
          "mit dem Signal, wenn man sie so ließe?\n\n"
          "Ergänzen Sie die Normierung: die Werte geteilt durch ihre Summe.",
  vorlage="def gaussian_1d(kernel_size, sigma):\n"
          "    t = torch.arange(kernel_size).float()\n    t = t - kernel_size // 2\n"
          "    k = torch.exp(-t ** 2 / (2 * sigma ** 2))\n"
          "    # normieren: zusammen ergeben sie 1\n    return ...\n\nkernel = gaussian_1d(7, 1.5)\n\n"
          "F = torch.nn.functional\neingabe = signal.reshape(1, 1, -1)\n"
          "aus = F.conv1d(eingabe, kernel.reshape(1, 1, 7))\ngeglaettet = aus.flatten()\n"
          "print(kernel.sum(), len(geglaettet))",
  hinweise=["Die Summe eines Tensors ist `k.sum()`.",
            "`return k / k.sum()`."],
  aufloesung="Ohne Normierung ergeben die Gewichte zusammen etwa 3,69, und das ganze Signal würde mit "
             "diesem Faktor gestreckt. Normiert ist der Kernel ein gewichteter gleitender Mittelwert: "
             "Ein Signal, das überall 1 ist, bleibt 1.\n\n"
             "`geglaettet` hat 34 Einträge, 40 − 7 + 1, weil der Kernel ohne Padding nur an so vielen "
             "Stellen ganz ins Signal passt. Spiegeln muss man hier nichts (7.1), der Kernel ist "
             "symmetrisch. Je breiter er ist, desto glatter das Ergebnis; das Skript vergleicht so vier "
             "Filter am ASML-Aktienkurs.",
  ops=["arange", "exp", "conv2d"],
  signatur="signal: (40,) -> kernel: (7,) mit Summe 1, geglaettet: (34,)",
  setup=lambda r: dict(signal=np.cumsum(r.normal(size=40))),
  ref=lambda d: (lambda k: dict(kernel=k, geglaettet=np.convolve(d["signal"], k, mode="valid")))(
      (lambda x: np.exp(-x ** 2 / (2 * 1.5 ** 2)) / np.exp(-x ** 2 / (2 * 1.5 ** 2)).sum())(np.arange(7) - 3.0)),
  torch="def gaussian_1d(kernel_size, sigma):\n"
        "    t = torch.arange(kernel_size).float()\n    t = t - kernel_size // 2\n"
        "    k = torch.exp(-t ** 2 / (2 * sigma ** 2))\n"
        "    # normieren: zusammen ergeben sie 1\n    return k / k.sum()\n\n"
        "kernel = gaussian_1d(7, 1.5)\n\nF = torch.nn.functional\neingabe = signal.reshape(1, 1, -1)\n"
        "aus = F.conv1d(eingabe, kernel.reshape(1, 1, 7))\ngeglaettet = aus.flatten()\n"
        "print(kernel.sum(), len(geglaettet))",
  hinweiskette=True)

T(id="7.6", welt=W, titel="Wo findet ein Kantenfilter die Kante?",
  quelle="VL-10-Notebook (2d CNNs, pallino.jpg); Kap. 21 (Blur/Edges)",
  lernziel="Du setzt den Sobel-Kernel als Gewichte ein. Damit wird eine vertikale Kante sichtbar.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Abschnitt „Zweidimensionale "
         "Faltung“",
  aufgabe="Das 8×8-Bild in `bild` ist links dunkel (um 0) und rechts hell (um 1). Der Sobel-Kernel "
          "hat links negative und rechts positive Gewichte. Wo im Ergebnis erwarten Sie große Werte, "
          "und wie groß?\n\n"
          "`F.conv2d` braucht Bild und Kernel mit vier Achsen. Ergänzen Sie die beiden Shapes.",
  vorlage="sobel = torch.tensor([[-1.0, 0.0, 1.0],\n"
          "                      [-2.0, 0.0, 2.0],\n"
          "                      [-1.0, 0.0, 1.0]])\nF = torch.nn.functional\n\n"
          "# vier Achsen: (Batch, Kanal, Höhe, Breite)\nergebnis = F.conv2d(bild.reshape(...),\n"
          "                    sobel.reshape(...))\n\n# ohne Batch- und Kanalachse\n"
          "kanten = ergebnis[0, 0]\n"
          "print(kanten)",
  hinweise=["Ein Bild, ein Kanal, 8×8 Pixel. Der Kernel folgt demselben Schema mit 3×3.",
            "`bild.reshape(1, 1, 8, 8)` und `sobel.reshape(1, 1, 3, 3)`."],
  aufloesung="Große Werte um 4 stehen in den beiden mittleren Spalten, wo das 3×3-Fenster über dem "
             "Sprung liegt: 1 + 2 + 1. Überall sonst ist das Ergebnis fast 0, denn die neun Gewichte "
             "ergeben zusammen 0 und heben eine gleichmäßige Fläche auf.\n\n"
             "Ein Kantenfilter ist eine 3×3-Matrix, nichts weiter, und eine Faltungsschicht darf man mit "
             "von Hand gesetzten Gewichten als Bildfilter benutzen. Ein trainiertes CNN findet in seiner "
             "ersten Schicht von selbst Filter, die so aussehen.",
  ops=["conv2d", "reshape"],
  signatur="bild: (8, 8) -> kanten: (6, 6)",
  setup=lambda r: dict(bild=np.c_[np.zeros((8, 4)), np.ones((8, 4))] + 0.05 * r.normal(size=(8, 8))),
  ref=lambda d: dict(kanten=_xcorr2d(d["bild"], np.array([[-1., 0, 1], [-2, 0, 2], [-1, 0, 1]]))),
  torch="sobel = torch.tensor([[-1.0, 0.0, 1.0],\n"
        "                      [-2.0, 0.0, 2.0],\n"
        "                      [-1.0, 0.0, 1.0]])\nF = torch.nn.functional\n\n"
        "# vier Achsen: (Batch, Kanal, Höhe, Breite)\n"
        "ergebnis = F.conv2d(bild.reshape(1, 1, 8, 8),\n"
        "                    sobel.reshape(1, 1, 3, 3))\n\n# ohne Batch- und Kanalachse\n"
        "kanten = ergebnis[0, 0]\n"
        "print(kanten)",
  hinweiskette=True)


# conv.weight, conv.bias, lin.weight, lin.bias des Netzes aus 7.7
_CNN_FORMEN = sorted([(4, 1, 3, 3), (4,), (3, 36), (3,)])


def _check_cnn(ns, d):
    from . import to_np
    # Die Formen werden vor der Schleife geprüft: vorher bestand `paare = {}`, weil eine Schleife über
    # ein leeres Dict nichts behauptet (Grader-Durchgang 001).
    gefordert(ns, "paare", "loss")
    paare = ns["paare"]
    if not isinstance(paare, dict) or not paare:
        raise AssertionError("`paare` ist leer – erwartet werden alle vier Parameter des Netzes mit ihren Gradienten")
    formen = sorted(tuple(p.shape) for p, _ in paare.values())
    if formen != _CNN_FORMEN:
        raise AssertionError(
            f"`paare` enthält {len(paare)} Parameter mit den Formen {formen}. Erwartet sind Gewicht und Bias "
            f"beider Schichten, also {_CNN_FORMEN}. Gleiche Namen überschreiben sich im Dict.")
    for name, (p, g) in paare.items():
        assert g is not None, f"{name}: kein Gradient"
        assert tuple(to_np(g).shape) == tuple(p.shape), f"{name}: grad-Shape {to_np(g).shape} ≠ {tuple(p.shape)}"
        if np.abs(to_np(g)).sum() == 0:
            raise AssertionError(f"{name}: der Gradient ist überall 0 – ist der Tensor vom Graphen getrennt?")
    verlust = float(to_np(ns["loss"]))
    assert np.isfinite(verlust) and verlust > 0, f"loss = {verlust}, erwartet eine positive endliche Zahl"


T(id="7.7", welt=W, titel="Ein kleines CNN vorwärts und rückwärts",
  quelle="Kap. 21 (MNIST-CNN); assess faltung-cnn (Conv, MaxPool, Flatten)",
  lernziel="Der Weg ist Conv → ReLU → Pool → Flatten → Linear. Danach hat jeder Parameter einen Gradienten.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Abschnitt „CNNs“",
  aufgabe="Ein kleines CNN: Faltung mit 4 Filtern und Kernel 3, ReLU, Max-Pooling mit Größe 2, "
          "Flatten und eine lineare Schicht auf 3 Klassen. In `X` stehen vier Bilder mit 8×8 Pixeln, "
          "in `y` ihre Klassen. Wie viele Eingänge braucht die lineare Schicht?\n\n"
          "Ergänzen Sie die Zahl. Danach muss jeder der vier Parameter in `paare` einen Gradienten "
          "haben.",
  vorlage="conv = torch.nn.Conv2d(1, 4, 3)\n"
          "# Eingänge: Werte je Bild nach dem Flatten\nlin = torch.nn.Linear(..., 3)\n\n"
          "h = torch.nn.MaxPool2d(2)(torch.relu(conv(X)))\nlogits = lin(torch.nn.Flatten()(h))\n"
          "loss = torch.nn.CrossEntropyLoss()(logits, y)\nloss.backward()\n\n"
          "# jeder Parameter mit seinem Gradienten\npaare = {}\n"
          "for teil, modul in ((\"conv\", conv), (\"lin\", lin)):\n"
          "    for name, p in modul.named_parameters():\n"
          "        paare[f\"{teil}.{name}\"] = (p, p.grad)\nfor name, (p, gr) in paare.items():\n"
          "    print(name, tuple(p.shape), gr is not None)",
  hinweise=["8×8 mit Kernel 3 ohne Padding ergibt 6×6, das Pooling macht daraus 3×3, und das in 4 "
            "Kanälen.",
            "`torch.nn.Linear(4 * 3 * 3, 3)`, also 36 Eingänge."],
  aufloesung="36 Eingänge: 4 Kanäle mal 3×3. Danach hat jeder der vier Parameter einen Gradienten in "
             "seinem eigenen Shape, und das ist die Probe, dass der Graph durch Faltung und Pooling "
             "zurückläuft. Conv → ReLU → Pool → Flatten → Linear ist die Standardarchitektur für Bilder.\n"
             "\n"
             "Fehlte ein Gradient, wäre ein Tensor vom Graphen abgeschnitten, und das Training fasste "
             "diesen Teil des Netzes nie an. Die Schlüssel in `paare` tragen den Namen der Schicht, weil "
             "beide Schichten ihre Parameter `weight` und `bias` nennen und sich sonst überschreiben "
             "würden.",
  ops=["nn.Conv2d", "max_pool2d", "nn.Linear", "nn.CrossEntropyLoss", "backward"],
  signatur="X: (4, 1, 8, 8), y: (4,) -> logits (4, 3); geprüft werden paare: Abbildung Name -> (Parameter, Gradient) und loss: ()",
  setup=lambda r: dict(X=r.normal(size=(4, 1, 8, 8)), y=np.array([0, 1, 2, 1])),
  check=_check_cnn,
  torch="conv = torch.nn.Conv2d(1, 4, 3)\n"
        "# Eingänge: Werte je Bild nach dem Flatten\nlin = torch.nn.Linear(4 * 3 * 3, 3)\n\n"
        "h = torch.nn.MaxPool2d(2)(torch.relu(conv(X)))\nlogits = lin(torch.nn.Flatten()(h))\n"
        "loss = torch.nn.CrossEntropyLoss()(logits, y)\nloss.backward()\n\n"
        "# jeder Parameter mit seinem Gradienten\npaare = {}\n"
        "for teil, modul in ((\"conv\", conv), (\"lin\", lin)):\n"
        "    for name, p in modul.named_parameters():\n"
        "        paare[f\"{teil}.{name}\"] = (p, p.grad)\nfor name, (p, gr) in paare.items():\n"
        "    print(name, tuple(p.shape), gr is not None)",
  hinweiskette=True)

T(id="7.8", welt=W, titel="Faltung gegen voll verbundene Schicht",
  quelle="Kap. 21 (geteilte Gewichte); assess faltung-cnn",
  lernziel="`torch.nn.Conv2d(3, 16, 3)` hat 3·16·9 + 16 = 448 Parameter. Dieselbe Abbildung dicht "
           "gerechnet kostet Millionen.",
  skript="Kapitel 21 „Faltung und Convolutional Neural Networks“, Abschnitt „2-dimensionale Faltung "
         "in PyTorch“",
  aufgabe="Die Faltung `torch.nn.Conv2d(3, 16, 3)` macht aus einem 32×32-Bild mit drei Kanälen 16 "
          "Kanäle mit 30×30 Werten. Wie viele Parameter hat sie, und wie viele hätte eine voll "
          "verbundene Schicht mit denselben Ein- und Ausgängen?\n\n"
          "Ergänzen Sie die Zahl für die dichte Schicht. Rechnen Sie sie nur aus: Angelegt wäre die "
          "Schicht für den Browser zu groß.",
  vorlage="conv = torch.nn.Conv2d(3, 16, 3)\n"
          "n_conv = sum(p.numel() for p in conv.parameters())\n\n"
          "n_ein, n_aus = 3 * 32 * 32, 16 * 30 * 30\n"
          "# ein Gewicht je Paar, ein Bias je Ausgang\nn_dicht = ...\n"
          "print(n_conv, n_dicht, n_dicht // n_conv)",
  hinweise=["Jeder Ausgang hängt an jedem Eingang, das sind n_ein·n_aus Gewichte.",
            "`n_dicht = n_ein * n_aus + n_aus`."],
  aufloesung="448 gegen 44 251 200, ein Faktor von fast 100 000. Die Faltung hat 16 Filter mit je 3·3·3 "
             "Gewichten und einem Bias.\n\n"
             "Sie kann nicht mehr als eine lineare Schicht, sie ist selbst eine, nur mit vielen Nullen "
             "und wiederholten Einträgen. Aber sie kann mit viel weniger Parametern das Richtige, wenn "
             "die Daten lokale und verschiebungsinvariante Struktur haben, wie Bilder.",
  ops=["nn.Conv2d", "parameters"],
  signatur="n_conv: int, n_dicht: int",
  ref=lambda d: dict(n_conv=448, n_dicht=3 * 32 * 32 * 16 * 30 * 30 + 16 * 30 * 30),
  torch="conv = torch.nn.Conv2d(3, 16, 3)\n"
        "n_conv = sum(p.numel() for p in conv.parameters())\n\n"
        "n_ein, n_aus = 3 * 32 * 32, 16 * 30 * 30\n"
        "# ein Gewicht je Paar, ein Bias je Ausgang\nn_dicht = n_ein * n_aus + n_aus\n"
        "print(n_conv, n_dicht, n_dicht // n_conv)",
  hinweiskette=True)
