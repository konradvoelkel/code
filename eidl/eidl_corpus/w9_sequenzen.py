"""Welt 9 – Sequenzen: RNN, LSTM, Attention, Transformer-Bausteine (Kap. 19/20).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel, Daten und
Prüfung sind aus der früheren Fassung übernommen; die steht in der Git-Geschichte.
"""
import numpy as np

from . import T

W = "9 Sequenzen & Attention"


def _rnn_ref(u):
    h, out = 0.0, []
    for x in (1, 0, 0):
        h = np.tanh(x + u * h)
        out.append(h)
    return out


def _rnn_batch_ref(d):
    h = np.zeros((4, 6))
    for t in range(5):
        h = np.tanh(d["X"][:, t] @ d["W_xh"] + h @ d["W_hh"])
    return h


def _sm(z, axis=-1):
    e = np.exp(z - z.max(axis, keepdims=True))
    return e / e.sum(axis, keepdims=True)


T(id="9.1", welt=W, titel="Wie lange erinnert sich ein RNN?",
  quelle="Skript Kap. 19 Übung",
  lernziel="Die Zelle rechnet h_t = tanh(w·x_t + u·h_(t−1)). Wie schnell der Zustand abklingt, hängt an u.",
  skript="Kapitel 19 „Recurrent Neural Networks“, Übung 1 bis 2",
  aufgabe="Eine RNN-Zelle h_t = tanh(w·x_t + u·h_(t−1)) mit w = 1 bekommt die Folge x = (1, 0, 0) und "
          "startet bei h₀ = 0. Wie viel ist von der 1 nach drei Schritten noch übrig, bei u = 0,5, "
          "0,1 und 0,9?\n\n"
          "Ergänzen Sie den Ausdruck im tanh. Die drei Verläufe stehen danach als Zeilen in "
          "`verlaeufe`.",
  vorlage="def verlauf(u, w=1.0):\n    h, hs = torch.tensor(0.0), []\n    for x in [1.0, 0.0, 0.0]:\n"
          "        # die Zelle: tanh(w·x + u·h)\n        h = torch.tanh(...)\n        hs.append(h)\n"
          "    return torch.stack(hs)\n\nus = (0.5, 0.1, 0.9)\n"
          "verlaeufe = torch.stack([verlauf(u) for u in us])\n"
          "print(verlaeufe)",
  hinweise=["Die Formel aus der Frage Zeichen für Zeichen, mit `w`, `x`, `u` und dem alten `h`.",
            "`h = torch.tanh(w * x + u * h)`."],
  aufloesung="Nach dem ersten Schritt ist h₁ = tanh(1) ≈ 0,76 für jedes u. Danach ist die Eingabe 0, und "
             "jeder Schritt multipliziert nur noch mit u: Nach drei Schritten bleiben 0,18 bei u = 0,5, "
             "0,0076 bei u = 0,1 und 0,49 bei u = 0,9.\n\n"
             "Der Hidden State ist das ganze Gedächtnis des Netzes. Die Backpropagation through time "
             "multipliziert genau diesen Faktor immer wieder, daraus entstehen verschwindende oder "
             "explodierende Gradienten. Dagegen gibt es das LSTM (9.3).",
  ops=["tanh", "Schleife", "stack"],
  signatur="u ∈ {0.5, 0.1, 0.9} -> verlaeufe: (3, 3)",
  ref=lambda d: dict(verlaeufe=np.array([_rnn_ref(u) for u in (0.5, 0.1, 0.9)])),
  torch="def verlauf(u, w=1.0):\n    h, hs = torch.tensor(0.0), []\n    for x in [1.0, 0.0, 0.0]:\n"
        "        # die Zelle: tanh(w·x + u·h)\n        h = torch.tanh(w * x + u * h)\n"
        "        hs.append(h)\n    return torch.stack(hs)\n\nus = (0.5, 0.1, 0.9)\n"
        "verlaeufe = torch.stack([verlauf(u) for u in us])\n"
        "print(verlaeufe)",
  hinweiskette=True)

