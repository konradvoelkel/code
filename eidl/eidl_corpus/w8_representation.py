"""Welt 8 – Representation Learning: Autoencoder, VAE, word2vec, latente Räume, Graphen (Kap. 14–18).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel und Daten sind
aus der früheren Fassung übernommen; die steht in der Git-Geschichte. Neu geprüft werden 8.2 und 8.6
(Maßstab Punkt 6: Code statt Etikett).
"""
import numpy as np

from . import T, aufrufbar, fehlertext, gefordert, nachgerechnet, tensor_wie, to_np

W = "8 Representation Learning"


def _check_ae(ns, d):
    # Der Grader schickt X selbst durch Encoder und Decoder. Vorher bestanden drei behauptete Zahlen
    # ohne jedes Netz, und `loss_start` konnte die Hürde beliebig senken (Grader-Durchgang 001).
    encode = aufrufbar(ns, "encode", "schickt X selbst durch den Encoder")
    decode = aufrufbar(ns, "decode", "schickt den Code selbst durch den Decoder")
    gefordert(ns, "loss_start", "loss_ende", "z_shape")
    X = np.asarray(d["X"], dtype=np.float64)
    Xt = tensor_wie(ns, d["X"])
    z = to_np(encode(Xt)).astype(np.float64)
    if z.shape != (16, 2):
        raise AssertionError(f"`encode(X)` gibt Shape {z.shape}, erwartet (16, 2) – der Flaschenhals ist zwei Zahlen breit")
    assert tuple(ns["z_shape"]) == (16, 2), f"latenter Code hat Shape {tuple(ns['z_shape'])}"
    rek = to_np(decode(encode(Xt))).astype(np.float64)
    if rek.shape != X.shape:
        raise AssertionError(f"`decode(encode(X))` gibt Shape {rek.shape}, erwartet {X.shape}")
    mse = float(((rek - X) ** 2).mean())
    l0 = float(to_np(ns["loss_start"]))
    l1 = nachgerechnet(ns["loss_ende"], mse, "loss_ende", rtol=0.25, atol=1e-4)
    assert l1 < 0.5 * l0, f"Rekonstruktionsfehler sinkt nicht genug: {l0:.3f} → {l1:.3f}"
    # Absoluter Riegel: zwei Zahlen je Punkt müssen den größten Teil der Streuung erklären. Sonst
    # genügte ein behauptetes `loss_start`, um die Hürde beliebig tief zu legen.
    erklaert = 1 - mse / float(X.var())
    assert erklaert > 0.9, (
        f"Die Rekonstruktion erklärt nur {100 * erklaert:.0f} % der Streuung der Daten, erwartet sind über 90 %. "
        f"Die Punkte liegen nahe einer Ebene, zwei Zahlen reichen also.")


