"""Welt 5 – Aktivierungsfunktionen, Netze von Hand, universelle Approximation (Kap. 11/12/13, nn-by-hand-Notebook).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel und Prüfung sind
aus der früheren Fassung übernommen; die steht in der Git-Geschichte. Die Prüfungen rufen die
Funktionen weiter an eigenen Stellen auf (Entscheidung 3 unten).
"""
import numpy as np

from . import _zwei_zahlen, T, ruft, wie_erwartet

W = "5 Aktivierungen & Netze von Hand"


def _sig(x):
    return 1 / (1 + np.exp(-x))


# Entscheidung 3 aus dem Grader-Durchgang 001 (13.11.2026): In Welt 5 ist das Bauen das Lernziel, also
# definieren Studierende eine Funktion, und der Grader wertet sie an eigenen Stellen aus. Vorher
# standen hier feste Vektoren, die man abschreiben konnte -- und zwei Aufgaben prüften ihr eigenes
# Lernziel nicht: 5.4 ließ `Q = x**2` durch, 5.7 sah die Steigung rechts der Knicke nie.

_AKT_X = (np.array([-3., -1, -0.25, 0, 0.25, 1, 3, 7, -7]), np.array([-2., -0.5, 0.5, 2, 4]))
_AKT_RUF = "ruft die vier Funktionen an eigenen Stellen auf"


def _check_aktivierungen(ns, d):
    for x in _AKT_X:
        wo = f"an {len(x)} anderen Stellen"
        wie_erwartet(ruft(ns, "relu", _AKT_RUF, x), np.maximum(x, 0), "relu", wo, eingabe=x)
        wie_erwartet(ruft(ns, "tanh", _AKT_RUF, x), np.tanh(x), "tanh", wo, eingabe=x)
        wie_erwartet(ruft(ns, "silu", _AKT_RUF, x), x * _sig(x), "silu", wo, eingabe=x)
        wie_erwartet(ruft(ns, "leaky", _AKT_RUF, x), np.where(x > 0, x, 0.01 * x), "leaky", wo, eingabe=x)


T(id="5.1", welt=W, titel="Was machen Aktivierungsfunktionen mit −2?",
  quelle="Kap. 11; assess aktivierungsfunktionen",
  lernziel="Du baust ReLU, Tanh, SiLU und Leaky ReLU als Funktionen aus Grundoperationen. Der Grader wertet sie an "
                    "eigenen Stellen aus.",
  skript="Kapitel 11 „Aktivierungsfunktionen“",
  aufgabe="ReLU, tanh, SiLU und Leaky ReLU unterscheiden sich vor allem bei negativen Eingaben. Was "
          "machen die vier aus −2?\n\n"
          "ReLU und tanh stehen im Editor schon da. Ergänzen Sie SiLU(x) = x·σ(x) und Leaky ReLU, die "
          "für x ≤ 0 den Wert 0,01·x liefert. Geprüft werden die Funktionen auch an anderen Stellen "
          "als im Editor.",
  vorlage="def relu(x):\n"
          "    return torch.maximum(x, torch.tensor(0.0))\n\ndef tanh(x):\n    e = torch.exp(2 * x)\n"
          "    return (e - 1) / (e + 1)\n\n# SiLU(x) = x·σ(x)\ndef silu(x):\n    return ...\n\n"
          "# Leaky ReLU: x für x > 0, sonst 0.01·x\ndef leaky(x):\n"
          "    return torch.where(x > 0, x, ...)\n\nx = torch.tensor([-2.0, 0.0, 2.0])\n"
          "for f in (relu, tanh, silu, leaky):\n"
          "    print(f(x))",
  hinweise=["σ ist `torch.sigmoid`. `torch.where(bedingung, a, b)` nimmt a, wo die Bedingung gilt, "
            "sonst b.",
            "`return x * torch.sigmoid(x)` für SiLU, und bei Leaky ReLU steht `0.01 * x` an der Stelle "
            "von `...`."],
  aufloesung="Aus −2 macht ReLU eine 0, Leaky ReLU −0,02, SiLU −0,24 und tanh −0,96.\n\n"
             "Genau dort entscheidet sich, ob ein Neuron noch lernt: ReLU hat links von 0 die Ableitung "
             "0, ein Neuron mit immer negativer Eingabe bekommt keinen Gradienten mehr (4.13). Leaky "
             "ReLU und SiLU sind die zwei Antworten darauf, ein kleiner Knick oder eine glatte Delle "
             "unter der Achse.\n\n"
             "Die selbst gebaute tanh hat einen Haken: Bei x = 400 liefert sie `nan`, weil e⁸⁰⁰ "
             "überläuft; `torch.tanh` liefert dort 1. Darum nimmt man im Ernstfall die eingebauten "
             "Funktionen.",
  ops=["maximum", "exp", "where"],
  signatur="relu(x), tanh(x), silu(x), leaky(x): je (n,) -> (n,); der Grader wertet sie an eigenen Stellen aus",
  check=_check_aktivierungen,
  torch="def relu(x):\n"
        "    return torch.maximum(x, torch.tensor(0.0))\n\ndef tanh(x):\n    e = torch.exp(2 * x)\n"
        "    return (e - 1) / (e + 1)\n\n# SiLU(x) = x·σ(x)\ndef silu(x):\n"
        "    return x * torch.sigmoid(x)\n\n"
        "# Leaky ReLU: x für x > 0, sonst 0.01·x\ndef leaky(x):\n"
        "    return torch.where(x > 0, x, 0.01 * x)\n\nx = torch.tensor([-2.0, 0.0, 2.0])\n"
        "for f in (relu, tanh, silu, leaky):\n"
        "    print(f(x))",
  hinweiskette=True)