T(id="9.2", welt=W, titel="Ein RNN über einen ganzen Batch",
  quelle="Kap. 19; assess rnn (batch_first, Shapes)",
  lernziel="Du gehst eine Eingabe (B, T, d) Schritt für Schritt durch. Der letzte Hidden State hat den Shape (B, h).",
  skript="Kapitel 19 „Recurrent Neural Networks“, Abschnitt „RNNs“",
  aufgabe="`X` enthält 4 Sequenzen mit je 5 Zeitschritten zu 3 Merkmalen, Shape (4, 5, 3). Die Zelle "
          "h_t = tanh(x_t·W_xh + h_(t−1)·W_hh) soll alle vier Sequenzen zugleich durchlaufen. Welche "
          "Achse ist die Zeit, und welchen Shape hat das Stück, das in einem Schritt in die Zelle "
          "geht?\n\n"
          "Ergänzen Sie dieses Stück.",
  vorlage="h = torch.zeros(4, 6)\nfor t in range(X.shape[1]):\n"
          "    # Zeitschritt t aus allen vier Sequenzen\n    x_t = ...\n"
          "    h = torch.tanh(x_t @ W_xh + h @ W_hh)\nh_T = h\n"
          "print(x_t.shape, h_T.shape)",
  hinweise=["Die Zeit ist Achse 1; aus Achse 0 werden alle Sequenzen genommen, mit `:`.",
            "`x_t = X[:, t]`."],
  aufloesung="Die Zeit ist Achse 1, und `X[:, t]` hat den Shape (4, 3): Zeitschritt t aus allen vier "
             "Sequenzen. Nach `@ W_xh` sind es (4, 6), genau wie `h @ W_hh`, und auch `h_T` hat am Ende "
             "den Shape (4, 6). Die Schleife läuft über die Zeit, nicht über die Beispiele.\n\n"
             "Vorsicht bei `torch.nn.LSTM`: Es erwartet voreingestellt die Zeit vorn, (seq, batch, "
             "feature). Erst `batch_first=True` stellt die Reihenfolge von hier her.",
  ops=["@", "tanh", "Slicing [:, t]"],
  signatur="X: (4, 5, 3), W_xh: (3, 6), W_hh: (6, 6) -> h_T: (4, 6)",
  setup=lambda r: dict(X=r.normal(size=(4, 5, 3)), W_xh=0.5 * r.normal(size=(3, 6)), W_hh=0.3 * r.normal(size=(6, 6))),
  rtol=1e-3,
  atol=1e-4,
  ref=lambda d: dict(h_T=_rnn_batch_ref(d)),
  torch="h = torch.zeros(4, 6)\nfor t in range(X.shape[1]):\n"
        "    # Zeitschritt t aus allen vier Sequenzen\n    x_t = X[:, t]\n"
        "    h = torch.tanh(x_t @ W_xh + h @ W_hh)\nh_T = h\n"
        "print(x_t.shape, h_T.shape)",
  hinweiskette=True)


def _lstm_ref(d):
    h, c = np.zeros((2, 4)), np.zeros((2, 4))
    sig = lambda z: 1 / (1 + np.exp(-z))
    for t in range(3):
        z = d["X"][:, t] @ d["Wx"] + h @ d["Wh"] + d["b"]
        i, f, g, o = sig(z[:, :4]), sig(z[:, 4:8]), np.tanh(z[:, 8:12]), sig(z[:, 12:])
        c = f * c + i * g
        h = o * np.tanh(c)
    return dict(h=h, c=c)


T(id="9.3", welt=W, titel="Eine LSTM-Zelle selbst schreiben",
  quelle="Kap. 19 (LSTM-Gates); assess rnn (nn.LSTM)",
  lernziel="Die Zelle hat die Gates i, f, g und o. Der Zellzustand ist c = f⊙c + i⊙g, die Ausgabe h = o⊙tanh(c).",
  skript="Kapitel 19 „Recurrent Neural Networks“, Abschnitt „Gated RNNs“",
  aufgabe="Eine LSTM-Zelle gewinnt ihre vier Gates i, f, g und o aus einem einzigen Matrixprodukt. "
          "Der Zellzustand wird c = f⊙c + i⊙g, die Ausgabe h = o⊙tanh(c); ⊙ ist das elementweise "
          "Produkt `*`. Was geschieht in einem Schritt mit c, und was nicht?\n\n"
          "Ergänzen Sie die Ausgabe h.",
  vorlage="h, c = torch.zeros(2, 4), torch.zeros(2, 4)\nfor t in range(3):\n"
          "    z = X[:, t] @ Wx + h @ Wh + b\n"
          "    # 16 Spalten: vier Blöcke i, f, g, o\n    i, f, g, o = z.chunk(4, dim=1)\n"
          "    i, f, o = i.sigmoid(), f.sigmoid(), o.sigmoid()\n    g = g.tanh()\n"
          "    c = f * c + i * g\n    h = ...\nprint(h)\n"
          "print(c)",
  hinweise=["h = o⊙tanh(c), mit dem neuen c aus der Zeile darüber.",
            "`h = o * torch.tanh(c)`."],
  aufloesung="Am Zellzustand passieren nur zwei Dinge: mal f, plus i⊙g. Keine Matrix fasst ihn an. Das "
             "Skript nennt das eine Skip Connection durch die Zeit: Mit f nahe 1 fließt c fast "
             "unverändert weiter, und sein Gradient mit ihm. Darin liegt die Antwort auf die "
             "verschwindenden Gradienten aus 9.1.\n\n"
             "Die Reihenfolge zählt: erst c, dann h, denn h braucht schon das neue c. Auf der rechten "
             "Seite von c steht dagegen noch das alte.",
  ops=["@", "sigmoid", "tanh", "chunk/Slicing"],
  signatur="X: (2, 3, 5) -> h, c: (2, 4)",
  setup=lambda r: dict(X=r.normal(size=(2, 3, 5)), Wx=0.4 * r.normal(size=(5, 16)), Wh=0.4 * r.normal(size=(4, 16)), b=0.1 * r.normal(size=16)),
  rtol=1e-3,
  atol=1e-4,
  ref=_lstm_ref,
  torch="h, c = torch.zeros(2, 4), torch.zeros(2, 4)\nfor t in range(3):\n"
        "    z = X[:, t] @ Wx + h @ Wh + b\n"
        "    # 16 Spalten: vier Blöcke i, f, g, o\n    i, f, g, o = z.chunk(4, dim=1)\n"
        "    i, f, o = i.sigmoid(), f.sigmoid(), o.sigmoid()\n    g = g.tanh()\n"
        "    c = f * c + i * g\n    h = o * torch.tanh(c)\nprint(h)\n"
        "print(c)",
  hinweiskette=True)