T(id="8.1", welt=W, titel="Reichen zwei Zahlen je Punkt?",
  quelle="Kap. 14 (Autoencoder vs. PCA); assess autoencoder",
  lernziel="Du trainierst einen linearen Encoder 6 → 2 und einen Decoder 2 → 6 mit dem mittleren "
           "quadratischen Fehler. Die Daten liegen nahe einer Ebene, ein zweidimensionaler Code reicht.",
  skript="Kapitel 14 „Autoencoder“, Abschnitt „Loss-Funktion“",
  aufgabe="Die 16 Punkte in `X` haben je 6 Merkmale, liegen aber nahe einer Ebene. Reicht ein "
          "Flaschenhals aus zwei Zahlen, um sie fast verlustfrei zu rekonstruieren? Encoder 6 → 2 und "
          "Decoder 2 → 6 sind linear, ohne Aktivierungsfunktion.\n\n"
          "Ergänzen Sie, womit die Rekonstruktion verglichen wird. Geprüft wird `X` selbst durch "
          "Encoder und Decoder: Der Fehler muss unter die Hälfte fallen, und die Rekonstruktion muss "
          "über 90 % der Streuung von `X` erklären.",
  vorlage="torch.manual_seed(0)\nencode = torch.nn.Linear(6, 2)\ndecode = torch.nn.Linear(2, 6)\n\n"
          "def verlust():\n    rekonstruktion = decode(encode(X))\n"
          "    # die Rekonstruktion gegen das Ziel\n"
          "    return torch.nn.MSELoss()(rekonstruktion, ...)\n\nloss_start = verlust().item()\n"
          "parameter = (list(encode.parameters())\n"
          "             + list(decode.parameters()))\n"
          "opt = torch.optim.Adam(parameter, lr=0.1)\nfor epoch in range(25):\n    opt.zero_grad()\n"
          "    l = verlust()\n    l.backward()\n    opt.step()\nloss_ende = verlust().item()\n"
          "z_shape = tuple(encode(X).shape)\n"
          "print(round(loss_start, 3), round(loss_ende, 3))\n"
          "print(z_shape)",
  hinweise=["Ein Autoencoder hat kein eigenes Ziel wie ein `y`: Er soll seine Eingabe zurückgeben.",
            "`torch.nn.MSELoss()(rekonstruktion, X)`."],
  aufloesung="Ja: Der Fehler fällt von 2,03 auf 0,046, und die Rekonstruktion erklärt rund 97 % der "
             "Streuung. Weil die Daten nahe einer Ebene liegen, geht bei zwei Zahlen je Punkt fast "
             "nichts verloren.\n\n"
             "Linear, ohne Aktivierungsfunktion, findet der Autoencoder denselben Unterraum wie eine "
             "PCA. Wer den Flaschenhals so breit macht wie die Eingabe, bekommt einen winzigen Fehler "
             "und hat nichts gelernt: Das Netz bildet dann die Identität ab.",
  ops=["nn.Linear", "Adam", "mean"],
  signatur="X: (16, 6) -> encode, decode, loss_start: (), loss_ende: () – muss unter der Hälfte liegen, z_shape: Tupel (16, 2); der Grader schickt X selbst durch encode und decode",
  setup=lambda r: dict(X=r.normal(size=(16, 2)) @ r.normal(size=(2, 6)) + 0.05 * r.normal(size=(16, 6))),
  check=_check_ae,
  torch="torch.manual_seed(0)\nencode = torch.nn.Linear(6, 2)\ndecode = torch.nn.Linear(2, 6)\n\n"
        "def verlust():\n    rekonstruktion = decode(encode(X))\n"
        "    # die Rekonstruktion gegen das Ziel\n"
        "    return torch.nn.MSELoss()(rekonstruktion, X)\n\nloss_start = verlust().item()\n"
        "parameter = (list(encode.parameters())\n"
        "             + list(decode.parameters()))\n"
        "opt = torch.optim.Adam(parameter, lr=0.1)\nfor epoch in range(25):\n    opt.zero_grad()\n"
        "    l = verlust()\n    l.backward()\n    opt.step()\nloss_ende = verlust().item()\n"
        "z_shape = tuple(encode(X).shape)\n"
        "print(round(loss_start, 3), round(loss_ende, 3))\n"
        "print(z_shape)",
  hinweiskette=True)


def _check_denoise(ns, d):
    # Bis zum 27.11.2026 wurden `eingabe` und `ziel` verlangt, eine Wahl zwischen zwei Ausdruecken
    # (Massstab Punkt 6). Jetzt schreibt man den Loss, und die Pruefung ruft ihn mit einem eigenen
    # Netz auf: Steht das Rauschen beim Ziel statt in der Eingabe, sagt sie das.
    verlust = aufrufbar(ns, "verlust", "ruft ihn mit einem eigenen Netz auf")
    gefordert(ns, "rauschen")
    X = tensor_wie(ns, d["X"])
    eps = ns["rauschen"]
    if tuple(eps.shape) != tuple(X.shape):
        raise AssertionError(f"`rauschen` hat den Shape {tuple(eps.shape)}, erwartet {tuple(X.shape)} wie X.")
    sigma = float(to_np(eps).std())
    if abs(sigma - 0.3) >= 0.05:
        raise AssertionError(f"Das Rauschen hat die Stärke σ ≈ {sigma:.2f}, verlangt ist σ = 0.3.")

    def netz(z):
        return 0.5 * z

    def mse(a, b):
        return float(((to_np(a).astype(np.float64) - to_np(b).astype(np.float64)) ** 2).mean())

    soll, umgekehrt, ohne = mse(netz(X + eps), X), mse(netz(X), X + eps), mse(netz(X), X)
    try:
        ist = float(to_np(verlust(netz)))
    except Exception as e:  # noqa: BLE001 -- der Fehler gehoert als Rueckmeldung auf die Seite
        raise AssertionError(f"`verlust(netz)` bricht mit einem eigenen Netz ab: {fehlertext(e)}") from None
    if abs(ist - soll) <= 1e-5 * max(1.0, soll):
        return
    if abs(ist - umgekehrt) <= 1e-5 * max(1.0, umgekehrt):
        raise AssertionError("Das Rauschen steht beim Ziel statt in der Eingabe. So lernte das Netz, Rauschen zu "
                             "erzeugen: Hinein gehört das verrauschte Bild, verglichen wird mit dem sauberen.")
    if abs(ist - ohne) <= 1e-5 * max(1.0, ohne):
        raise AssertionError("Im Loss kommt das Rauschen nicht vor: Das Netz soll ein verrauschtes Bild "
                             "bekommen.")
    raise AssertionError(f"`verlust(netz)` ist {ist:.4f}; mit dem Rauschen in der Eingabe und dem sauberen Bild "
                         f"als Ziel ergibt sich {soll:.4f}.")