_BETRAG_X = (np.array([-2.5, -1., -0.1, 0., 0.1, 1., 2.5]), np.array([3., -4., 0.5, -0.25]))


def _check_betrag(ns, d):
    for x in _BETRAG_X:
        wie_erwartet(ruft(ns, "betrag", "ruft `betrag(x)` an eigenen Stellen auf", x), np.abs(x),
                     "betrag", f"an {len(x)} anderen Stellen", eingabe=x)


T(id="5.2", welt=W, titel="Der Betrag aus zwei ReLUs",
  quelle="nn-by-hand-Notebook; Kap. 12",
  lernziel="Es gilt |x| = ReLU(x) + ReLU(−x).",
  skript="Kapitel 12 „Netze von Hand bauen“, Abschnitt „Arithmetik“",
  aufgabe="Ein einzelnes ReLU-Neuron ist auf einer Seite null und steigt nur auf der anderen. Das V "
          "des Betrags |x| bekommt es nie hin. Geht es mit zwei ReLUs und einer Summe?\n\n"
          "Ergänzen Sie die zweite ReLU, ohne `abs`. Geprüft wird die Funktion auch an anderen "
          "Stellen als im Editor.",
  vorlage="def betrag(x):\n    # zwei ReLUs, ohne abs\n    return torch.relu(x) + ...\n\n"
          "x = torch.tensor([-2.0, -0.5, 0.0, 1.5])\n"
          "print(betrag(x))",
  hinweise=["ReLU(x) trägt die rechte Hälfte des V. Die linke bekommt man, wenn man x vorher spiegelt.",
            "`torch.relu(-x)`. Das Minus gehört in die Klammer: `-torch.relu(x)` klappt die rechte "
            "Hälfte nach unten."],
  aufloesung="|x| = ReLU(x) + ReLU(−x): zwei Neuronen mit den Gewichten +1 und −1, darüber eines, das "
             "beide mit dem Gewicht 1 addiert. Zwei Neuronen können, was eines nicht kann.\n\n"
             "Im Skript halbiert dieser Baustein das x²-Netz aus 5.4: Mit |x| davor reicht die "
             "Interpolation auf [0, 3], also drei ReLUs statt sechs. Dafür wird das Netz eine Schicht "
             "tiefer. Weniger Breite gegen mehr Tiefe, dieser Tausch kommt wieder.",
  ops=["relu"],
  signatur="betrag(x): (n,) -> (n,); der Grader ruft die Funktion mit eigenen Vektoren auf",
  check=_check_betrag,
  torch="def betrag(x):\n    # zwei ReLUs, ohne abs\n"
        "    return torch.relu(x) + torch.relu(-x)\n\n"
        "x = torch.tensor([-2.0, -0.5, 0.0, 1.5])\n"
        "print(betrag(x))",
  hinweiskette=True)

# Die vier Ecken in einer Reihenfolge, die nicht die der Wahrheitstafel ist, und dieselben Ecken
# 0.05 nach innen gerückt: ein hingeschriebener Vektor passt auf beides nicht, ein Netz mit Rand schon.
# Die Reihenfolge ist bewusst nicht die der Wahrheitstafel: das erwartete Ergebnis ist (1, 0, 0, 1),
# nicht die (0, 1, 1, 0), die in jedem Skript steht.
_XOR_ECKEN = np.array([[0., 1.], [1., 1.], [0., 0.], [1., 0.]])
_XOR_NAH = np.array([[0.05, 0.95], [0.95, 0.95], [0.05, 0.05], [0.95, 0.05]])
_XOR_SOLL = np.array([1., 0., 0., 1.])