T(id="9.4", welt=W, titel="Attention-Gewichte von Hand",
  quelle="Skript Kap. 20 Übung 1–2",
  lernziel="`softmax(q·k)` gewichtet die Values. Die Gewichte summieren sich zu 1.",
  skript="Kapitel 20 „Transformer“, Übung 1 bis 2",
  aufgabe="Die Scores q·k = (2, 2, 0) in `scores` gewichten die Values (1, 3, 10) in `v`. Liegt die "
          "Ausgabe näher an 10, dem größten Value, oder näher an 2? Schätzen Sie es von Hand; e² ist "
          "etwa 7,39.\n\n"
          "Ergänzen Sie die gewichtete Summe.",
  vorlage="gewichte = torch.softmax(scores, dim=0)\n"
          "# die gewichtete Summe der Values, mit torch.dot\nausgabe = ...\nsumme = gewichte.sum()\n"
          "print(gewichte)\n"
          "print(ausgabe, summe)",
  hinweise=["Gewicht mal Value, aufsummiert: Das ist das Skalarprodukt der beiden Vektoren.",
            "`ausgabe = torch.dot(gewichte, v)`."],
  aufloesung="Bei 2,51: Die Gewichte sind rund 0,47, 0,47 und 0,06, und 0,47·1 + 0,47·3 + 0,06·10 ≈ 2,5. "
             "Die Gewichte summieren sich zu 1.\n\n"
             "Attention ist ein gewichteter Mittelwert, nicht mehr. Der dritte Value bekommt ein kleines "
             "Gewicht, aber nie genau 0, denn die Softmax liefert nie exakt 0. Trotzdem bleibt die "
             "Ausgabe weit unter 10, obwohl 10 der größte Value ist.",
  ops=["softmax", "dot"],
  signatur="gewichte: (3,), ausgabe: (), summe: () – muss 1 sein",
  setup=lambda r: dict(scores=np.array([2., 2, 0]), v=np.array([1., 3, 10])),
  ref=lambda d: (lambda a: dict(gewichte=a, ausgabe=a @ d["v"].astype(np.float64), summe=1.0))(_sm(d["scores"].astype(np.float64))),
  torch="gewichte = torch.softmax(scores, dim=0)\n"
        "# die gewichtete Summe der Values, mit torch.dot\nausgabe = torch.dot(gewichte, v)\n"
        "summe = gewichte.sum()\nprint(gewichte)\n"
        "print(ausgabe, summe)",
  hinweiskette=True)