T(id="8.2", welt=W, titel="Wohin gehört das Rauschen?",
  quelle="Skript Kap. 14 Übung 2",
  lernziel="Das Rauschen kommt auf die Eingabe. Das saubere Bild ist das Ziel.",
  skript="Kapitel 14 „Autoencoder“, Abschnitt „Denoising Autoencoder“",
  aufgabe="Ein Denoising-Autoencoder soll aus einem verrauschten Bild das saubere zurückgewinnen. In "
          "`X` stehen 32 saubere Bilder mit 16 Pixeln, in `rauschen` Zufallszahlen der Stärke σ = "
          "0,3. Wo gehört das Rauschen im Loss hin: in das, was das Netz sieht, oder in das, womit "
          "verglichen wird?\n\n"
          "Ergänzen Sie den Loss. Geprüft wird er mit einem anderen Netz als dem im Editor.",
  vorlage="torch.manual_seed(0)\nrauschen = 0.3 * torch.randn(*X.shape)\n\ndef verlust(netz):\n"
          "    # Was sieht das Netz, womit wird verglichen?\n"
          "    return torch.nn.MSELoss()(netz(...), ...)\n\nnetz = torch.nn.Linear(16, 16)\n"
          "print(round(verlust(netz).item(), 3))",
  hinweise=["Das Netz soll aus dem Verrauschten das Saubere machen. Hinein geht also `X + rauschen`.",
            "`torch.nn.MSELoss()(netz(X + rauschen), X)`."],
  aufloesung="Das Rauschen gehört in die Eingabe, verglichen wird mit dem sauberen Bild: MSE(x, "
             "dec(enc(x + ε))), wie im Skript.\n\n"
             "Andersherum lernte das Netz, Rauschen zu erzeugen, und beides läuft ohne Fehlermeldung und "
             "mit plausiblem Loss durch. Der Sinn des Ganzen: Ein einzelner verrauschter Pixel darf die "
             "Rekonstruktion nicht kippen, also muss das Netz die Struktur der Bilder lernen, statt sie "
             "abzuschreiben.",
  ops=["randn", "+"],
  signatur="X: (32, 16) -> eingabe, ziel",
  setup=lambda r: dict(X=r.random(size=(32, 16))),
  check=_check_denoise,
  torch="torch.manual_seed(0)\nrauschen = 0.3 * torch.randn(*X.shape)\n\ndef verlust(netz):\n"
        "    # Was sieht das Netz, womit wird verglichen?\n"
        "    return torch.nn.MSELoss()(netz(X + rauschen), X)\n\nnetz = torch.nn.Linear(16, 16)\n"
        "print(round(verlust(netz).item(), 3))",
  hinweiskette=True)

