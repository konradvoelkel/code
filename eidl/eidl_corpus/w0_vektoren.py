"""Welt 0 – Vektoren: Skalarprodukt, Länge, Winkel, Orthogonalität (Blatt 0/1, Hintergrund LA, Kap. 2).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel, Daten und
Prüfung sind aus der früheren Fassung übernommen; die steht in der Git-Geschichte.
"""
import numpy as np

from . import T, aufrufbar, tensor_wie

W = "0 Vektoren"

T(id="0.1", welt=W, titel="Das Hadamard-Produkt",
  quelle="Blatt 1, Aufgabe 5",
  lernziel="Das Hadamard-Produkt multipliziert zwei Vektoren komponentenweise.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Hadamard-Produkt und "
         "Skalarprodukt“",
  aufgabe="Das Hadamard-Produkt multipliziert zwei Vektoren Komponente für Komponente: (v ⊙ w)ᵢ = "
          "vᵢ·wᵢ. Was kommt für die beiden Vektoren `v` und `w` mit je 5 Komponenten heraus, ein "
          "Vektor oder eine Zahl?\n\n"
          "Ergänzen Sie die Funktion; in PyTorch multipliziert `*` komponentenweise.",
  vorlage="def hadamard(v, w):\n    # Komponente mal Komponente\n    return ...\n\n"
          "result = hadamard(v, w)\nprint(v)\nprint(w)\n"
          "print(result)",
  hinweise=["`*` zwischen zwei Tensoren multipliziert die Einträge, die an derselben Stelle stehen.",
            "`return v * w`."],
  aufloesung="Ein Vektor mit 5 Komponenten, an jeder Stelle das Produkt der beiden Einträge dort. `v @ "
             "w` wäre etwas anderes, das Skalarprodukt, also eine einzelne Zahl. Bei Shapes wie (5, 1) "
             "und (1, 5) käme mit `@` sogar eine 5×5-Matrix heraus, ohne Fehlermeldung.\n\n"
             "Das Hadamard-Produkt ist der Baustein für alles Weitere: Das Skalarprodukt ist seine Summe "
             "(0.2), und jede Maske, jede Gewichtung und jedes Gate im LSTM (9.3) ist eines.",
  ops=["*"],
  signatur="hadamard(v, w): (n,), (n,) -> (n,); geprüft wird result: (5,)",
  setup=lambda r: dict(v=r.normal(size=5), w=r.normal(size=5)),
  ref=lambda d: dict(result=d["v"] * d["w"]),
  torch="def hadamard(v, w):\n    # Komponente mal Komponente\n    return v * w\n\n"
        "result = hadamard(v, w)\nprint(v)\nprint(w)\n"
        "print(result)",
  hinweiskette=True)

T(id="0.2", welt=W, titel="Über welche Achse wird summiert?",
  quelle="Blatt 1, Aufgabe 6",
  lernziel="Das Skalarprodukt ist die Summe des Hadamard-Produkts. Die Summe läuft über eine Achse.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Hadamard-Produkt und "
         "Skalarprodukt“",
  aufgabe="In `v` und `w` stehen je 4 Zeilen und 3 Spalten, und jede Spalte ist ein Vektorpaar. Das "
          "Skalarprodukt ist die Summe des Hadamard-Produkts, und je Spalte soll eine Zahl "
          "herauskommen. Entlang welcher Achse wird summiert?\n\n"
          "Ergänzen Sie die Achse.",
  vorlage="def scalprod(v, w):\n"
          "    # komponentenweise, dann je Spalte summieren\n    return (v * w).sum(dim=...)\n\n"
          "result = scalprod(v, w)\nprint(result.shape)\n"
          "print(result)",
  hinweise=["Achse 0 läuft von oben nach unten durch eine Spalte, Achse 1 von links nach rechts durch "
            "eine Zeile.",
            "`dim=0`."],
  aufloesung="Achse 0: Sie läuft von oben nach unten durch jede Spalte, und übrig bleibt eine Zahl je "
             "Spalte, der Shape ist (3,). Mit `dim=1` kämen vier Zahlen heraus, eine je Zeile, und keine "
             "Fehlermeldung. Die Frage nach der Achse kommt bei jedem Batch wieder.\n\n"
             "Mehr sagt die Definition nicht: v·w = Σ (v ⊙ w)ᵢ. Das Skript nennt dazu drei "
             "Eigenschaften, die später ohne Nachweis benutzt werden: symmetrisch, bilinear und positiv "
             "definit.",
  ops=["*", "sum(axis)"],
  signatur="scalprod(v, w): (n, m), (n, m) -> (m,); geprüft wird result: (3,)",
  setup=lambda r: dict(v=r.normal(size=(4, 3)), w=r.normal(size=(4, 3))),
  ref=lambda d: dict(result=(d["v"] * d["w"]).sum(0)),
  torch="def scalprod(v, w):\n"
        "    # komponentenweise, dann je Spalte summieren\n    return (v * w).sum(dim=0)\n\n"
        "result = scalprod(v, w)\nprint(result.shape)\n"
        "print(result)",
  hinweiskette=True)