T(id="9.5", welt=W, titel="Scaled Dot-Product Attention",
  quelle="Kap. 20 (Q, K, V)",
  lernziel="Du rechnest softmax(QKᵀ/√d)·V von Hand. Das Ergebnis muss der eingebauten Funktion entsprechen.",
  skript="Kapitel 20 „Transformer“, Abschnitt „Transformer technisch“",
  aufgabe="Attention ist softmax(Q·Kᵀ/√d)·V. `Q`, `K` und `V` haben den Shape (2, 4, 8): 2 Beispiele, "
          "4 Token, d = 8. Welchen Shape haben die Scores Q·Kᵀ, und welche Achsen von K muss das "
          "Transponieren dafür tauschen?\n\n"
          "Ergänzen Sie sie; `K.transpose(a, b)` tauscht die Achsen a und b. Das Ergebnis muss mit "
          "der eingebauten Funktion übereinstimmen.",
  vorlage="# Scores: Shape (2, 4, 4), ein Score je Key\n"
          "scores = Q @ K.transpose(...) / 8 ** 0.5\n"
          "# Softmax über die Keys, die letzte Achse\n"
          "von_hand = torch.softmax(scores, dim=-1) @ V\n\nF = torch.nn.functional\n"
          "eingebaut = F.scaled_dot_product_attention(Q, K, V)\nprint(scores.shape)\n"
          "print((von_hand - eingebaut).abs().max() < 1e-5)",
  hinweise=["Getauscht werden nur die letzten beiden Achsen, die Batch-Achse bleibt vorn. Negative "
            "Nummern zählen von hinten.",
            "`K.transpose(-2, -1)`."],
  aufloesung="Die Scores haben den Shape (2, 4, 4): je Beispiel für jede der 4 Queries ein Score je Key. "
             "Dafür tauscht das Transponieren nur die letzten beiden Achsen, Kᵀ hat den Shape (2, 8, 4).\n"
             "\n"
             "Drei Details entscheiden in dieser einen Zeile: das Transponieren; das Teilen durch √d, "
             "das die Scores klein hält, damit die Softmax nicht sättigt; und die Softmax über die "
             "letzte Achse, die Keys. Weichen eigene Rechnung und eingebaute Funktion ab, steckt der "
             "Fehler in einem der drei.",
  ops=["@", "transpose", "softmax", "scaled_dot_product_attention"],
  signatur="Q, K, V: (2, 4, 8) -> von_hand: (2, 4, 8), eingebaut: (2, 4, 8)",
  setup=lambda r: dict(Q=r.normal(size=(2, 4, 8)), K=r.normal(size=(2, 4, 8)), V=r.normal(size=(2, 4, 8))),
  rtol=1e-3,
  atol=1e-4,
  ref=lambda d: (lambda o: dict(von_hand=o, eingebaut=o))(_sm(d["Q"] @ d["K"].transpose(0, 2, 1) / np.sqrt(8)) @ d["V"]),
  torch="# Scores: Shape (2, 4, 4), ein Score je Key\n"
        "scores = Q @ K.transpose(-2, -1) / 8 ** 0.5\n"
        "# Softmax über die Keys, die letzte Achse\n"
        "von_hand = torch.softmax(scores, dim=-1) @ V\n\nF = torch.nn.functional\n"
        "eingebaut = F.scaled_dot_product_attention(Q, K, V)\nprint(scores.shape)\n"
        "print((von_hand - eingebaut).abs().max() < 1e-5)",
  hinweiskette=True)

T(id="9.6", welt=W, titel="Kein Blick in die Zukunft",
  quelle="Kap. 20 (Decoder, kein Blick in die Zukunft)",
  lernziel="Die obere Dreiecksmatrix geht auf −∞. Danach liegen alle Gewichte auf der Vergangenheit.",
  skript="Kapitel 20 „Transformer“, Abschnitt „Konkrete Modelle mit Transformern“",
  aufgabe="Ein Decoder sagt das nächste Token vorher und darf dabei nicht auf spätere Token schauen. "
          "In `S` stehen die Scores für 5 Token: Zeile i gehört zu Token i, Spalte j zu dem Token, "
          "auf das es schaut. Wie viele Gewichte bleiben in der ersten Zeile übrig, wie viele in der "
          "letzten?\n\n"
          "Ergänzen Sie die Bedingung für die verbotenen Einträge.",
  vorlage="maske = torch.ones(5, 5).tril()\nprint(maske)\n\n"
          "# verboten: wo die Maske 0 ist, die Zukunft\nverboten = ...\n"
          "S_maskiert = S.masked_fill(verboten, float(\"-inf\"))\n"
          "gewichte = torch.softmax(S_maskiert, dim=-1)\n"
          "print(gewichte)",
  hinweise=["Die Zukunft liegt oberhalb der Diagonale, und dort hat die Maske ihre Nullen.",
            "`verboten = maske == 0`."],
  aufloesung="In der ersten Zeile bleibt ein Gewicht, 1, in der letzten sind es fünf. Oberhalb der "
             "Diagonale steht nach der Softmax genau 0, denn e^(−∞) = 0. Eingesetzt wird −∞ und nicht 0: "
             "Eine 0 wäre ein Score wie jeder andere.\n\n"
             "Im Training sieht ein Decoder den ganzen Satz auf einmal. Ohne Maske könnte Position 2 auf "
             "Position 5 schauen und die Antwort abschreiben. GPT arbeitet decoder-only und braucht "
             "genau diese Maske.",
  ops=["triu/tril", "where", "softmax"],
  signatur="scores: (5, 5) -> gewichte: (5, 5) unteres Dreieck",
  setup=lambda r: dict(S=r.normal(size=(5, 5))),
  ref=lambda d: dict(gewichte=_sm(np.where(np.tril(np.ones((5, 5))) > 0, d["S"], -np.inf))),
  torch="maske = torch.ones(5, 5).tril()\nprint(maske)\n\n"
        "# verboten: wo die Maske 0 ist, die Zukunft\nverboten = maske == 0\n"
        "S_maskiert = S.masked_fill(verboten, float(\"-inf\"))\n"
        "gewichte = torch.softmax(S_maskiert, dim=-1)\n"
        "print(gewichte)",
  hinweiskette=True)