T(id="8.3", welt=W, titel="Was kostet eine Abweichung im KL-Term?",
  quelle="Skript Kap. 15 Übung 1–2",
  lernziel="Der KL-Term ist 0.5·(μ² + σ² − ln σ² − 1). Bei (0, 1) ist er null, und beide Gradienten sind"
           " dort 0.",
  skript="Kapitel 15 „Variational Autoencoder“, Übung 1 bis 2",
  aufgabe="Der KL-Term des VAE ist 0,5·(μ² + σ² − ln σ² − 1), und bei (μ, σ) = (0, 1) ist er null. "
          "Was kostet mehr: ein um 2 verschobener Mittelwert, (2, 1), oder ein halb so breites σ, (0, "
          "½)?\n\n"
          "Ergänzen Sie den Term; `torch.log` ist der natürliche Logarithmus.",
  vorlage="def kl(mu, sigma):\n    return ...\n\n"
          "mu = torch.tensor(0.0, requires_grad=True)\n"
          "sigma = torch.tensor(1.0, requires_grad=True)\nk = kl(mu, sigma)\nk.backward()\n"
          "kl_01 = k.item()\ngrad_mu = mu.grad.item()\ngrad_sigma = sigma.grad.item()\n\n"
          "t = torch.tensor\nkl_21 = kl(t(2.0), t(1.0)).item()\nkl_0halb = kl(t(0.0), t(0.5)).item()\n"
          "print(kl_01, grad_mu, grad_sigma)\n"
          "print(kl_21, kl_0halb)",
  hinweise=["Zeichen für Zeichen: μ² ist `mu ** 2`, ln σ² ist `torch.log(sigma ** 2)`.",
            "`return 0.5 * (mu ** 2 + sigma ** 2 - torch.log(sigma ** 2) - 1)`."],
  aufloesung="Der verschobene Mittelwert kostet 2, das schmale σ nur 0,318. Genau ein Wert ist größer "
             "als 1, wie das Skript zur Kontrolle sagt. Bei (0, 1) sind beide Gradienten 0: Dort liegt "
             "das Minimum.\n\n"
             "Der Term zieht die latenten Wolken zur Standardnormalverteilung, ohne sie festzunageln. "
             "Ein verschobener Mittelwert wird quadratisch bestraft, ein zu schmales σ über den "
             "Logarithmus, und der wächst erst kurz vor σ = 0 richtig an.",
  ops=["log", "backward"],
  signatur="kl_01: (), kl_21: (), kl_0halb: (), grad_mu: (), grad_sigma: () – die beiden Gradienten an der Stelle (0, 1)",
  ref=lambda d: dict(kl_01=0.0, kl_21=2.0, kl_0halb=0.5 * (0.25 - np.log(0.25) - 1), grad_mu=0.0, grad_sigma=0.0),
  torch="def kl(mu, sigma):\n"
        "    return 0.5 * (mu ** 2 + sigma ** 2 - torch.log(sigma ** 2) - 1)\n\n"
        "mu = torch.tensor(0.0, requires_grad=True)\n"
        "sigma = torch.tensor(1.0, requires_grad=True)\nk = kl(mu, sigma)\nk.backward()\n"
        "kl_01 = k.item()\ngrad_mu = mu.grad.item()\ngrad_sigma = sigma.grad.item()\n\n"
        "t = torch.tensor\nkl_21 = kl(t(2.0), t(1.0)).item()\nkl_0halb = kl(t(0.0), t(0.5)).item()\n"
        "print(kl_01, grad_mu, grad_sigma)\n"
        "print(kl_21, kl_0halb)",
  hinweiskette=True)

T(id="8.4", welt=W, titel="Der Reparametrisierungstrick",
  quelle="Skript Kap. 15 Übung 3",
  lernziel="Mit y = μ + σ·ε gilt ∂y/∂μ = 1 und ∂y/∂σ = ε. Der Zufall steckt nur in ε.",
  skript="Kapitel 15 „Variational Autoencoder“, Abschnitt „Training“",
  aufgabe="Beim Reparametrisierungstrick wird y = μ + σ·ε gerechnet, und der Zufall steckt nur in ε. "
          "Was sind ∂y/∂μ und ∂y/∂σ? Schreiben Sie es auf, bevor PyTorch es ausrechnet; in `eps` "
          "stehen fünf Zufallszahlen.\n\n"
          "Ergänzen Sie die Rechnung für y.",
  vorlage="mu = torch.zeros(5, requires_grad=True)\n"
          "sigma = torch.ones(5, requires_grad=True)\n\n# der Zufall steckt nur in eps\ny = ...\n"
          "y.sum().backward()\n"
          "grad_mu, grad_sigma = mu.grad, sigma.grad\nprint(grad_mu)\nprint(grad_sigma)\n"
          "print(eps)",
  hinweise=["Eintrag für Eintrag: μ plus σ mal ε.",
            "`y = mu + sigma * eps`."],
  aufloesung="∂y/∂μ = 1 und ∂y/∂σ = ε: `grad_sigma` ist genau `eps`.\n\n"
             "Ohne den Trick stecken μ und σ in einer Zufallsziehung, und durch eine Ziehung führt kein "
             "Gradient; das fragt Übung 3 im Skript. Mit y = μ + σ·ε ist ε eine Eingabe wie jede andere, "
             "kein Parameter, und bekommt selbst keinen Gradienten.",
  ops=["randn", "detach", "backward"],
  signatur="ε: (5,) -> grad_mu, grad_sigma",
  setup=lambda r: dict(eps=r.normal(size=5)),
  ref=lambda d: dict(grad_mu=np.ones(5), grad_sigma=d["eps"]),
  torch="mu = torch.zeros(5, requires_grad=True)\n"
        "sigma = torch.ones(5, requires_grad=True)\n\n# der Zufall steckt nur in eps\n"
        "y = mu + sigma * eps\ny.sum().backward()\n"
        "grad_mu, grad_sigma = mu.grad, sigma.grad\nprint(grad_mu)\nprint(grad_sigma)\n"
        "print(eps)",
  hinweiskette=True)