# Fünf Paare, mit denen der Grader die Funktion der Studierenden aufruft: orthogonal, nicht
# orthogonal, eine andere Dimension und zwei knapp an der Toleranzgrenze. Vorher prüfte diese
# Aufgabe zwei Konstanten (`ref=dict(a=True, b=False)`) und bestand mit geratenen Wahrheitswerten,
# ohne dass ein Skalarprodukt vorkam (Befund 2 aus dem Usability-Durchgang 001, 11.11.2026).
_ORTH_FAELLE = [
    ([1.0, 2.0], [-2.0, 1.0], True),            # orthogonal
    ([1.0, 2.0], [1.0, 1.0], False),            # nicht orthogonal
    ([1.0, 2.0], [-1.0, -1.0], False),          # negatives Skalarprodukt: faellt ohne `abs` durch
    ([3.0, 0.0, 0.0], [0.0, -4.0, 0.0], True),  # orthogonal, drei Dimensionen
    ([1.0, 0.0], [1e-9, 1.0], True),            # knapp innerhalb der Toleranz
    ([1.0, 0.0], [1e-3, 1.0], False),           # knapp außerhalb
]


def _check_is_orthogonal(ns, d):
    fn = aufrufbar(ns, "is_orthogonal", "ruft sie mit eigenen Vektorpaaren auf")
    for v, w, erwartet in _ORTH_FAELLE:
        got = fn(tensor_wie(ns, v), tensor_wie(ns, w))
        got = bool(got.item() if hasattr(got, "item") else got)
        if got != erwartet:
            raise AssertionError(f"`is_orthogonal({v}, {w})` gibt {got}, erwartet {erwartet} "
                                 f"(v·w = {float(sum(a * b for a, b in zip(v, w))):.0e})")


T(id="0.3", welt=W, titel="Stehen zwei Vektoren senkrecht?",
  quelle="Blatt 1, Aufgabe 7",
  lernziel="Zwei Vektoren stehen senkrecht, wenn ihr Skalarprodukt 0 ist. Am Rechner prüfst du das mit einer Toleranz.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Orthogonalität“",
  aufgabe="Zwei Vektoren stehen senkrecht, wenn ihr Skalarprodukt 0 ist. Am Rechner ergibt ein "
          "Skalarprodukt, das genau 0 sein müsste, aber oft etwas wie 10⁻⁹. Als senkrecht gilt hier "
          "darum: Der Betrag des Skalarprodukts ist kleiner als 10⁻⁶, in Python `1e-6`.\n\n"
          "Ergänzen Sie den Vergleich. Geprüft wird die Funktion mit eigenen Vektorpaaren, auch knapp "
          "an der Grenze.",
  vorlage="def is_orthogonal(v, w):\n    skalar = torch.dot(v, w).item()\n"
          "    # Betrag kleiner als 1e-6?\n    return ...\n\na = torch.tensor([1.0, 2.0])\n"
          "b = torch.tensor([-2.0, 1.0])\n"
          "print(is_orthogonal(a, b), is_orthogonal(a, a))",
  hinweise=["Den Betrag einer Zahl liefert `abs(...)`, und ein Vergleich wie `x < 1e-6` ist schon "
            "`True` oder `False`.",
            "`return abs(skalar) < 1e-6`."],
  aufloesung="`True` und `False`: (1, 2) und (−2, 1) stehen senkrecht, ein Vektor auf sich selbst nicht. "
             "Ein Test auf `== 0` scheiterte an genau der Rechnung, die er prüfen soll, und ohne `abs` "
             "hielte er jedes negative Skalarprodukt für senkrecht.\n\n"
             "Orthogonalität trägt später die Projektionen, die Basen und die Geometrie der "
             "Entscheidungsgrenze.",
  ops=["dot", "abs", "item"],
  signatur="is_orthogonal(v, w) -> bool",
  check=_check_is_orthogonal,
  torch="def is_orthogonal(v, w):\n    skalar = torch.dot(v, w).item()\n"
        "    # Betrag kleiner als 1e-6?\n    return abs(skalar) < 1e-6\n\n"
        "a = torch.tensor([1.0, 2.0])\nb = torch.tensor([-2.0, 1.0])\n"
        "print(is_orthogonal(a, b), is_orthogonal(a, a))",
  hinweiskette=True)