def _check_xor(ns, d):
    ruf = "ruft `xor_netz(X)` mit eigenen Punkten auf"
    wie_erwartet(ruft(ns, "xor_netz", ruf, _XOR_ECKEN), _XOR_SOLL, "xor_netz",
                 "an den vier Ecken, in anderer Reihenfolge als in der Wahrheitstafel", eingabe=_XOR_ECKEN)
    wie_erwartet(ruft(ns, "xor_netz", ruf, _XOR_NAH), _XOR_SOLL, "xor_netz",
                 "an Punkten 0,05 neben den Ecken, die jedes Netz mit Spielraum richtig trennt", eingabe=_XOR_NAH)


T(id="5.3", welt=W, titel="XOR mit zwei Schichten",
  quelle="Kap. 12 (XOR); Kap. 7 Playground-Bilder",
  lernziel="Die versteckte Schicht rechnet OR und NAND. Die Ausgabeschicht rechnet AND.",
  skript="Kapitel 12 „Netze von Hand bauen“, Abschnitt „Weiter so? XOR“",
  aufgabe="Ein einzelnes Neuron schafft XOR nicht: Seine Entscheidungsgrenze ist eine Gerade, und die "
          "beiden Klassen liegen über Kreuz. Mit zwei Schichten geht es, denn XOR(x₁, x₂) = "
          "AND(OR(x₁, x₂), NAND(x₁, x₂)).\n\n"
          "Im Editor steht ein Netz aus Schwellenneuronen, [w·x + b > 0]. Die versteckte Schicht "
          "rechnet OR und NAND, die Ausgabe das AND der beiden. Welche zwei Schwellen fehlen? Geprüft "
          "wird an den vier Ecken und an Punkten 0,05 daneben.",
  vorlage="def xor_netz(X):\n    # Spalte 0: OR, Spalte 1: NAND\n"
          "    W1 = torch.tensor([[1.0, -1.0], [1.0, -1.0]])\n    b1 = torch.tensor([-0.5, ...])\n"
          "    H = (X @ W1 + b1 > 0).float()\n    # Ausgabe: das AND der beiden\n"
          "    return (H.sum(dim=1) - ... > 0).float()\n\nX = torch.tensor([[0., 0.], [0., 1.],\n"
          "                  [1., 0.], [1., 1.]])\n"
          "print(xor_netz(X))",
  hinweise=["NAND soll bei (1, 1) falsch sein und bei (1, 0) wahr: −2 + b ≤ 0, aber −1 + b > 0. Legen "
            "Sie b mittig dazwischen. Für das AND gilt dasselbe mit der Summe der beiden versteckten "
            "Neuronen.",
            "Beide Lücken sind 1.5: `torch.tensor([-0.5, 1.5])` und `H.sum(dim=1) - 1.5`."],
  aufloesung="Beide Schwellen sind 1,5. Die versteckte Schicht legt zwei Geraden, x₁ + x₂ = 0,5 und x₁ + "
             "x₂ = 1,5. XOR ist der Streifen dazwischen, und die Ausgabe schneidet die beiden "
             "Halbebenen.\n\n"
             "Dass die Schwellen mittig liegen, ist der Spielraum: Mit 1,99 statt 1,5 beim NAND stimmen "
             "die vier Ecken noch, aber der Punkt (0,95; 0,95) landet schon auf der falschen Seite. Dass "
             "es solche Gewichte gibt, zeigt diese Aufgabe; ob der Gradientenabstieg sie auch findet, "
             "ist eine andere Frage.",
  ops=["@", "+", ">"],
  signatur="xor_netz(X): (n, 2) -> (n,); der Grader wählt die Zeilen von X selbst",
  check=_check_xor,
  torch="def xor_netz(X):\n    # Spalte 0: OR, Spalte 1: NAND\n"
        "    W1 = torch.tensor([[1.0, -1.0], [1.0, -1.0]])\n    b1 = torch.tensor([-0.5, 1.5])\n"
        "    H = (X @ W1 + b1 > 0).float()\n    # Ausgabe: das AND der beiden\n"
        "    return (H.sum(dim=1) - 1.5 > 0).float()\n\nX = torch.tensor([[0., 0.], [0., 1.],\n"
        "                  [1., 0.], [1., 1.]])\n"
        "print(xor_netz(X))",
  hinweiskette=True)

_Q_K = np.arange(-2., 3)
_Q_STUETZ = np.arange(-3., 4)
_Q_RECHTS = np.array([3.5, 4., 6., 10.])


def _q(x):
    return -5 * x - 6 + 2 * np.maximum(x[:, None] - _Q_K, 0).sum(axis=1)


def _check_q(ns, d):
    ruf = "ruft `Q(x)` an eigenen Stellen auf"
    wie_erwartet(ruft(ns, "Q", ruf, _Q_STUETZ), _Q_STUETZ ** 2, "Q",
                 "an den sieben Stützstellen, an denen Q mit x² übereinstimmt", eingabe=_Q_STUETZ)
    # Rechts der letzten Stützstelle läuft Q linear weiter: Q(4) = 14, nicht 16. Hier scheitert
    # `Q = x**2`, und genau hier steht das Take-home des Kapitels (Grader-Durchgang 001).
    wie_erwartet(ruft(ns, "Q", ruf, _Q_RECHTS), _q(_Q_RECHTS), "Q",
                 "rechts der letzten Stützstelle, wo Q linear weiterläuft und x² davonzieht", eingabe=_Q_RECHTS)