T(id="8.5", welt=W, titel="Wie viele Skip-gram-Paare hat ein Satz?",
  quelle="Skript Kap. 16 Übung 1",
  lernziel="Bei Fenstergröße S = 2 bekommen Token am Satzrand weniger Kontext.",
  skript="Kapitel 16 „Wortvektoren: word2vec“, Übung 1",
  aufgabe="Skip-gram fragt, welche Wörter um ein Wort herum stehen. Für den Satz „der hund bellt laut "
          "im garten“ und die Fenstergröße S = 2: Wie viele Paare (Kontextwort, Zielwort) entstehen, "
          "und wie viele davon hat „bellt“? Zählen Sie zuerst von Hand.\n\n"
          "Ergänzen Sie die Bedingung, die das Zielwort selbst auslässt.",
  vorlage="tokens = \"der hund bellt laut im garten\".split()\nS = 2\npaare = []\n"
          "for i, ziel in enumerate(tokens):\n"
          "    # das Fenster, am Satzrand abgeschnitten\n    links = max(0, i - S)\n"
          "    rechts = min(len(tokens), i + S + 1)\n    for j in range(links, rechts):\n"
          "        # das Zielwort selbst gehört nicht dazu\n        if ...:\n"
          "            paare.append((tokens[j], ziel))\n\nanzahl = len(paare)\n"
          "fuer_bellt = [z for _, z in paare].count(\"bellt\")\n"
          "print(anzahl, fuer_bellt)",
  hinweise=["Ausgelassen wird die Stelle j, an der das Zielwort selbst steht, also j = i.",
            "`if j != i:`."],
  aufloesung="18 Paare, 4 davon für „bellt“. „bellt“ hat links und rechts je zwei Nachbarn, „der“ am "
             "Satzanfang nur die zwei rechts.\n\n"
             "Am Satzrand bekommen Wörter weniger Kontext, und bei kurzen Texten macht das den "
             "Unterschied. Das Zählen der Paare ist die ganze Vorverarbeitung von word2vec im Kleinen.",
  ops=["Python-Listen"],
  signatur="paare: Liste von (Kontext, Ziel); geprüft werden anzahl: int und fuer_bellt: int",
  ref=lambda d: dict(anzahl=18, fuer_bellt=4),
  torch="tokens = \"der hund bellt laut im garten\".split()\nS = 2\npaare = []\n"
        "for i, ziel in enumerate(tokens):\n"
        "    # das Fenster, am Satzrand abgeschnitten\n    links = max(0, i - S)\n"
        "    rechts = min(len(tokens), i + S + 1)\n    for j in range(links, rechts):\n"
        "        # das Zielwort selbst gehört nicht dazu\n        if j != i:\n"
        "            paare.append((tokens[j], ziel))\n\nanzahl = len(paare)\n"
        "fuer_bellt = [z for _, z in paare].count(\"bellt\")\n"
        "print(anzahl, fuer_bellt)",
  hinweiskette=True)