def _check_orth(ns, d):
    # `v` liegt als Tensor im Namensraum, der Grader nimmt seine eigene NumPy-Fassung. Vorher musste
    # zusätzlich `v_t` abgeliefert werden -- der Beleg, dass umgewandelt wurde (13.11.2026 entfallen).
    from . import to_np
    v = np.asarray(d["v"], dtype=np.float64)
    w = to_np(ns["result"]).astype(np.float64).reshape(-1)
    assert w.shape == (2,), f"`result` hat Shape {w.shape}, erwartet (2,)"
    assert np.linalg.norm(w) > 1e-3, "`result` ist der Nullvektor. Er steht auf allem senkrecht und sagt darum nichts."
    assert abs(float(v @ w)) < 1e-5, f"`result` steht nicht senkrecht auf v: Das Skalarprodukt ist {float(v @ w):.3g}."


T(id="0.4", welt=W, titel="Ein senkrechter Vektor ohne Rechnung",
  quelle="Blatt 1, Aufgabe 8; Blatt 0 Beweisaufgabe",
  lernziel="Zu v = (x, y) steht (−y, x) senkrecht. Für v ≠ 0 ist dieser Vektor selbst nicht 0.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Orthogonalität“",
  aufgabe="Zu einem Vektor v = (x, y) in der Ebene gibt es immer einen senkrechten, ohne dass man "
          "etwas lösen muss: (−y, x). Stimmt das? Schreiben Sie das Skalarprodukt x·(−y) + y·x auf.\n\n"
          "Ergänzen Sie dann die Funktion; `torch.stack([a, b])` macht aus zwei Zahlen einen Vektor.",
  vorlage="def get_orthogonal(v):\n    # erst −y, dann x\n    return torch.stack([..., ...])\n\n"
          "result = get_orthogonal(v)\nprint(v, result)\n"
          "print(torch.dot(v, result).abs() < 1e-6)",
  hinweise=["`v[0]` ist x, `v[1]` ist y, und `-v[1]` ist −y.",
            "`torch.stack([-v[1], v[0]])`."],
  aufloesung="Ja: x·(−y) + y·x = 0, das Skalarprodukt ist bis auf Rundung 0. Vertauschen allein genügt "
             "nicht, (y, x) steht nicht senkrecht auf (x, y); ein Vorzeichen muss sich drehen. (−y, x) "
             "ist die Drehung um 90 Grad.\n\n"
             "Gebraucht wird das bei Trenngeraden: Der Gewichtsvektor steht senkrecht auf der Geraden, "
             "und wer sie zeichnen will, braucht genau diesen Richtungsvektor.",
  ops=["Indexierung", "stack"],
  signatur="get_orthogonal(v): (2,) -> (2,); geprüft wird result",
  setup=lambda r: dict(v=r.normal(size=2)),
  check=_check_orth,
  torch="def get_orthogonal(v):\n    # erst −y, dann x\n    return torch.stack([-v[1], v[0]])\n\n"
        "result = get_orthogonal(v)\nprint(v, result)\n"
        "print(torch.dot(v, result).abs() < 1e-6)",
  hinweiskette=True)