T(id="5.4", welt=W, titel="x² aus fünf ReLUs",
  quelle="nn-by-hand-Notebook: Q(x) = −5x − 6 + 2 · Σ ReLU(x − k) für k = −2 … 2",
  lernziel="An den ganzen Zahlen von −3 bis 3 stimmt Q mit x² überein. Rechts davon nicht mehr.",
  skript="Kapitel 12 „Netze von Hand bauen“, Abschnitt „Arithmetik“",
  aufgabe="Q(x) = −5x − 6 + 2·Σ ReLU(x − k), summiert über die Knicke k = −2, −1, 0, 1, 2, ist ein "
          "Netz mit fünf ReLUs. An den ganzen Zahlen von −3 bis 3 stimmt es mit x² überein. Was "
          "liefert es bei x = 4 und bei x = 10?\n\n"
          "Ergänzen Sie die Tabelle aller Differenzen x − k. Geprüft wird auch rechts von 3.",
  vorlage="def Q(x):\n    k = torch.arange(-2, 3).float()\n"
          "    # Zeile i: Stelle x[i], Spalte j: Knick k[j]\n    knicke = torch.relu(...)\n"
          "    return -5 * x - 6 + 2 * knicke.sum(dim=1)\n\n"
          "x = torch.tensor([-3.0, 0.0, 3.0, 4.0, 10.0])\nprint(Q(x))\n"
          "print(x ** 2)",
  hinweise=["`x.unsqueeze(1)` macht aus dem Shape (n,) den Shape (n, 1). Minus `k` mit dem Shape (5,) "
            "ergibt durch Broadcasting die Tabelle mit dem Shape (n, 5).",
            "`knicke = torch.relu(x.unsqueeze(1) - k)`."],
  aufloesung="Q(4) = 14 statt 16 und Q(10) = 44 statt 100. Innerhalb der Knicke ist die Näherung an den "
             "ganzen Zahlen exakt: −5x − 6 ist die Gerade am linken Rand, und jede ReLU knickt die "
             "Steigung um 2 nach oben, so wie x² von einer ganzen Zahl zur nächsten.\n\n"
             "Rechts vom letzten Knick läuft Q als Gerade weiter, und x² zieht davon. Das ist die "
             "Botschaft des Kapitels im Skript: Ein Netz interpoliert gut und extrapoliert schlecht.",
  ops=["relu", "Broadcasting", "sum(axis)"],
  signatur="Q(x): (n,) -> (n,); der Grader wählt die Stellen, innerhalb und außerhalb der Stützstellen",
  check=_check_q,
  torch="def Q(x):\n    k = torch.arange(-2, 3).float()\n"
        "    # Zeile i: Stelle x[i], Spalte j: Knick k[j]\n"
        "    knicke = torch.relu(x.unsqueeze(1) - k)\n"
        "    return -5 * x - 6 + 2 * knicke.sum(dim=1)\n\n"
        "x = torch.tensor([-3.0, 0.0, 3.0, 4.0, 10.0])\nprint(Q(x))\n"
        "print(x ** 2)",
  hinweiskette=True)

_MUL = ((np.array([1.5, -2., 0.5, 0., 3.]), np.array([-1., 0.25, 2., 4., -0.5])),
        (np.array([2., -3., 0.75]), np.array([0.5, 0.5, -4.])))


def _check_mul(ns, d):
    for x, y in _MUL:
        wie_erwartet(ruft(ns, "produkt", "ruft `produkt(x, y)` mit eigenen Paaren auf", x, y), x * y,
                     "produkt", f"an {len(x)} anderen Paaren", eingabe=(x, y))