def _check_embedding(ns, d):
    # Bis zum 27.11.2026 wurde `gleich = True` verlangt, und das bestand auch hingeschrieben, ohne dass
    # gerechnet wurde (Massstab Punkt 6). Jetzt muss `per_matmul` als Matrixprodukt entstehen und die
    # Zeilen der Gewichtsmatrix liefern, die zu `idx` gehoeren.
    gefordert(ns, "emb", "per_matmul", "n_param_gross")
    W = to_np(ns["emb"].weight).astype(np.float64)
    soll = W[np.asarray(d["idx"])]
    pm = ns["per_matmul"]
    if "Mm" not in type(getattr(pm, "grad_fn", None)).__name__:
        raise AssertionError("`per_matmul` soll als Matrixprodukt entstehen, mit `@` und der Gewichtsmatrix, "
                             "nicht durch Nachschlagen.")
    if to_np(pm).shape != soll.shape or not np.allclose(to_np(pm), soll, atol=1e-6):
        raise AssertionError(f"`per_matmul` hat den Shape {to_np(pm).shape} und soll die Zeilen 3 und 7 von "
                             f"`emb.weight` enthalten, Shape {soll.shape}.")
    n = float(to_np(ns["n_param_gross"]))
    if n != 50000 * 300:
        raise AssertionError(f"`n_param_gross` ist {n:.0f}. Gezählt wird ein Gewicht je Wort und Dimension.")


T(id="8.6", welt=W, titel="Ein Embedding als Matrixprodukt",
  quelle="Skript Kap. 16 Übung 3; assess word2vec (nn.Embedding)",
  lernziel="Zeile i der Matrix ist der Vektor von Wort i. Der Lookup ersetzt das Matrixprodukt.",
  skript="Kapitel 16 „Wortvektoren: word2vec“, Übung 3",
  aufgabe="Ein Embedding schlägt zu jeder Wortnummer eine Zeile seiner Gewichtsmatrix `emb.weight` "
          "nach. Ist das dasselbe wie ein Matrixprodukt mit One-Hot-Vektoren? Und wie viele Parameter "
          "hat ein Embedding für 50 000 Wörter mit 300 Dimensionen?\n\n"
          "Ergänzen Sie die Matrix im Produkt und die Parameterzahl. Rechnen Sie die Zahl nur aus: "
          "Angelegt wäre das große Embedding für den Browser zu groß.",
  vorlage="torch.manual_seed(0)\nemb = torch.nn.Embedding(10, 4)\nlookup = emb(idx)\n\n"
          "# je Wortnummer eine Zeile mit einer einzigen 1\n"
          "one_hot = torch.nn.functional.one_hot(idx, 10)\nper_matmul = one_hot.float() @ ...\n"
          "print(torch.allclose(lookup, per_matmul))\n\n# 50 000 Wörter, 300 Dimensionen\n"
          "n_param_gross = ...\n"
          "print(n_param_gross)",
  hinweise=["Multipliziert wird mit der Gewichtsmatrix des Embeddings. Für die große Zahl: ein Gewicht "
            "je Wort und Dimension.",
            "`one_hot.float() @ emb.weight` und `n_param_gross = 50000 * 300`."],
  aufloesung="Beides ist dasselbe, `True`: Eine One-Hot-Zeile mit der 1 an Stelle i holt aus der Matrix "
             "genau Zeile i heraus, und Zeile i ist der Vektor von Wort i. Das große Embedding hat 15 "
             "000 000 Parameter.\n\n"
             "Den Unterschied macht die Praxis: Als Matrixprodukt wären es 15 Millionen Multiplikationen "
             "je Wort, davon 14 999 700 mit einer Null. Darum schlägt man nach.",
  ops=["nn.Embedding", "one_hot", "@"],
  signatur="gleich: bool, n_param_gross: int",
  setup=lambda r: dict(idx=np.array([3, 7])),
  check=_check_embedding,
  torch="torch.manual_seed(0)\nemb = torch.nn.Embedding(10, 4)\nlookup = emb(idx)\n\n"
        "# je Wortnummer eine Zeile mit einer einzigen 1\n"
        "one_hot = torch.nn.functional.one_hot(idx, 10)\n"
        "per_matmul = one_hot.float() @ emb.weight\n"
        "print(torch.allclose(lookup, per_matmul))\n\n# 50 000 Wörter, 300 Dimensionen\n"
        "n_param_gross = 50000 * 300\n"
        "print(n_param_gross)",
  hinweiskette=True)