T(id="0.5", welt=W, titel="Länge und Normalisierung",
  quelle="Blatt 0 (Länge), Blatt 1 Aufgabe 10",
  lernziel="Die Länge ist ‖v‖ = √(v·v). Der normierte Vektor v/‖v‖ hat die Länge 1.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Länge und Normalisierung“",
  aufgabe="Die Länge von (3, 4) ist √(3² + 4²) = 5. Welche Länge hat der normierte Vektor v/‖v‖, ganz "
          "gleich, wie lang v ist?\n\n"
          "Ergänzen Sie die Länge von `v`: die Wurzel aus dem Skalarprodukt von v mit sich selbst. "
          "Die Wurzel eines Tensors ist `.sqrt()`.",
  vorlage="# die Wurzel aus der Summe der Quadrate\nlaenge = ...\nv_norm = v / laenge\nprint(laenge)\n"
          "print((v_norm * v_norm).sum().sqrt())",
  hinweise=["Die Summe der Quadrate ist `(v * v).sum()`.",
            "`laenge = (v * v).sum().sqrt()`."],
  aufloesung="Die Länge 1: v/‖v‖ behält die Richtung und wirft die Länge weg, v = ‖v‖·ṽ. Darauf beruht "
             "die Kosinus-Ähnlichkeit, und deshalb normiert man Embeddings (1.13).\n\n"
             "Zwei Fallen nennt das Skript direkt daneben. Zum Vergleichen zweier Längen braucht man "
             "keine Wurzel, denn ‖v‖ < ‖w‖ gilt genau dann, wenn v·v < w·w. Und für den Nullvektor ist "
             "die Normalisierung eine Division durch 0.",
  ops=["sqrt", "sum", "/"],
  signatur="(n,) -> laenge: (), v_norm: (n,)",
  setup=lambda r: dict(v=r.normal(size=4)),
  ref=lambda d: dict(laenge=np.linalg.norm(d["v"]), v_norm=d["v"] / np.linalg.norm(d["v"])),
  torch="# die Wurzel aus der Summe der Quadrate\nlaenge = (v * v).sum().sqrt()\nv_norm = v / laenge\n"
        "print(laenge)\n"
        "print((v_norm * v_norm).sum().sqrt())",
  hinweiskette=True)

T(id="0.6", welt=W, titel="Wie ähnlich sind zwei Richtungen?",
  quelle="Blatt 1 (Satz), Aufgabe 3",
  lernziel="Der Kosinus des Winkels ist u·v / (‖u‖·‖v‖).",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Winkel“",
  aufgabe="u = (4, 3) und v = (3, 4) sind gleich lang, nur ihre Komponenten sind vertauscht. Wie "
          "ähnlich sind ihre Richtungen? Der Kosinus des Winkels ist u·v / (‖u‖·‖v‖).\n\n"
          "Ergänzen Sie die beiden Längen im Nenner.",
  vorlage="oben = torch.dot(u, v)\n# die beiden Längen, wie in 0.5\nlaenge_u = ...\nlaenge_v = ...\n"
          "cos_alpha = oben / (laenge_u * laenge_v)\n"
          "print(cos_alpha)",
  hinweise=["Die Länge ist die Wurzel aus dem Skalarprodukt eines Vektors mit sich selbst.",
            "`laenge_u = torch.dot(u, u).sqrt()`, und dasselbe für v."],
  aufloesung="24/25 = 0,96, ein Winkel von etwa 16 Grad: Die beiden zeigen fast in dieselbe Richtung, "
             "obwohl ihre Komponenten vertauscht sind. Der Kosinus misst, wie ähnlich zwei Richtungen "
             "sind, und sieht von den Längen ab.\n\n"
             "Dasselbe Maß heißt später Kosinus-Ähnlichkeit und ist der Standard für Embeddings. Dass "
             "der Bruch immer zwischen −1 und 1 liegt, ist die Ungleichung von Cauchy und Schwarz.",
  ops=["dot", "sqrt", "arccos (NumPy)"],
  signatur="cos_alpha: ()",
  setup=lambda r: dict(u=np.array([4., 3]), v=np.array([3., 4])),
  ref=lambda d: dict(cos_alpha=24 / 25),
  torch="oben = torch.dot(u, v)\n# die beiden Längen, wie in 0.5\nlaenge_u = torch.dot(u, u).sqrt()\n"
        "laenge_v = torch.dot(v, v).sqrt()\n"
        "cos_alpha = oben / (laenge_u * laenge_v)\n"
        "print(cos_alpha)",
  hinweiskette=True)