T(id="5.5", welt=W, titel="Ein Produkt aus Quadraten",
  quelle="nn-by-hand-Notebook",
  lernziel="Es gilt xy = ((x+y)² − (x−y)²)/4. Die Multiplikation entsteht aus Quadraten.",
  skript="Kapitel 12 „Netze von Hand bauen“, Abschnitt „Arithmetik“",
  aufgabe="Ein Netz kann addieren und skalieren, aber zwei Eingaben nicht miteinander multiplizieren. "
          "Quadrate kann es, das hat 5.4 gezeigt. Reicht das für ein Produkt?\n\n"
          "Die Polarisationsidentität sagt ja: xy = ((x + y)² − (x − y)²)/4. Ergänzen Sie das zweite "
          "Quadrat, ohne `x * y`. Geprüft wird auch mit anderen Paaren als im Editor.",
  vorlage="def produkt(x, y):\n"
          "    # nur Summe, Differenz, Quadrate und /4\n    return ((x + y) ** 2 - ...) / 4\n\n"
          "x = torch.tensor([3.0, -2.0, 0.5])\ny = torch.tensor([4.0, 5.0, -6.0])\n"
          "print(produkt(x, y))",
  hinweise=["Multiplizieren Sie (x + y)² − (x − y)² auf Papier aus. Was bleibt übrig?",
            "`(x - y) ** 2`."],
  aufloesung="12, −10 und −3: Ausmultipliziert bleibt 4xy übrig, alles andere hebt sich weg.\n\n"
             "Mit dem x²-Netz Q aus 5.4 für die Quadrate ist MUL(x, y) = ¼·Q(x + y) − ¼·Q(x − y) ein "
             "reines ReLU-Netz. Mit Produkten hat man alle Polynome, und mit dem Satz von Weierstraß "
             "jede stetige Funktion auf einem beschränkten Bereich. Das ist die Kette hinter der "
             "universellen Approximation.\n\n"
             "In der Praxis baut man Produkte lieber direkt ein: Das sind die Gates im LSTM und das "
             "Produkt in der Attention.",
  ops=["**", "-"],
  signatur="produkt(x, y): je (n,) -> (n,); der Grader wählt die Paare selbst",
  check=_check_mul,
  torch="def produkt(x, y):\n"
        "    # nur Summe, Differenz, Quadrate und /4\n"
        "    return ((x + y) ** 2 - (x - y) ** 2) / 4\n\nx = torch.tensor([3.0, -2.0, 0.5])\n"
        "y = torch.tensor([4.0, 5.0, -6.0])\n"
        "print(produkt(x, y))",
  hinweiskette=True)

_STUFE_X = np.linspace(0, 3, 301)
_STUFE_WEG = (np.abs(_STUFE_X - 1) > 0.15) & (np.abs(_STUFE_X - 2) > 0.15)
_STUFE_ZIEL = ((_STUFE_X >= 1) & (_STUFE_X <= 2)).astype(float)
# Die Leiter endet bei 1e-5, nicht tiefer: der Grader schickt float32-Tensoren, und dort ist
# 1 - 1e-8 bitgleich 1. Eine tiefere Stufe fragte also an der Kante selbst nach und bestand
# fuer jede Funktion, die dort ½ zurückgibt -- gemessen am 13.11.2026 mit konstruktion.py.
_STUFE_DELTA = 10.0 ** -np.arange(1., 6)


def _check_stufe(ns, d):
    ruf = "ruft `f(x)` an eigenen Stellen auf"
    f = ruft(ns, "f", ruf, _STUFE_X)
    if f.shape != _STUFE_X.shape:
        raise AssertionError(f"`f(x)` gibt Shape {f.shape}, erwartet {_STUFE_X.shape} – so lang wie die Eingabe.")
    # Bis zum 19.11.2026: „max. Abweichung abseits der Sprungstellen 2.000 ≥ 0.01 (Steilheit
    # erhöhen?)" -- Abkuerzung, Formelzeichen, und der Rat zur Steilheit auch dann, wenn die
    # Funktion schlicht das falsche Vorzeichen hat. Zu flach ist sie nur, wenn sie zwischen Ziel
    # und Mitte liegt; jenseits davon (Abweichung ueber ½) ist es eine andere Funktion.
    abw = np.abs(f - _STUFE_ZIEL)
    abw[~_STUFE_WEG] = 0
    i = int(np.argmax(abw))
    if abw[i] >= 0.01:
        g, z = _zwei_zahlen(float(f[i]), float(_STUFE_ZIEL[i]), ab=3)
        x = f"{float(_STUFE_X[i]):.6g}"   # in einem Aufruf: Python-Schreibweise, Punkt statt Komma
        grund = ("Das sieht nach einer zu flachen Stufe aus: Machen Sie die Sigmoidfunktion steiler, "
                 "mit einem größeren h." if abw[i] <= 0.5 else
                 "Das ist mehr als eine zu flache Stufe. Prüfen Sie, wo die Stufe steigt und wo sie fällt.")
        raise AssertionError(f"`f({x})` ist {g}, abseits der Sprungstellen soll dort {z} stehen. {grund}")
    # An den Sprungstellen selbst ist σ(0) = ½, und zwar für jedes h.
    kante = ruft(ns, "f", ruf, np.array([1., 2.]))
    for stelle, wert in zip((1, 2), kante):
        if abs(wert - 0.5) > 0.02:
            raise AssertionError(
                f"f({stelle}) = {wert:.3f}, erwartet ungefähr 0.5. Genau an der Sprungstelle ist die "
                f"Sigmoidfunktion ½, für jede Steilheit. Eine hingeschriebene 0/1-Stufe steht dort auf 1.")
    # Stetigkeit an der Kante. Zu jeder Steilheit h gibt es ein δ, bei dem σ(h·δ) noch zwischen 0.1
    # und 0.9 liegt -- der Grader sucht es in einer Leiter von 0.1 bis 1e-9. Eine 0/1-Stufe springt
    # bei jedem δ, auch wenn man ihre beiden Sprungstellen von Hand auf ½ setzt. Das war die Lücke,
    # die der Nachtrag zu Entscheidung 2 offen gemessen hat (Grader-Durchgang 001).
    links = ruft(ns, "f", ruf, 1 - _STUFE_DELTA)
    rechts = ruft(ns, "f", ruf, 1 + _STUFE_DELTA)
    if not np.any((links > 0.1) & (rechts < 0.9)):
        raise AssertionError(
            "Die Funktion springt bei x = 1 unvermittelt von 0 auf 1. Die Sigmoidfunktion steigt stetig: "
            "Bei der Steilheit h liegt σ(h·δ) für δ ungefähr 1/h noch zwischen 0.1 und 0.9. Gesucht wurde "
            "ein solches δ zwischen 0.1 und 1e-5, gefunden keines. Eine hingeschriebene Stufe hat diesen "
            "Übergang nicht, und ein h über etwa 10⁵ ist in float32 von einer Stufe nicht zu unterscheiden.")