T(id="8.7", welt=W, titel="Welcher Nachbar ist der nächste?",
  quelle="Skript Kap. 17 Übung 1",
  lernziel="KÖNIG − MANN + FRAU ergibt (2, 3). Welcher Nachbar der nächste ist, hängt vom Maß ab.",
  skript="Kapitel 17 „Latente Räume geometrisch“, Abschnitt „Arithmetik im Latent Space“",
  aufgabe="KÖNIG − MANN + FRAU ergibt einen Vektor. Welcher der drei Kandidaten in `kandidaten` liegt "
          "ihm am nächsten? Das hängt davon ab, womit man misst: Der Kosinus sieht nur die Richtung, "
          "der euklidische Abstand auch die Länge. Sehen Sie sich die Kandidaten an und sagen Sie "
          "vorher, ob beide Maße denselben wählen.\n\n"
          "Ergänzen Sie den euklidischen Abstand.",
  vorlage="ergebnis = koenig - mann + frau\nprint(ergebnis)\nprint(kandidaten)\n\n"
          "F = torch.nn.functional\n# Kosinus je Zeile: der größte gewinnt\n"
          "kos = F.cosine_similarity(kandidaten,\n"
          "                          ergebnis.unsqueeze(0))\n"
          "naechster_kosinus = kos.argmax().item()\n\n# Abstand je Zeile, mit .norm(dim=1)\n"
          "abstand = ...\n"
          "naechster_euklid = abstand.argmin().item()\n"
          "print(naechster_kosinus, naechster_euklid)",
  hinweise=["Der Abstand ist die Länge des Differenzvektors zwischen Kandidat und Ergebnis.",
            "`abstand = (kandidaten - ergebnis).norm(dim=1)`."],
  aufloesung="Das Ergebnis ist (2, 3). Der Kosinus wählt Kandidat 0, (4, 6): Er zeigt genau in dieselbe "
             "Richtung, ist aber doppelt so lang. Der euklidische Abstand wählt Kandidat 1, (2, 2), der "
             "am dichtesten liegt.\n\n"
             "Die beiden Maße antworten verschieden, wie das Skript zur Kontrolle festhält. Bei "
             "Wortvektoren nimmt man fast immer den Kosinus.",
  ops=["-", "+", "Normieren", "argmax/argmin"],
  signatur="ergebnis: (2,), naechster_kosinus: int, naechster_euklid: int",
  setup=lambda r: dict(koenig=np.array([4., 2]), mann=np.array([3., 0]), frau=np.array([1., 1]), kandidaten=np.array([[4., 6], [2, 2], [0, 4]])),
  ref=lambda d: dict(ergebnis=np.array([2., 3.]), naechster_kosinus=0, naechster_euklid=1),
  torch="ergebnis = koenig - mann + frau\nprint(ergebnis)\nprint(kandidaten)\n\n"
        "F = torch.nn.functional\n# Kosinus je Zeile: der größte gewinnt\n"
        "kos = F.cosine_similarity(kandidaten,\n"
        "                          ergebnis.unsqueeze(0))\n"
        "naechster_kosinus = kos.argmax().item()\n\n# Abstand je Zeile, mit .norm(dim=1)\n"
        "abstand = (kandidaten - ergebnis).norm(dim=1)\n"
        "naechster_euklid = abstand.argmin().item()\n"
        "print(naechster_kosinus, naechster_euklid)",
  hinweiskette=True)

T(id="8.8", welt=W, titel="Ein Weg zwischen zwei Vektoren",
  quelle="Skript Kap. 17 Übung 2; Kap. 13/14 (latent interpolation)",
  lernziel="Du rechnest (1−t)·a + t·b für t = 0, 0.5 und 1 in einem Broadcast.",
  skript="Kapitel 17 „Latente Räume geometrisch“, Abschnitt „Interpolation und Superposition“",
  aufgabe="Zwischen MANN = (3, 0) in `a` und FRAU = (1, 1) in `b` liegen die Punkte (1 − t)·a + t·b. "
          "Alle drei für t = 0, 0,5 und 1 sollen in einer Rechnung entstehen, ohne Schleife. Welchen "
          "Shape muss t dafür haben?\n\n"
          "Ergänzen Sie ihn.",
  vorlage="t = torch.linspace(0, 1, 3)\n"
          "# t als Spalte, damit es gegen a und b passt\nt = t.reshape(...)\n"
          "pfad = (1 - t) * a + t * b\n"
          "print(pfad)",
  hinweise=["Broadcasting vergleicht die Shapes von hinten: (3,) gegen (2,) passt nicht, eine Achse der "
            "Länge 1 wird gedehnt.",
            "`t.reshape(3, 1)`."],
  aufloesung="(3, 1), eine Spalte. Gegen Vektoren der Länge 2 wird die Achse der Länge 1 gedehnt, und "
             "jede Zeile von `pfad` ist ein Punkt: (3, 0), (2, 0,5), (1, 1). Mit dem Shape (3,) gäbe es "
             "einen Fehler, weil 3 und 2 nicht zusammenpassen.\n\n"
             "Jeder Punkt auf dem Weg lässt sich dekodieren. Beim Dekodieren eines Zwischenpunkts kommt "
             "laut Skript aber entweder das eine Token heraus oder das andere, nichts dazwischen.",
  ops=["linspace", "Broadcasting"],
  signatur="pfad: (3, 2)",
  setup=lambda r: dict(a=np.array([3., 0]), b=np.array([1., 1])),
  ref=lambda d: dict(pfad=np.array([[3., 0], [2, 0.5], [1, 1]])),
  torch="t = torch.linspace(0, 1, 3)\n"
        "# t als Spalte, damit es gegen a und b passt\nt = t.reshape(3, 1)\n"
        "pfad = (1 - t) * a + t * b\n"
        "print(pfad)",
  hinweiskette=True)