T(id="9.7", welt=W, titel="Positionen als Sinus und Kosinus",
  quelle="Skript Kap. 20 Übung 3 (warum Positionen?)",
  lernziel="Es gilt PE[t, 2i] = sin(t/10000^(2i/d)) und PE[t, 2i+1] = cos(t/10000^(2i/d)).",
  skript="Kapitel 20 „Transformer“, Übung 3",
  aufgabe="Attention kennt keine Reihenfolge; ein Transformer bekommt sie über Positionsembeddings: "
          "PE[t, 2i] = sin(t/10000^(2i/d)) und PE[t, 2i+1] = cos desselben Winkels, hier für 6 "
          "Positionen und d = 4. Bei d = 4 gibt es nur zwei Frequenzen für vier Spalten. Welche "
          "Spalten teilen sich einen Winkel?\n\n"
          "Ergänzen Sie, entlang welcher Achse sin und cos gestapelt werden, damit `reshape(6, 4)` "
          "sie abwechselnd ausliest.",
  vorlage="d = 4\n"
          "t = torch.arange(6).float().reshape(6, 1)\n# die Spaltennummern 2i: 0 und 2\n"
          "zwei_i = torch.arange(0, d, 2).float()\nfreq = 1 / 10000 ** (zwei_i / d)\nwinkel = t * freq\n"
          "\n# je Winkel sin und cos nebeneinander\n"
          "paare = torch.stack([torch.sin(winkel),\n"
          "                     torch.cos(winkel)], dim=...)\nPE = paare.reshape(6, 4)\n"
          "print(PE)",
  hinweise=["Gestapelt wird entlang einer neuen letzten Achse: Aus (6, 2) wird (6, 2, 2), je Winkel ein "
            "Paar.",
            "`dim=2`."],
  aufloesung="Die Spalten 0 und 1 teilen sich den Winkel t, die Spalten 2 und 3 den Winkel t/100. "
             "Gestapelt wird entlang einer neuen letzten Achse: Dann liegen sin und cos jedes Winkels "
             "nebeneinander, und `reshape(6, 4)` liest sie der Reihe nach aus. Mit `dim=1` kämen erst "
             "beide Sinus, dann beide Kosinus.\n\n"
             "Ein RNN bekommt die Reihenfolge aus seiner Schleife geschenkt, ein Transformer braucht sie "
             "extra. Die Formel kommt aus „Attention Is All You Need“; GPT lernt seine "
             "Positionskodierung, statt sie festzulegen.",
  ops=["arange", "Broadcasting", "sin/cos", "stack"],
  signatur="PE: (6, 4)",
  ref=lambda d: (lambda t, f: dict(PE=np.stack([np.sin(t * f[0]), np.cos(t * f[0]), np.sin(t * f[1]), np.cos(t * f[1])], 1)))(
      np.arange(6.), 1 / 10000 ** (np.arange(0, 4, 2) / 4)),
  torch="d = 4\n"
        "t = torch.arange(6).float().reshape(6, 1)\n# die Spaltennummern 2i: 0 und 2\n"
        "zwei_i = torch.arange(0, d, 2).float()\nfreq = 1 / 10000 ** (zwei_i / d)\nwinkel = t * freq\n"
        "\n# je Winkel sin und cos nebeneinander\n"
        "paare = torch.stack([torch.sin(winkel),\n"
        "                     torch.cos(winkel)], dim=2)\nPE = paare.reshape(6, 4)\n"
        "print(PE)",
  hinweiskette=True)