T(id="0.7", welt=W, titel="Projektion auf eine Gerade",
  quelle="Blatt 1, Aufgabe 4",
  lernziel="Die Projektion von v auf die Gerade durch w ist (v·w̃)·w̃. Der Rest steht senkrecht darauf.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Winkel“",
  aufgabe="v wird zerlegt: in seinen Schatten auf der Geraden durch w und einen Rest. Der Schatten "
          "ist (v·w̃)·w̃, mit dem normierten w̃ = w/‖w‖. Was ergibt das Skalarprodukt des Rests mit "
          "w?\n\n"
          "Ergänzen Sie die Projektion.",
  vorlage="w_n = w / torch.dot(w, w).sqrt()\n# eine Zahl mal den Vektor w_n\nproj = ...\n"
          "rest = v - proj\nprint(proj, rest)\n"
          "print(torch.dot(rest, w).abs() < 1e-5)",
  hinweise=["Die Zahl ist das Skalarprodukt `torch.dot(v, w_n)`, und Zahl mal Vektor schreibt sich mit "
            "`*`.",
            "`proj = torch.dot(v, w_n) * w_n`."],
  aufloesung="Praktisch 0, bis auf Rundung: Der Rest steht senkrecht auf w. Das Skalarprodukt mit einem "
             "Einheitsvektor ist die Schattenlänge, mit Vorzeichen.\n\n"
             "Wichtig ist das Normieren: Wer (v·w)·w rechnet, liegt um den Faktor ‖w‖² daneben, und der "
             "Rest steht dann nicht mehr senkrecht. Dieselbe Zerlegung steckt in jedem Schritt von "
             "Gram-Schmidt und in jedem Autoencoder, der Daten auf eine Ebene legt (8.1).",
  ops=["dot", "/", "*"],
  signatur="v, w: (n,) -> proj: (n,), rest: (n,)",
  setup=lambda r: dict(v=r.normal(size=3), w=r.normal(size=3)),
  ref=lambda d: (lambda wt: dict(proj=(d["v"] @ wt) * wt, rest=d["v"] - (d["v"] @ wt) * wt))(d["w"] / np.linalg.norm(d["w"])),
  torch="w_n = w / torch.dot(w, w).sqrt()\n# eine Zahl mal den Vektor w_n\n"
        "proj = torch.dot(v, w_n) * w_n\nrest = v - proj\nprint(proj, rest)\n"
        "print(torch.dot(rest, w).abs() < 1e-5)",
  hinweiskette=True)