T(id="5.6", welt=W, titel="Eine Stufe aus zwei Sigmoidfunktionen",
  quelle="Skript Kap. 13 Übung 1",
  lernziel="Für großes h nähert σ(h·(x−1)) − σ(h·(x−2)) die Rechteckfunktion auf [1, 2] an.",
  skript="Kapitel 13 „Universelle Approximation“, Übung 1",
  aufgabe="Zwei steile Sigmoidfunktionen ergeben eine Stufe: f(x) = σ(h·(x − 1)) − σ(h·(x − 2)) ist "
          "mit der Steilheit h = 50 fast 1 auf [1, 2] und fast 0 sonst. Was steht genau an den "
          "Kanten, bei x = 1 und x = 2?\n\n"
          "Ergänzen Sie die fallende Stufe. Geprüft wird auch an Stellen dicht neben den Kanten.",
  vorlage="def f(x):\n    h = 50.0\n"
          "    steigt = torch.sigmoid(h * (x - 1))\n    # die fallende Stufe bei x = 2\n"
          "    faellt = ...\n    return steigt - faellt\n\n"
          "x = torch.tensor([0.5, 1.0, 1.5, 2.0, 2.5])\n"
          "print(f(x))",
  hinweise=["Die fallende Stufe ist dieselbe Sigmoidfunktion wie `steigt`, nur um 1 nach rechts "
            "verschoben.",
            "`faellt = torch.sigmoid(h * (x - 2))`."],
  aufloesung="An beiden Kanten steht 0,5, und zwar für jedes h, denn σ(0) = ½. Genau an einer "
             "Sprungstelle kann keine Sigmoidfunktion stimmen.\n\n"
             "Abseits davon ist die Steilheit die Genauigkeit: 0,15 neben der Kante weicht f mit h = 50 "
             "nur um 0,0006 ab, mit h = 20 noch um 0,047. Das ist Schritt 4 des Beweises im Skript: "
             "Alles Messbare lässt sich mit Stufen annähern, und eine Stufe sind zwei Neuronen.",
  ops=["sigmoid"],
  signatur="f(x): (n,) -> (n,); der Grader wählt die Stellen, auch dicht an den Sprungstellen",
  check=_check_stufe,
  torch="def f(x):\n    h = 50.0\n"
        "    steigt = torch.sigmoid(h * (x - 1))\n    # die fallende Stufe bei x = 2\n"
        "    faellt = torch.sigmoid(h * (x - 2))\n    return steigt - faellt\n\n"
        "x = torch.tensor([0.5, 1.0, 1.5, 2.0, 2.5])\n"
        "print(f(x))",
  hinweiskette=True)

# Das Gitter des Graders geht über [0, 3] hinaus und liegt zwischen den alten Gitterpunkten.
_ECKEN_X = np.concatenate([np.linspace(0, 3, 13), [1.125, 1.375, 1.625, 1.875, 2.3, 0.4], [-2.]])
_ECKEN_FERN = np.array([20., 50.])


def _dreieck(x):
    return np.maximum(0, 1 - np.abs(2 * x - 3))


def _trapez(x):
    return np.clip(np.minimum(4 * (x - 1), 4 * (2 - x)), 0, 1)


_ECKEN_RUF = "ruft `dreieck(x)` und `trapez(x)` an eigenen Stellen auf"
_ECKEN_WO = "auf einem Gitter, das auch zwischen den Knicken und links von 0 liegt"