T(id="8.9", welt=W, titel="Ein Schritt Message Passing",
  quelle="Kap. 18 (Representation Learning auf Graphen)",
  lernziel="Ein Schritt ist H' = D⁻¹·(A + I)·H, also für jeden Knoten das Mittel über seine Nachbarn und"
           " sich selbst.",
  skript="Kapitel 18 „Representation Learning und Graphen“, Abschnitt „Graph Neural Networks“",
  aufgabe="Ein Schritt Message Passing ersetzt jeden Knotenvektor durch das Mittel aus ihm selbst und "
          "seinen Nachbarn: H_neu = D⁻¹·(A + I)·H. Mit D⁻¹ zu multiplizieren heißt, jede Zeile von A "
          "+ I durch ihre Summe zu teilen. Was kommt für Knoten 1 heraus, der nur mit Knoten 0 "
          "verbunden ist?\n\n"
          "Ergänzen Sie die Zeilensummen.",
  vorlage="print(A)\nAh = A + torch.eye(4)\n"
          "# die Summe jeder Zeile, als Spalte (4, 1)\ngrade = Ah.sum(dim=..., keepdim=...)\n"
          "H_neu = (Ah / grade) @ H\n\n"
          "# Knoten 1 ist nur mit Knoten 0 verbunden\nprint(H_neu[1])\n"
          "print((H[0] + H[1]) / 2)",
  hinweise=["Summiert wird jede Zeile über ihre Spalten, also entlang Achse 1; `keepdim=True` lässt den "
            "Shape (4, 1) stehen.",
            "`Ah.sum(dim=1, keepdim=True)`."],
  aufloesung="Knoten 1 bekommt das Mittel aus sich selbst und Knoten 0, (H₀ + H₁)/2: Die beiden letzten "
             "Zeilen der Ausgabe stimmen überein.\n\n"
             "A·H sammelt die Nachbarn ein. Die Schleife A + I hält den eigenen Vektor fest; ohne sie "
             "vergäße jeder Knoten ihn in jeder Schicht. Und das Teilen durch den Grad hält die Vektoren "
             "gut vernetzter Knoten klein, ohne es wüchsen sie mit jeder Schicht weiter an. Ohne "
             "`keepdim=True` teilte PyTorch jede Spalte statt jeder Zeile, ohne Fehlermeldung.",
  ops=["eye", "sum(axis, keepdim)", "@"],
  signatur="A: (4, 4), H: (4, 3) -> H_neu: (4, 3)",
  setup=lambda r: dict(A=np.array([[0, 1, 1, 0], [1, 0, 0, 0], [1, 0, 0, 1], [0, 0, 1, 0]], np.float32), H=r.normal(size=(4, 3))),
  ref=lambda d: (lambda Ah: dict(H_neu=(Ah / Ah.sum(1, keepdims=True)) @ d["H"]))(d["A"] + np.eye(4)),
  torch="print(A)\nAh = A + torch.eye(4)\n"
        "# die Summe jeder Zeile, als Spalte (4, 1)\ngrade = Ah.sum(dim=1, keepdim=True)\n"
        "H_neu = (Ah / grade) @ H\n\n"
        "# Knoten 1 ist nur mit Knoten 0 verbunden\nprint(H_neu[1])\n"
        "print((H[0] + H[1]) / 2)",
  hinweiskette=True)