T(id="0.8", welt=W, titel="Was ändert sich, wenn man w und b verzehnfacht?",
  quelle="Skript Kap. 2 Übung; Blatt 1 Aufgabe 4b",
  lernziel="Die Aktivierung ist ζ = w·x + b. Der Abstand zur Entscheidungsgrenze ist ζ/‖w‖. Skalieren ändert ζ, aber "
                    "nicht die Gerade und nicht den Abstand.",
  skript="Kapitel 2 „Neuron und Perzeptron“, Abschnitt „Das Perzeptron“",
  aufgabe="Die Aktivierung eines Neurons ist ζ = w·x + b, mit w = (3, 4) und b = −5; die drei Punkte "
          "stehen als Zeilen in `X`. ζ/‖w‖ ist der Abstand des Punktes zur Trenngeraden. Was ändert "
          "sich, wenn man w und b mit 10 multipliziert: ζ, der Abstand, die Gerade?\n\n"
          "Sagen Sie es vorher, dann ergänzen Sie die beiden Zeilen für 10·w und 10·b.",
  vorlage="zeta = X @ w + b\nabstand = zeta / w.norm()\n\n# dieselbe Rechnung mit 10·w und 10·b\n"
          "zeta10 = ...\nabstand10 = ...\nprint(zeta, abstand)\n"
          "print(zeta10, abstand10)",
  hinweise=["Wie in den beiden Zeilen darüber, nur überall `10 * w` statt `w` und `10 * b` statt `b`.",
            "`zeta10 = X @ (10 * w) + 10 * b` und `abstand10 = zeta10 / (10 * w).norm()`."],
  aufloesung="ζ wird zehnmal so groß, aus (15, −8, 0) wird (150, −80, 0). Der Abstand bleibt (3, −1,6, "
             "0), und die Gerade auch: Genau eine der drei Größen ändert sich, wie das Skript zur "
             "Kontrolle sagt. Der dritte Punkt liegt mit ζ = 0 genau auf der Geraden.\n\n"
             "Die Richtung von w legt fest, was klassifiziert wird, die Länge nur, wie schnell die "
             "Aktivierung wächst. Beim Perzeptron ist das gleichgültig; sobald eine Sigmoidfunktion "
             "dahinter steht, ist es die ganze Sicherheit des Modells.",
  ops=["@", "+", "norm"],
  signatur="zeta: (3,), abstand: (3,), zeta10: (3,), abstand10: (3,)",
  setup=lambda r: dict(X=np.array([[4., 2], [-1, 0], [3, -1]]), w=np.array([3., 4]), b=-5.0),
  ref=lambda d: (lambda z: dict(zeta=z, abstand=z / 5, zeta10=10 * z, abstand10=z / 5))(d["X"] @ d["w"] + d["b"]),
  torch="zeta = X @ w + b\nabstand = zeta / w.norm()\n\n# dieselbe Rechnung mit 10·w und 10·b\n"
        "zeta10 = X @ (10 * w) + 10 * b\nabstand10 = zeta10 / (10 * w).norm()\nprint(zeta, abstand)\n"
        "print(zeta10, abstand10)",
  hinweiskette=True)


def _check_randn(ns, d):
    # Drei Meldungen, die bis zum 19.11.2026 so lauteten: „Shape (2001, 3)" (ohne Namen und ohne
    # Erwartung), „keine Standardnormalverteilung" (ohne die gemessenen Werte) und -- bei einem
    # falsch geformten `p` -- gar nichts: ein nacktes `assert`, auf der Seite „Noch nicht richtig.".
    from . import gefordert, to_np, _zahl
    gefordert(ns, "samples", "p")
    s = to_np(ns["samples"])
    if s.shape != (2000, 2):
        raise AssertionError(f"`samples`: Shape {s.shape}, erwartet (2000, 2) – 2000 Punkte mit je zwei Komponenten.")
    m, sd = float(s.mean()), float(s.std())
    if abs(m) >= 0.1 or abs(sd - 1) >= 0.1:
        raise AssertionError(
            f"`samples` hat Mittelwert {_zahl(m, 3)} und Streuung {_zahl(sd, 3)}. Standardnormalverteilt heißt "
            f"Mittelwert 0 und Streuung 1, mit je 0,1 Spielraum.")
    if to_np(ns["p"]).shape != (2,):
        raise AssertionError(f"`p`: Shape {to_np(ns['p']).shape}, erwartet (2,) – ein einzelner Punkt der Ebene.")


