"""Inventar aller gesichteten Aufgaben aus den EiDL-Quellen und ihre Abbildung auf den Coding-Korpus.

Art:
  code     – Programmieraufgabe im Original
  rechnen  – Rechenaufgabe (von Hand), als Coding-Step numerisch nachrechenbar
  beweis   – Beweis/Begründung: bleibt Text/MC, oft mit numerischer Probe als Coding-Step
  zeichnen – Handzeichnung/Plot
  setup    – Installation/Umgebung
  konzept  – Freitext/Konzeptfrage ohne Rechnung
"""

QUELLEN = [
    # (Quelle, Aufgabe, Art, Kurzbeschreibung, Task-IDs, Bemerkung)
    ("Blatt 0", "Beweisaufgabe 1", "beweis", "Skalarprodukt symmetrisch, bilinear, positiv definit", ["0.2"], "numerische Probe möglich, Beweis als Text"),
    ("Blatt 0", "Beweisaufgabe 2", "beweis", "Existenz eines orthogonalen Vektors in R²", ["0.4"], ""),
    ("Blatt 0", "Beweisaufgabe 3", "beweis", "Eigenschaften der Länge", ["0.5"], ""),
    ("Blatt 1", "Aufgabe 1", "beweis", "v·w = cos∠(v, w) für Einheitsvektoren", ["0.6"], "numerische Probe"),
    ("Blatt 1", "Aufgabe 2", "zeichnen", "Kosinus von −2π bis 2π zeichnen", [], "Plot – futurecoder zeigt nur Text; matplotlib in Pyodide wäre möglich, aber nicht im Runner-UI"),
    ("Blatt 1", "Aufgabe 3", "rechnen", "v = (4, 3), w = (3, 4): Längen, normierte Vektoren, Winkel", ["0.5", "0.6"], "Zeichnung entfällt"),
    ("Blatt 1", "Aufgabe 4", "beweis", "Projektion (v·w̃)w̃", ["0.7"], ""),
    ("Blatt 1", "Aufgabe 4b", "rechnen", "Gerade w·x + b = 0, Aktivierungen, Abstände, Skalierung ×10", ["0.8"], ""),
    ("Blatt 1", "Aufgabe 5", "code", "hadamard(v, w)", ["0.1"], ""),
    ("Blatt 1", "Aufgabe 6", "code", "scalprod(v, w) entlang der ersten Achse", ["0.2", "0.10"], ""),
    ("Blatt 1", "Aufgabe 7", "code", "isOrthogonal(v, w)", ["0.3"], ""),
    ("Blatt 1", "Aufgabe 8", "code", "getOrthogonal(v)", ["0.4"], ""),
    ("Blatt 1", "Aufgabe 9", "code", "getNormalRandomPlanar()", ["0.9"], ""),
    ("Blatt 1", "Aufgabe 10", "code", "Zufallsvektoren, Ursprungsgerade, Vorzeichen von v·w plotten", ["0.9", "2.11"], "Rechenteil abgedeckt, Plot nicht"),
    ("Blatt 2", "Aufgabe 1", "code", "Perzeptron train(x, y) / infer(x) mit NumPy", ["2.2", "2.6"], ""),
    ("Blatt 2", "Aufgabe 2", "code", "Synthetische Daten generieren", ["2.6", "2.7"], "Datengenerator im Bundle (ohne scikit-learn)"),
    ("Blatt 2", "Aufgabe 3", "code", "Train-Test-Split, Fehlerquote", ["2.7"], ""),
    ("Blatt 2", "Aufgabe 4", "code", "Iris setosa vs. versicolor", ["2.8"], "Iris-CSV im Bundle"),
    ("Blatt 3", "Aufgabe 1", "rechnen", "Schwache Ableitung von max(0, x)", ["4.4"], ""),
    ("Blatt 3", "Aufgabe 2", "rechnen", "∂/∂w_j (w·x)", ["4.1"], ""),
    ("Blatt 3", "Aufgabe 2b", "rechnen", "∇(1 − w·x)², finite Differenzen", ["4.1", "4.2"], ""),
    ("Blatt 3", "Aufgabe 3", "rechnen", "Ableitung von max(0, (1−2y) w·x)", ["4.5"], ""),
    ("Blatt 3", "Aufgabe 4", "beweis", "Perzeptron-Update klassifiziert x irgendwann richtig", ["2.5"], "numerische Probe, Argument als Text"),
    ("Blatt 4", "Aufgabe 1", "setup", "PyTorch installieren, Beschleuniger prüfen", [], "entfällt im Browser (dort kein CUDA/MPS); ersetzt durch Hinweis auf DEV=PYTHON"),
    ("Blatt 4", "Aufgabe 2", "code", "Perzeptron in PyTorch: heaviside, perceptron_loss, perceptron_infer, optimizer_step, make_moons", ["2.1", "2.2", "2.3", "2.7", "2.9"], ""),
    ("Blatt 5", "Aufgabe 1", "beweis", "σ′ = σ(x)σ(−x)", ["3.2", "3.3"], "numerische Probe per Autograd"),
    ("Blatt 5", "Aufgabe 1b", "rechnen", "L′(z) = σ(z) − y, Updateregel der log. Regression", ["3.10", "3.11"], ""),
    ("Blatt 5", "Aufgabe 2", "rechnen", "Softmax von u, v, w (inkl. −31000)", ["3.4", "3.5"], ""),
    ("Blatt 5", "Aufgabe 3", "rechnen", "Binäre Softmax = Sigmoid", ["3.6"], ""),
    ("Blatt 5", "Aufgabe 4", "beweis", "D(q‖p) = BCE(q, p) − H(q)", ["3.7"], ""),
    ("Blatt 5", "Aufgabe 5", "rechnen", "Gradient, Jacobi-Matrix, Richtungsableitung der Eierkartonfläche", ["4.11", "4.12"], ""),
    ("Skript Kap. 1", "Übung", "rechnen", "Precision/Recall (Rissdetektor)", ["3.12"], ""),
    ("Skript Kap. 2", "Übung", "rechnen", "Aktivierungen und Abstände, Skalierung", ["0.8"], ""),
    ("Skript Kap. 3", "Übung", "rechnen", "Ein Schritt Perzeptronregel; Anzahl Schritte", ["2.4", "2.5"], ""),
    ("Skript Kap. 5", "Übung", "rechnen", "Shapes: @, sum(dim), unsqueeze, Broadcasting; NCHW/Flatten", ["1.2", "1.3"], ""),
    ("Skript Kap. 6", "Übung", "beweis", "σ(−x) = 1 − σ(x), σ′, Odds", ["3.2", "3.3", "3.13"], ""),
    ("Skript Kap. 7", "Übung", "rechnen", "BCE, Entropie, KL", ["3.7"], ""),
    ("Skript Kap. 8", "Übung", "rechnen", "Gradient von (1 − w·x)², Schritt ins Minimum", ["4.1", "4.3"], ""),
    ("Skript Kap. 9", "Übung", "rechnen", "Backprop durch zwei ReLUs", ["4.6"], ""),
    ("Skript Kap. 10", "Übung", "konzept", "Einfrieren, geteilte Gewichte, DataLoader mit vergessenem get_worker_info", ["4.8", "4.9"],
     "Übung 3 ist am 14.11.2026 dazugekommen und bleibt außen vor: sie fragt, wie viele verschiedene Bilder "
     "vier Worker-Prozesse mit derselben Saat liefern. In Pyodide gibt es keine Worker-Prozesse (der Build "
     "setzt PARALLEL=0, DEV=PYTHON), also lässt sich genau das nicht nachstellen"),
    ("Skript Kap. 11", "Übung", "rechnen", "Totes ReLU-Neuron", ["4.13"], ""),
    ("Skript Kap. 12", "Übung", "rechnen", "AND/NAND-Perzeptron", ["2.10", "5.3"], ""),
    ("Skript Kap. 13", "Übung", "rechnen", "Stufe aus Sigmoiden, Dreieck/Trapez aus ReLUs, Minimal-Norm-Interpolation", ["5.6", "5.7", "5.8"], ""),
    ("Skript Kap. 14", "Übung", "rechnen", "Parameterzahl Autoencoder; Denoising", ["6.9", "8.2"], ""),
    ("Skript Kap. 15", "Übung", "rechnen", "KL-Term des VAE, Reparametrisierung", ["8.3", "8.4"], ""),
    ("Skript Kap. 16", "Übung", "rechnen", "Skip-gram-Paare, CBOW vs. Skip-gram, Embedding-Parameter", ["8.5", "8.6"], "CBOW/Skip-gram-Frage (2) ist Konzept"),
    ("Skript Kap. 17", "Übung", "rechnen", "Wortarithmetik, Interpolation", ["8.7", "8.8"], ""),
    ("Skript Kap. 19", "Übung", "rechnen", "RNN-Gedächtnis für u = 0,5 / 0,1 / 0,9", ["9.1"], ""),
    ("Skript Kap. 20", "Übung", "rechnen", "Attention-Gewichte, Positionsembeddings", ["9.4", "9.7"], ""),
    ("Skript Kap. 21", "Übung", "rechnen", "1D-Faltung, Max-Pooling, Shape-Rechnung CNN", ["7.1", "7.2", "7.3"], ""),
    ("Skript Kap. 24", "Übung", "konzept", "Rezept für Leserbrief-Klassifikation", [], "Freitext/MC"),
    ("Skript Kap. 25", "Übung", "rechnen", "Temperatur-Softmax, Distillation Loss", ["10.1", "10.2"], ""),
    ("Skript Kap. 26", "Übung", "rechnen", "SGD vs. Momentum", ["6.4"], ""),
    ("Skript Kap. 27", "Übung", "rechnen", "FGSM", ["10.3"], ""),
    ("Notebook VL 11 Backprop", "§1–§6", "code", "Forward/Backward, grad_fn, SGD mit no_grad, Freezing, geteilte Gewichte", ["4.7", "4.8", "4.9", "4.15"], "§2 grad_fn seit dem 20.11.2026 als 4.15"),
    ("Notebook nn-by-hand", "Boolesche Funktionen, x², Polarisation", "code", "Netze von Hand", ["5.2", "5.4", "5.5"], ""),
    ("Notebook VL 10 Faltung", "1d/2d Faltung, Pooling", "code", "Gauß-Filter, Kanten, Pooling", ["7.2", "7.5", "7.6"], "ASML-CSV/Bild müssten gebündelt werden"),
    ("Notebook latent-classifier", "Blatt 11", "code", "BERT-Embeddings + MLP, Saliency", [], "außerhalb Browser: vortrainiertes BERT (165 MB) – nur der MLP-Teil (6.6/6.7) ist abbildbar"),
    ("Notebook VL 11 llama.cpp", "LLMs benutzen", "code", "Lokales LLM", [], "außerhalb Browser"),
]