def _fern(name, fern):
    """Rechts von allen Knicken muss die Funktion wieder 0 sein -- das Lernziel der Aufgabe, und
    genau das hat das alte Gitter bis x = 3 nie gesehen (Grader-Durchgang 001)."""
    if np.abs(fern).max() > 1e-3:
        raise AssertionError(
            f"`{name}(20)` = {fern[0]:.3f}, erwartet 0. Rechts von allen Knicken müssen sich die "
            f"Steigungen zu 0 addieren, sonst läuft die Funktion davon. Genau deshalb braucht ein "
            f"Dreieck drei ReLUs und ein Trapez vier.")


def _check_ecken(ns, d):
    _fern("dreieck", ruft(ns, "dreieck", _ECKEN_RUF, _ECKEN_FERN))
    _fern("trapez", ruft(ns, "trapez", _ECKEN_RUF, _ECKEN_FERN))
    wie_erwartet(ruft(ns, "dreieck", _ECKEN_RUF, _ECKEN_X), _dreieck(_ECKEN_X), "dreieck", _ECKEN_WO, eingabe=_ECKEN_X)
    wie_erwartet(ruft(ns, "trapez", _ECKEN_RUF, _ECKEN_X), _trapez(_ECKEN_X), "trapez", _ECKEN_WO, eingabe=_ECKEN_X)


T(id="5.7", welt=W, titel="Wie viele ReLUs braucht ein Dreieck?",
  quelle="Skript Kap. 13 Übung 2",
  lernziel="Ein Dreieck braucht drei ReLUs, ein Trapez vier. Die Steigung rechts von allen Knicken muss 0 sein.",
  skript="Kapitel 13 „Universelle Approximation“, Übung 2",
  aufgabe="Das Dreieck ist bis x = 1 null, steigt bis x = 1,5 auf 1 und fällt bis x = 2 auf 0 zurück. "
          "Das Trapez steigt zwischen 1 und 1,25 auf 1, bleibt dort bis 1,75 und fällt bis 2 auf 0. "
          "Wie viele ReLUs braucht jedes von beiden?\n\n"
          "Jede ReLU a·ReLU(x − p) ändert die Steigung bei p um a. Ergänzen Sie den letzten Knick des "
          "Dreiecks und den dritten des Trapezes. Geprüft wird auch weit rechts, bei x = 20 und 50.",
  vorlage="r = torch.relu\n\ndef dreieck(x):\n    # Knicke bei 1, 1.5 und 2\n"
          "    return 2 * r(x - 1) - 4 * r(x - 1.5) + ...\n\ndef trapez(x):\n"
          "    # Knicke bei 1, 1.25, 1.75 und 2\n"
          "    return (4 * r(x - 1) - 4 * r(x - 1.25)\n            - ... + 4 * r(x - 2))\n\n"
          "x = torch.tensor([0.5, 1.5, 2.5, 20.0])\nprint(dreieck(x))\n"
          "print(trapez(x))",
  hinweise=["Rechts vom letzten Knick muss die Steigung wieder 0 sein, sonst läuft die Funktion davon. "
            "Beim Dreieck: 2 − 4 + ? = 0.",
            "Dreieck: `2 * r(x - 2)`. Trapez: `4 * r(x - 1.75)`."],
  aufloesung="Drei ReLUs für das Dreieck, vier für das Trapez. Bei x = 20 sind beide 0, weil sich die "
             "Steigungen zu 0 addieren: 2 − 4 + 2 und 4 − 4 − 4 + 4.\n\n"
             "Mit zwei ReLUs gibt es keinen Buckel: Rechts von beiden Knicken bleibt die Steigung a + b, "
             "und die ist bei einem Anstieg nie 0. Mit Sigmoidfunktionen reichen zwei Neuronen für eine "
             "Stufe (5.6), mit ReLUs nicht. Knicke zählen heißt Neuronen zählen, und das ist die Breite, "
             "die eine Funktion kostet.",
  ops=["relu"],
  signatur="dreieck(x), trapez(x): je (n,) -> (n,); der Grader wählt die Stellen, auch weit rechts",
  check=_check_ecken,
  torch="r = torch.relu\n\ndef dreieck(x):\n    # Knicke bei 1, 1.5 und 2\n"
        "    return 2 * r(x - 1) - 4 * r(x - 1.5) + 2 * r(x - 2)\n\ndef trapez(x):\n"
        "    # Knicke bei 1, 1.25, 1.75 und 2\n"
        "    return (4 * r(x - 1) - 4 * r(x - 1.25)\n"
        "            - 4 * r(x - 1.75) + 4 * r(x - 2))\n\n"
        "x = torch.tensor([0.5, 1.5, 2.5, 20.0])\nprint(dreieck(x))\n"
        "print(trapez(x))",
  hinweiskette=True)

_LGS = ((np.array([[1., -1., 1.], [1., 1., 1.]]), np.array([0., 2.])),
        (np.array([[1., 0., 1.], [0., 1., 1.]]), np.array([1., 2.])))