T(id="0.9", welt=W, titel="Zufällige Punkte in der Ebene",
  quelle="Blatt 1, Aufgaben 9–10",
  lernziel="Du erzeugst standardnormalverteilte Vektoren. Das Vorzeichen von v·w sagt, auf welcher Seite der Geraden "
                    "ein Punkt liegt.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Orthogonalität“",
  aufgabe="`torch.randn` zieht standardnormalverteilte Zahlen, mit Mittelwert 0 und Streuung 1; die "
          "Zahlen in der Klammer geben den Shape an. Welchen Shape haben ein einzelner Punkt der "
          "Ebene und 2000 Punkte, eine Zeile je Punkt?\n\n"
          "Ergänzen Sie beide. Geprüft wird an den 2000 Punkten, ob Mittelwert und Streuung nahe 0 "
          "und 1 liegen.",
  vorlage="def get_normal_random_planar():\n    # ein Punkt der Ebene\n    return torch.randn(...)\n\n"
          "p = get_normal_random_planar()\n"
          "# 2000 Punkte auf einmal, eine Zeile je Punkt\nsamples = torch.randn(...)\n"
          "print(p.shape, samples.shape)",
  hinweise=["Ein Punkt der Ebene hat zwei Komponenten; 2000 Punkte mit je zweien sind eine Matrix.",
            "`torch.randn(2)` und `torch.randn(2000, 2)`."],
  aufloesung="(2,) und (2000, 2). Bei 2000 Punkten liegen Mittelwert und Streuung von selbst dicht bei 0 "
             "und 1. Mit `torch.rand`, gleichverteilt zwischen 0 und 1, wären es etwa 0,5 und 0,29.\n\n"
             "Zufällige Punkte sind das Material für jeden Test; ohne Daten lässt sich kein "
             "Klassifikator ausprobieren. Mit einer Geraden dazu sagt das Vorzeichen von w·x, auf "
             "welcher Seite ein Punkt liegt, und mehr braucht ein Perzeptron nicht, um zu entscheiden.",
  ops=["randn", "@", ">"],
  signatur="get_normal_random_planar() -> (2,); geprüft werden p: (2,) und samples: (2000, 2)",
  check=_check_randn,
  torch="def get_normal_random_planar():\n    # ein Punkt der Ebene\n    return torch.randn(2)\n\n"
        "p = get_normal_random_planar()\n"
        "# 2000 Punkte auf einmal, eine Zeile je Punkt\nsamples = torch.randn(2000, 2)\n"
        "print(p.shape, samples.shape)",
  hinweiskette=True)

T(id="0.10", welt=W, titel="Das Skalarprodukt als Schleife",
  quelle="Blatt 1, Vorbemerkung („keine vorgefertigten Methoden“)",
  lernziel="Eine Schleife über die Komponenten liefert dasselbe wie eine vektorisierte Operation.",
  skript="Kapitel „Hintergrundwissen Lineare Algebra“, Abschnitt „Hadamard-Produkt und "
         "Skalarprodukt“",
  aufgabe="Das Skalarprodukt ist eine Summe über die Komponenten, und so lässt es sich auch als "
          "Schleife schreiben. Liefert die Schleife dieselbe Zahl wie die vektorisierte Fassung `(v * "
          "w).sum()`?\n\n"
          "Ergänzen Sie, was je Durchgang zur Summe kommt; `v[i].item()` holt die i-te Komponente als "
          "Python-Zahl.",
  vorlage="s_loop = 0.0\nfor i in range(v.shape[0]):\n"
          "    # das Produkt der i-ten Komponenten\n    s_loop += ...\n\ns_vec = (v * w).sum()\n"
          "print(s_loop, s_vec.item())",
  hinweise=["Je Durchgang kommt v[i]·w[i] dazu, beide als Python-Zahl.",
            "`s_loop += v[i].item() * w[i].item()`."],
  aufloesung="Dieselbe Zahl, bis auf die letzten Stellen: Die Schleife rechnet mit Python-Zahlen in "
             "doppelter Genauigkeit, der Tensor in float32.\n\n"
             "Das Ergebnis ist dasselbe, die Rechenzeit nicht. Jedes `.item()` holt einen einzelnen Wert "
             "aus dem Tensor und bricht die Rechnung in viele kleine Schritte. Bei sechs Komponenten "
             "merkt man davon nichts, bei einer Million ist es der Unterschied zwischen Millisekunden "
             "und Minuten. Darum wird ab hier vektorisiert gerechnet.",
  ops=["Indexierung", "item", "Schleife"],
  signatur="scalprod_loop(v, w) -> float; geprüft werden s_loop: () (mit Schleife) und s_vec: () (vektorisiert)",
  setup=lambda r: dict(v=r.normal(size=6), w=r.normal(size=6)),
  ref=lambda d: dict(s_loop=float(d["v"] @ d["w"]), s_vec=float(d["v"] @ d["w"])),
  torch="s_loop = 0.0\nfor i in range(v.shape[0]):\n"
        "    # das Produkt der i-ten Komponenten\n"
        "    s_loop += v[i].item() * w[i].item()\n\ns_vec = (v * w).sum()\n"
        "print(s_loop, s_vec.item())",
  hinweiskette=True)