def _kleinste_norm(X, y):
    """w = Xᵀ·(X·Xᵀ)⁻¹·y, die 2×2-Inverse von Hand -- numpy.linalg bleibt aus dem Grader heraus."""
    G = X @ X.T
    det = G[0, 0] * G[1, 1] - G[0, 1] * G[1, 0]
    G_inv = np.array([[G[1, 1], -G[0, 1]], [-G[1, 0], G[0, 0]]]) / det
    return X.T @ (G_inv @ y)


def _check_minnorm(ns, d):
    for X, y in _LGS:
        w = ruft(ns, "min_norm", "ruft `min_norm(X, y)` mit eigenen Gleichungssystemen auf", X, y)
        if w.shape != (3,):
            raise AssertionError(f"`min_norm(X, y)` gibt Shape {w.shape}, erwartet (3,) – so viele Spalten hat X.")
        rest = np.abs(X @ w - y).max()
        if rest > 1e-3:
            raise AssertionError(f"X·w = {np.round(X @ w, 3)}, erwartet y = {y}. Die Lösung muss beide "
                                 f"Gleichungen erfüllen.")
        klein = _kleinste_norm(X, y)
        if float(w @ w) > float(klein @ klein) + 1e-3:
            raise AssertionError(
                f"‖w‖² = {float(w @ w):.3f}, die Lösung mit der kleinsten Norm kommt auf "
                f"{float(klein @ klein):.3f}. Gesucht ist w = Xᵀ·(X·Xᵀ)⁻¹·y, nicht irgendeine Lösung.")


T(id="5.8", welt=W, titel="Welche Parabel hat die kleinste Norm?",
  quelle="Skript Kap. 13 Übung 3",
  lernziel="Das System ist unterbestimmt. Gesucht ist die Lösung mit der kleinsten Norm: w = Xᵀ·(X·Xᵀ)⁻¹·y.",
  skript="Kapitel 13 „Universelle Approximation“, Übung 3",
  aufgabe="Durch die zwei Punkte (−1, 0) und (1, 2) gehen unendlich viele Parabeln w₀ + w₁x + w₂x², "
          "auch die Gerade x + 1. Gesucht ist die mit der kleinsten Norm ‖w‖: w = Xᵀ·(X·Xᵀ)⁻¹·y. "
          "Welche ist das, und ist es die Gerade?\n\n"
          "Ergänzen Sie, was invertiert wird. Geprüft wird auch mit einem anderen Gleichungssystem.",
  vorlage="def min_norm(X, y):\n    # w = Xᵀ·(X·Xᵀ)⁻¹·y\n"
          "    return X.T @ torch.linalg.inv(...) @ y\n\n"
          "# Merkmale 1, x, x² an den Stellen −1 und 1\nX = torch.tensor([[1.0, -1.0, 1.0],\n"
          "                  [1.0, 1.0, 1.0]])\ny = torch.tensor([0.0, 2.0])\nw = min_norm(X, y)\n"
          "print(w, (w ** 2).sum())",
  hinweise=["Invertiert wird eine 2×2-Matrix, obwohl X drei Spalten hat.",
            "`torch.linalg.inv(X @ X.T)`."],
  aufloesung="w = (0,5, 1, 0,5), also die Parabel 0,5 + x + 0,5x², mit ‖w‖² = 1,5. Die Gerade x + 1 hat "
             "w = (1, 1, 0) und ‖w‖² = 2: Kleinste Norm heißt nicht einfachste Funktion. Was "
             "herauskommt, hängt davon ab, in welcher Basis man die Norm misst.\n\n"
             "Der Gradientenabstieg mit Start bei w = 0 landet genau bei dieser Lösung. Diese implizite "
             "Regularisierung entscheidet bei Netzen mit mehr Parametern als Datenpunkten mit, ob sie "
             "generalisieren; das Skript nennt es den zweiten Abstieg. Kürzer schreibt sich die Formel "
             "als `torch.linalg.pinv(X) @ y`.",
  ops=["@", ".T", "linalg.pinv"],
  signatur="min_norm(X, y): (2, 3), (2,) -> w: (3,); der Grader ruft die Funktion mit eigenen Systemen auf",
  check=_check_minnorm,
  torch="def min_norm(X, y):\n    # w = Xᵀ·(X·Xᵀ)⁻¹·y\n"
        "    return X.T @ torch.linalg.inv(X @ X.T) @ y\n\n"
        "# Merkmale 1, x, x² an den Stellen −1 und 1\nX = torch.tensor([[1.0, -1.0, 1.0],\n"
        "                  [1.0, 1.0, 1.0]])\ny = torch.tensor([0.0, 2.0])\nw = min_norm(X, y)\n"
        "print(w, (w ** 2).sum())",
  hinweiskette=True)
