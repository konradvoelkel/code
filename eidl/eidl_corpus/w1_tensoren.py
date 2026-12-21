"""Welt 1 – Tensoren: Shape, Stufe, reshape, Broadcasting, Reduktion, Indexierung (Kap. 5, DS-Skript NumPy).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach (Batch, Shape). Die frühere Fassung
mit Motivation, „Gegeben“ und „Definiere“ steht in der Git-Geschichte.
"""
import numpy as np

from . import T

W = "1 Tensoren"

T(id="1.1", welt=W, titel="Shape, Achsen, Einträge",
  quelle="Kap. 5; assess tensoren/tensor-stufe-ndim",
  lernziel="Die Stufe ist die Anzahl der Achsen. Der Shape nennt die Länge jeder Achse.",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Tensoren ≈ Arrays“",
  aufgabe="Ein Tensor ist zunächst einfach ein Array, das mehr als zwei Achsen haben darf. Zehn "
          "Datenpunkte mit je vier Merkmalen sind eine Tabelle, also zwei Achsen. Fasst man fünf solcher "
          "Tabellen zu einem Batch zusammen, kommt eine dritte Achse dazu.\n\n"
          "Bevor Sie etwas ausführen: Welchen Shape hat `x`, wie viele Achsen hat es, und wie viele "
          "Zahlen stecken darin? Tragen Sie Ihre Vermutung ein und führen Sie dann aus. Die letzte Zeile "
          "zeigt, was PyTorch dazu sagt.",
  vorlage="# 5 Tabellen, je 10 Datenpunkte mit 4 Merkmalen\nx = torch.zeros(5, 10, 4)\n\n"
          "form = (..., ..., ...)\nachsen = ...\nzahlen = ...\n\n"
          "print(tuple(x.shape), x.ndim, x.numel())",
  hinweise=["Der Shape steht schon da: in `torch.zeros(...)`.",
            "Die Zahl der Achsen ist die Länge des Shapes, die Zahl der Einträge ihr Produkt: 5 · 10 · 4."],
  aufloesung="(5, 10, 4), drei Achsen, 200 Zahlen. Gelesen wird der Shape von außen nach innen: fünf "
             "Tabellen, darin zehn Zeilen, darin vier Merkmale.\n\n"
             "PyTorch nennt die Zahl der Achsen `x.ndim`, das Skript nennt sie die Stufe des Tensors; die Zahl "
             "der Einträge liefert `x.numel()`. Wenn eine Fehlermeldung später von „size mismatch“ spricht, "
             "sind es genau diese Zahlen, die nicht zusammenpassen.",
  ops=["zeros", "shape", "ndim", "numel"], signatur="form: Tupel, achsen: int, zahlen: int",
  ref=lambda d: dict(form=(5, 10, 4), achsen=3, zahlen=200),
  torch="# 5 Tabellen, je 10 Datenpunkte mit 4 Merkmalen\nx = torch.zeros(5, 10, 4)\n\n"
        "form = (5, 10, 4)\nachsen = 3\nzahlen = 200\n\n"
        "print(tuple(x.shape), x.ndim, x.numel())",
  hinweiskette=True)

T(id="1.2", welt=W, titel="Vier Shapes vorhersagen",
  quelle="Skript Kap. 5 Übung 1 (a)–(d)",
  lernziel="Shapes erst im Kopf ausrechnen, dann mit dem Rechner prüfen.",
  skript="Kapitel 5 „Tensoren“, Übung 1 (a) bis (d)",
  aufgabe="Vier Ausdrücke, vier Shapes. Sagen Sie für jeden voraus, welchen Shape das Ergebnis hat, und "
          "schreiben Sie ihn als Tupel hin. Erst danach ausführen: Die letzte Zeile zeigt, ob Sie "
          "richtiglagen.",
  vorlage="a = torch.ones(4, 3) @ torch.ones(3, 7)\nb = torch.ones(8, 5).sum(dim=0)\n"
          "c = torch.ones(8).unsqueeze(1)\nd = torch.ones(4, 1) + torch.ones(1, 6)\n\n"
          "sa = ...   # Shape von a, als Tupel, etwa (2, 3)\nsb = ...\nsc = ...\nsd = ...\n\n"
          "print(a.shape, b.shape, c.shape, d.shape)",
  hinweise=["Beim Matrixprodukt fällt die gemeinsame Länge weg; `sum(dim=0)` streicht Achse 0.",
            "`unsqueeze(1)` fügt an Position 1 eine Achse der Länge 1 ein. Beim Addieren dehnt sich jede 1 "
            "auf die Länge der anderen Seite. Ein Tupel mit nur einer Zahl braucht ein Komma: `(5,)`."],
  aufloesung="(4, 7), (5,), (8, 1) und (4, 6). Diese vier Regeln erklären fast jeden Shape, der Ihnen in einem "
             "Netz begegnet: Das Matrixprodukt verbraucht die gemeinsame Länge, eine Summe streicht die Achse, "
             "über die sie läuft, `unsqueeze` fügt eine Achse der Länge 1 ein, und Broadcasting dehnt Achsen "
             "der Länge 1.\n\n"
             "Die letzte Regel ist die gefährlichste: (4, 1) + (1, 6) ergibt ohne jede Fehlermeldung eine "
             "4×6-Matrix, auch wenn Sie eigentlich zwei Vektoren addieren wollten.",
  ops=["@", "sum(axis)", "unsqueeze", "Broadcasting"], signatur="sa, sb, sc, sd: je ein Shape-Tupel",
  ref=lambda d: dict(sa=(4, 7), sb=(5,), sc=(8, 1), sd=(4, 6)),
  torch="a = torch.ones(4, 3) @ torch.ones(3, 7)\nb = torch.ones(8, 5).sum(dim=0)\n"
        "c = torch.ones(8).unsqueeze(1)\nd = torch.ones(4, 1) + torch.ones(1, 6)\n\n"
        "sa = (4, 7)\nsb = (5,)\nsc = (8, 1)\nsd = (4, 6)\n\n"
        "print(a.shape, b.shape, c.shape, d.shape)",
  hinweiskette=True)

T(id="1.3", welt=W, titel="Bilder für eine Faltungsschicht und für eine lineare Schicht",
  quelle="Skript Kap. 5 Übung 2; assess tensoren/batch-achse-konvention",
  lernziel="Die Batch-Achse steht vorn. `torch.nn.Flatten()` faltet alle Achsen dahinter zu einer zusammen.",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Die Batch-Achse“",
  aufgabe="In `bilder` liegt ein Batch aus 32 Graustufenbildern zu 28 × 28 Pixeln, Shape (32, 28, 28). "
          "Faltungsschichten erwarten vier Achsen: Batch, Kanal, Höhe, Breite, kurz (N, C, H, W). Fügen Sie "
          "mit `unsqueeze` die fehlende Kanalachse ein.\n\n"
          "Eine lineare Schicht dagegen braucht eine Zeile je Bild. Machen Sie die Bilder danach mit "
          "`torch.nn.Flatten()` flach.",
  vorlage="# die Kanalachse an die richtige Stelle\nx = bilder.unsqueeze(...)\n\n"
          "# eine Zeile je Bild\nflach = ...\n\n"
          "print(x.shape, flach.shape)",
  hinweise=["Die Kanalachse gehört zwischen Batch und Höhe, also an Position 1.",
            "`torch.nn.Flatten()` legt eine Schicht an, die alles außer der Batch-Achse flach macht. Sie wird "
            "wie eine Funktion aufgerufen: `torch.nn.Flatten()(x)`."],
  aufloesung="(32, 1, 28, 28) und danach (32, 784): 28 · 28 = 784 Pixel je Bild, in einer Zeile. So kommen "
             "Bilder in ein Netz aus linearen Schichten; die Faltungsschichten später im Kurs nehmen den "
             "vierachsigen Shape.\n\n"
             "Die Kanalachse hat bei Graustufenbildern die Länge 1, bei Farbbildern 3. Und die Batch-Achse "
             "bleibt bei allem vorn: Aus 32 Bildern werden keine 33.",
  ops=["unsqueeze", "Flatten"], signatur="bilder: (32, 28, 28) -> x: (32, 1, 28, 28), flach: (32, 784)",
  setup=lambda r: dict(bilder=r.random(size=(32, 28, 28))),
  ref=lambda d: dict(x=d["bilder"][:, None], flach=d["bilder"].reshape(32, 784)),
  torch="# die Kanalachse an die richtige Stelle\nx = bilder.unsqueeze(1)\n\n"
        "# eine Zeile je Bild\nflach = torch.nn.Flatten()(x)\n\n"
        "print(x.shape, flach.shape)",
  hinweiskette=True)

T(id="1.4", welt=W, titel="Eine Achse ausrechnen lassen",
  quelle="assess tensoren/reshape-view",
  lernziel="`reshape` ändert die Klammerung, nicht die Daten. Die −1 rechnet PyTorch selbst aus.",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Ausflug: Tensoren in der Mathematik“",
  aufgabe="`torch.arange(24)` liefert die Zahlen 0 bis 23. Bringen Sie sie mit `reshape` auf den Shape "
          "(2, ?, 4), ohne das Fragezeichen selbst auszurechnen: PyTorch soll es ergänzen.",
  vorlage="zahlen = torch.arange(24).float()\ny = zahlen.reshape(...)\nprint(y.shape)",
  hinweise=["An die Stelle, die PyTorch ausrechnen soll, schreiben Sie `-1`.",
            "`zahlen.reshape(2, -1, 4)`."],
  aufloesung="(2, 3, 4): 24 Zahlen geteilt durch 2 · 4. Die `-1` darf genau einmal vorkommen, und die "
             "Rechnung muss aufgehen; `reshape(5, -1)` bricht ab, weil 24 nicht durch 5 teilbar ist.\n\n"
             "In Netzen begegnet Ihnen das oft als `x.reshape(len(x), -1)`: Die Batch-Achse bleibt, alles "
             "andere wird zu einer Zeile.",
  ops=["reshape", "arange"], signatur="y: die 24 Zahlen mit dem Shape (2, -1, 4)",
  ref=lambda d: dict(y=np.arange(24.).reshape(2, 3, 4)),
  torch="zahlen = torch.arange(24).float()\ny = zahlen.reshape(2, -1, 4)\nprint(y.shape)",
  hinweiskette=True)

T(id="1.5", welt=W, titel="Eine Tabelle ohne Schleife",
  quelle="Skript Kap. 5 Übung 1(d); DS-Skript NumPy/Broadcasting",
  lernziel="Broadcasting vergleicht die Shapes von hinten. Achsen der Länge 1 dehnt es.",
  skript="Data-Science-Skript, Kapitel „NumPy“, Abschnitt „Broadcasting“",
  aufgabe="Eine Tabelle mit vier Zeilen und sechs Spalten: In Zeile i und Spalte j soll i + 10·j stehen. Die "
          "Zeilen- und die Spaltenwerte stehen schon im Editor. Verbinden Sie sie zur Tabelle, ohne "
          "Schleife; `reshape` hilft dabei.",
  vorlage="zeilen = torch.arange(4).float()\n"
          "spalten = 10 * torch.arange(6).float()\n\n"
          "tabelle = ...\nprint(tabelle)",
  hinweise=["`zeilen + spalten` geht nicht: (4,) und (6,) passen nicht zusammen. Eine der beiden braucht "
            "eine Achse der Länge 1.",
            "`zeilen.reshape(4, 1) + spalten.reshape(1, 6)` hat den Shape (4, 6)."],
  aufloesung="Broadcasting dehnt jede Achse der Länge 1 auf die Länge der anderen Seite: (4, 1) + (1, 6) "
             "wird (4, 6). Verglichen wird von hinten.\n\n"
             "Dasselbe passiert in jedem Netz, wenn eine lineare Schicht ihren Bias mit dem Shape (6,) zu einer "
             "Ausgabe mit dem Shape (Batch, 6) addiert. Dort ergänzt PyTorch die fehlende Achse vorn von selbst.",
  ops=["Broadcasting", "+", "reshape"], signatur="tabelle: (4, 6)",
  ref=lambda d: dict(tabelle=np.arange(4.)[:, None] + 10 * np.arange(6.)[None, :]),
  torch="zeilen = torch.arange(4).float()\n"
        "spalten = 10 * torch.arange(6).float()\n\n"
        "tabelle = zeilen.reshape(4, 1) + spalten.reshape(1, 6)\nprint(tabelle)",
  hinweiskette=True)

T(id="1.6", welt=W, titel="Merkmale standardisieren",
  quelle="DS-Skript NumPy; assess ds__numpy",
  lernziel="Spaltenmittel abziehen, durch die Spaltenstreuung teilen. Broadcasting passt die Shapes an.",
  skript="Data-Science-Skript, Kapitel „NumPy“, Abschnitt „Broadcasting“",
  aufgabe="In `X` stehen zehn Datenpunkte mit je drei Merkmalen, eine Zeile je Datenpunkt. Standardisieren "
          "Sie jede Spalte: Mittelwert abziehen, durch die Standardabweichung teilen. Danach hat jede Spalte "
          "den Mittelwert 0 und die Standardabweichung 1.",
  vorlage="mittel = X.mean(dim=...)\nstreuung = X.std(dim=...)\nZ = (X - mittel) / streuung\n\n"
          "# soll 0 und 1 sein\nprint(Z.mean(dim=0), Z.std(dim=0))",
  hinweise=["Gemittelt wird über die Datenpunkte, also über die Zeilen. Das ist Achse 0.",
            "`dim=0` in beiden Zeilen. Dann haben `mittel` und `streuung` den Shape (3,), und Broadcasting "
            "wendet sie auf jede Zeile an."],
  aufloesung="Mit `dim=0` entsteht je Spalte ein Wert, Shape (3,), und Broadcasting wendet ihn auf alle zehn "
             "Zeilen an. Mit `dim=1` hätten Sie stattdessen jeden Datenpunkt über seine Merkmale gemittelt; "
             "das ergibt keinen Sinn, wenn die Merkmale verschiedene Einheiten haben, und eine Fehlermeldung "
             "gibt es dafür nicht.\n\n"
             "`std` teilt übrigens durch n − 1, nicht durch n.",
  ops=["mean(axis)", "std(axis)", "Broadcasting"], signatur="X: (10, 3) -> Z: (10, 3)",
  setup=lambda r: dict(X=r.normal(3, 2, size=(10, 3))),
  ref=lambda d: dict(Z=(d["X"] - d["X"].mean(0)) / d["X"].std(0, ddof=1)),
  torch="mittel = X.mean(dim=0)\nstreuung = X.std(dim=0)\nZ = (X - mittel) / streuung\n\n"
        "# soll 0 und 1 sein\nprint(Z.mean(dim=0), Z.std(dim=0))",
  rtol=1e-3, hinweiskette=True)

T(id="1.7", welt=W, titel="Zwei Produkte, eine Spur?",
  quelle="assess tensoren/spur-basisinvarianz",
  lernziel="Die Spur ist die Summe der Diagonale. Es gilt tr(AB) = tr(BA).",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Ausflug: Tensoren in der Mathematik“",
  aufgabe="`A` hat den Shape (3, 4), `B` den Shape (4, 3). Dann ist `A @ B` eine 3×3-Matrix und `B @ A` eine "
          "4×4-Matrix. Haben die beiden trotzdem dieselbe Spur? Rechnen Sie beide mit `torch.trace` aus.",
  vorlage="tr_ab = torch.trace(...)\ntr_ba = torch.trace(...)\nprint(tr_ab, tr_ba)",
  hinweise=["`torch.trace(M)` summiert die Diagonale von `M`. Einsetzen müssen Sie die beiden Produkte.",
            "`torch.trace(A @ B)` und `torch.trace(B @ A)`."],
  aufloesung="Ja, bis auf Rundungsfehler in der letzten Stelle. tr(AB) = Σᵢ Σⱼ Aᵢⱼ Bⱼᵢ, und in tr(BA) steht "
             "dieselbe Doppelsumme, nur in anderer Reihenfolge summiert.\n\n"
             "Das gilt für jede Größe, solange beide Produkte definiert sind. Eine numerische Probe wie diese "
             "ersetzt keinen Beweis, deckt aber einen vertauschten Index sofort auf.",
  ops=["trace", "@"], signatur="A: (3, 4), B: (4, 3) -> tr_ab, tr_ba: ()",
  setup=lambda r: dict(A=r.normal(size=(3, 4)), B=r.normal(size=(4, 3))),
  ref=lambda d: dict(tr_ab=np.trace(d["A"] @ d["B"]), tr_ba=np.trace(d["B"] @ d["A"])),
  torch="tr_ab = torch.trace(A @ B)\ntr_ba = torch.trace(B @ A)\nprint(tr_ab, tr_ba)",
  hinweiskette=True)

T(id="1.8", welt=W, titel="Stücke aus einer Matrix",
  quelle="DS-Skript NumPy; assess ds__numpy",
  lernziel="Zugriff auf Zeile, Spalte und Teilmatrix. Eine Liste von Indizes wählt Zeilen in eigener Reihenfolge.",
  skript="Data-Science-Skript, Kapitel „NumPy“, Abschnitt „Masken und Fancy Indexing“",
  aufgabe="In `M` steht eine 4×5-Matrix. Holen Sie die vier Stücke heraus, die im Editor beschrieben sind. "
          "Gezählt wird ab 0, und `print(M)` zeigt die Matrix.",
  vorlage="print(M)\n\n# die Zeile mit Index 1\nzeile = M[...]\n# die letzte Spalte\nspalte = M[...]\n"
          "# Zeilen 1 und 2, Spalten ab Index 2\nblock = M[...]\n"
          "# Zeilen 3 und 0, in dieser Reihenfolge\nauswahl = M[...]",
  hinweise=["`M[i]` ist Zeile i, `M[:, j]` Spalte j, und `-1` zählt von hinten.",
            "Ein Block ist `M[a:b, c:]`, wobei b selbst nicht mehr dazugehört. Mehrere Zeilen in eigener "
            "Reihenfolge holt eine Liste: `M[[3, 0]]`."],
  aufloesung="`M[1]`, `M[:, -1]`, `M[1:3, 2:]` und `M[[3, 0]]`.\n\n"
             "Die ersten drei sind Sichten auf denselben Speicher: Ändern Sie danach `zeile`, ändert sich `M` "
             "mit. Die Auswahl mit einer Liste dagegen legt eine Kopie an. So zieht man später einen "
             "zufälligen Batch aus einem Datensatz: mit einer Liste gemischter Indizes.",
  ops=["[i]", "[:, j]", "[a:b]", "Indexliste"], signatur="M: (4, 5) -> zeile, spalte, block, auswahl",
  setup=lambda r: dict(M=r.normal(size=(4, 5))),
  ref=lambda d: dict(zeile=d["M"][1], spalte=d["M"][:, -1], block=d["M"][1:3, 2:], auswahl=d["M"][[3, 0]]),
  torch="print(M)\n\n# die Zeile mit Index 1\nzeile = M[1]\n# die letzte Spalte\nspalte = M[:, -1]\n"
        "# Zeilen 1 und 2, Spalten ab Index 2\nblock = M[1:3, 2:]\n"
        "# Zeilen 3 und 0, in dieser Reihenfolge\nauswahl = M[[3, 0]]",
  hinweiskette=True)

T(id="1.9", welt=W, titel="Negative Einträge auf 0 setzen",
  quelle="DS-Skript NumPy (Boolesche Indizierung)",
  lernziel="Ein Vergleich liefert eine Maske. `where` wählt damit elementweise zwischen zwei Werten.",
  skript="Data-Science-Skript, Kapitel „NumPy“, Abschnitt „Masken und Fancy Indexing“",
  aufgabe="In `x` stehen acht Zahlen, einige davon negativ. Setzen Sie die negativen auf 0 und lassen Sie die "
          "übrigen stehen, ohne Schleife. `torch.where` braucht dafür eine Maske, die sagt, wo `x` negativ "
          "ist.",
  vorlage="print(x)\n# wo ist x negativ?\nmaske = ...\n"
          "y = torch.where(maske, 0.0, x)\nprint(y)",
  hinweise=["Ein Vergleich wie `x < 0` liefert einen Tensor aus `True` und `False`: eine Maske.",
            "`maske = x < 0`. `torch.where` nimmt dort 0.0 und sonst den Wert aus `x`."],
  aufloesung="Genau das rechnet die ReLU, die Aktivierungsfunktion fast jedes heutigen Netzes: max(0, x), "
             "Eintrag für Eintrag. `torch.relu(x)` und `x.clamp(min=0)` liefern dasselbe.\n\n"
             "Masken begegnen Ihnen noch öfter, etwa wenn Attention nicht auf spätere Positionen einer "
             "Sequenz schauen darf.",
  ops=["<", "where"], signatur="x: (8,) -> y: (8,)",
  setup=lambda r: dict(x=r.normal(size=8)),
  ref=lambda d: dict(y=np.where(d["x"] < 0, 0, d["x"])),
  torch="print(x)\n# wo ist x negativ?\nmaske = x < 0\n"
        "y = torch.where(maske, 0.0, x)\nprint(y)",
  hinweiskette=True)

T(id="1.10", welt=W, titel="In einen Tensor hineinschreiben",
  quelle="Spezifikation Phase 2 (In-Place-Slices); DS-Skript NumPy",
  lernziel="Einzelne Einträge und ganze Zeilen überschreiben.",
  skript="Data-Science-Skript, Kapitel „NumPy“, Abschnitt „Arrays“",
  aufgabe="`M` ist eine 3×3-Matrix aus Nullen. Schreiben Sie oben links eine 7 hinein und in die mittlere "
          "Zeile die Werte 1, 2, 3 als `torch.tensor`, ohne `M` neu anzulegen.",
  vorlage="M = torch.zeros(3, 3)\n# oben links eine 7\nM[0, 0] = ...\n"
          "# die mittlere Zeile: 1, 2, 3\nM[1] = ...\nprint(M)",
  hinweise=["Rechts vom Gleichheitszeichen steht, was hineinkommt: eine einzelne Zahl oder ein Tensor mit "
            "drei Einträgen.",
            "`M[0, 0] = 7.0` und `M[1] = torch.tensor([1.0, 2.0, 3.0])`."],
  aufloesung="Eine Zuweisung an einen Index ändert den Tensor an Ort und Stelle; `M` ist danach noch "
             "derselbe Tensor wie vorher.\n\n"
             "Das ist praktisch, hat aber eine Kehrseite: Braucht PyTorch den alten Wert noch, um später "
             "einen Gradienten auszurechnen, bricht es mit einer Fehlermeldung ab. Darum schreibt man in "
             "Netzen selten in Tensoren hinein und rechnet lieber neue aus.",
  ops=["__setitem__"], signatur="M: (3, 3)",
  ref=lambda d: dict(M=np.array([[7., 0, 0], [1, 2, 3], [0, 0, 0]])),
  torch="M = torch.zeros(3, 3)\n# oben links eine 7\nM[0, 0] = 7.0\n"
        "# die mittlere Zeile: 1, 2, 3\nM[1] = torch.tensor([1.0, 2.0, 3.0])\nprint(M)",
  hinweiskette=True)

T(id="1.11", welt=W, titel="Welche Klasse sagt das Netz voraus?",
  quelle="assess vortrainierte-modelle (Logits → Klasse)",
  lernziel="`argmax` entlang der Klassenachse liefert die vorhergesagte Klasse.",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Weg von der 2-Klassen-Gesellschaft: Softmax“",
  aufgabe="Ein Netz hat für sechs Datenpunkte je vier Zahlen ausgegeben, eine pro Klasse: die Logits in "
          "`logits`, eine Zeile je Datenpunkt. Welche Klasse sagt es für jeden Datenpunkt voraus? Die "
          "Position des größten Werts liefert `argmax`.",
  vorlage="print(logits)\nklasse = logits.argmax(dim=...)\nprint(klasse)",
  hinweise=["Gesucht ist in jeder Zeile die Spalte mit dem größten Wert. Über welche Achse läuft dann die "
            "Suche?",
            "`dim=1`, also über die Spalten."],
  aufloesung="`argmax(dim=1)` liefert je Datenpunkt die Nummer der größten Spalte, Shape (6,). Mit `dim=0` "
             "hätten Sie stattdessen je Klasse den Datenpunkt mit dem größten Wert gesucht, Shape (4,), und "
             "auch dafür gibt es keine Fehlermeldung.\n\n"
             "Ob die Logits vorher noch durch eine Softmax gehen, ändert am Ergebnis nichts: Die Softmax "
             "erhält die Reihenfolge der Werte.",
  ops=["argmax(axis)"], signatur="logits: (6, 4) -> klasse: (6,)",
  setup=lambda r: dict(logits=r.normal(size=(6, 4))),
  ref=lambda d: dict(klasse=d["logits"].argmax(1)),
  torch="print(logits)\nklasse = logits.argmax(dim=1)\nprint(klasse)",
  hinweiskette=True)

T(id="1.12", welt=W, titel="Labels als One-Hot-Matrix",
  quelle="assess loss-funktionen (Kreuzentropie mit One-Hot)",
  lernziel="Aus Labels eine One-Hot-Matrix machen.",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Weg von der 2-Klassen-Gesellschaft: Softmax“",
  aufgabe="In `y` stehen fünf Labels, jedes eine Klassennummer 0, 1 oder 2. Kodieren Sie sie als "
          "One-Hot-Matrix: je Label eine Zeile mit einer 1 in der Spalte seiner Klasse und sonst Nullen. "
          "`torch.nn.functional.one_hot` erledigt das, wenn man ihm sagt, wie viele Klassen es gibt.",
  vorlage="print(y)\noh = torch.nn.functional.one_hot(y, ...)\nprint(oh)",
  hinweise=["Das zweite Argument ist die Zahl der Klassen. Aus den Labels allein lässt sie sich nicht "
            "sicher ablesen.",
            "`torch.nn.functional.one_hot(y, 3)`."],
  aufloesung="Jede Zeile enthält genau eine 1, Shape (5, 3), und die Spaltensummen zählen, wie oft jede "
             "Klasse vorkommt.\n\n"
             "Mit One-Hot-Labels wird die Kreuzentropie zu einem Skalarprodukt: −Σₖ yₖ log pₖ wählt aus den "
             "vorhergesagten Wahrscheinlichkeiten genau die der richtigen Klasse aus.",
  ops=["one_hot"], signatur="oh: (5, 3)",
  setup=lambda r: dict(y=np.array([0, 2, 1, 1, 0])),
  ref=lambda d: dict(oh=np.eye(3)[d["y"]]),
  torch="print(y)\noh = torch.nn.functional.one_hot(y, 3)\nprint(oh)",
  hinweiskette=True)

T(id="1.13", welt=W, titel="Wie ähnlich sind sich fünf Vektoren?",
  quelle="Kap. 17 (Kosinus); Blatt 1",
  lernziel="Erst die Zeilen normieren, dann X·Xᵀ.",
  skript="Kapitel 17 „Latente Räume geometrisch“, Abschnitt „Wortvektoren geometrisch verstehen“",
  aufgabe="Wie ähnlich sind sich fünf Vektoren, unabhängig von ihrer Länge? Die Kosinus-Ähnlichkeit "
          "beantwortet das: das Skalarprodukt zweier Vektoren, nachdem man beide auf die Länge 1 gebracht "
          "hat. Rechnen Sie sie für alle Paare von Zeilen in `X` auf einmal aus, mit einem Matrixprodukt.",
  vorlage="# jede Zeile auf die Länge 1\nXn = X / X.norm(dim=..., keepdim=True)\n\n"
          "# alle Skalarprodukte auf einmal, Shape (5, 5)\nS = ...\nprint(S)",
  hinweise=["Jede Zeile soll die Länge 1 haben, gemessen wird also über die Spalten: `dim=1`. "
            "`keepdim=True` lässt den Shape (5, 1) stehen, damit das Teilen Zeile für Zeile geht.",
            "Alle Skalarprodukte von Zeilen auf einmal: `Xn @ Xn.T`."],
  aufloesung="Auf der Diagonale steht überall 1: Jeder Vektor ist sich selbst am ähnlichsten. Die Matrix ist "
             "symmetrisch, und alle Werte liegen zwischen −1 und 1.\n\n"
             "So vergleicht man später Wortvektoren und Embeddings, und dieselbe Matrix aus Skalarprodukten "
             "steckt im Kern von Attention.",
  ops=["norm(axis, keepdim)", "@", ".T"], signatur="X: (5, 3) -> S: (5, 5)",
  setup=lambda r: dict(X=r.normal(size=(5, 3))),
  ref=lambda d: (lambda Xn: dict(S=Xn @ Xn.T))(d["X"] / np.linalg.norm(d["X"], axis=1, keepdims=True)),
  torch="# jede Zeile auf die Länge 1\nXn = X / X.norm(dim=1, keepdim=True)\n\n"
        "# alle Skalarprodukte auf einmal, Shape (5, 5)\nS = Xn @ Xn.T\nprint(S)",
  hinweiskette=True)


def _check_from_numpy(ns, d):
    # Bis zum 27.11.2026 war die Antwort ein Etikett, `mit = "t"`: Multiple Choice im Code, und wer
    # `mit = t` schrieb (den Tensor selbst), fiel an der Schreibweise durch (Massstab Punkt 6).
    # Jetzt schreibt man `kopie(a)`, und die Pruefung ruft sie mit einem eigenen Array auf, aendert
    # das Array danach und schaut, ob der Tensor stehen bleibt. Ein hingeschriebenes `torch.zeros(3)`
    # besteht so nicht, `torch.from_numpy(a)` auch nicht.
    from . import aufrufbar, fehlertext, to_np
    kopie = aufrufbar(ns, "kopie", "ruft sie mit einem eigenen Array auf und ändert das Array danach")
    torch = ns["torch"]
    b = np.array([1.0, 2.0, 3.0])
    try:
        k = kopie(b)
    except Exception as e:  # noqa: BLE001 -- der Fehler gehoert als Rueckmeldung auf die Seite
        raise AssertionError(f"`kopie(...)` bricht mit einem eigenen Array ab: {fehlertext(e)}") from None
    if not isinstance(k, torch.Tensor):
        raise AssertionError(f"`kopie(...)` gibt `{type(k).__name__}` zurück, erwartet ist ein Tensor.")
    if to_np(k).shape != (3,) or not np.allclose(to_np(k), [1.0, 2.0, 3.0]):
        raise AssertionError(f"`kopie(np.array([1., 2., 3.]))` ergibt {to_np(k)}, erwartet sind dieselben "
                             f"Werte wie im Array.")
    b[1] = 9.0
    if float(to_np(k)[1]) == 9.0:
        raise AssertionError("`kopie(...)` hat eine spätere Änderung am Array mitbekommen: Tensor und Array "
                             "teilen sich noch den Speicher.")


T(id="1.14", welt=W, titel="Ein Tensor, der sich nicht mitändert",
  quelle="assess tensoren/torch-tensor-begriff-2",
  lernziel="`torch.from_numpy` teilt den Speicher mit dem Array. `torch.tensor` legt eine Kopie an.",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Tensoren ≈ Arrays“",
  aufgabe="`torch.from_numpy` und `torch.tensor` machen beide aus einem NumPy-Array einen Tensor, "
          "aber nur einer von beiden kopiert dabei die Zahlen. Im Editor bekommt `t` eine spätere "
          "Änderung an `a` mit.\n\n"
          "Schreiben Sie `kopie(a)` so, dass der Tensor die Werte von jetzt behält. Geprüft wird die "
          "Funktion auch mit einem anderen Array.",
  vorlage="def kopie(a):\n"
          "    # ein Tensor, der spätere Änderungen an a\n    # nicht mitbekommt\n    return ...\n\n"
          "a = np.zeros(3)\nt = torch.from_numpy(a)\nk = kopie(a)\n\na[0] = 5\nprint(t)\n"
          "print(k)",
  hinweise=["`t` entsteht mit `torch.from_numpy` und ändert sich mit. Es ist also die andere der beiden "
            "Funktionen.",
            "`return torch.tensor(a)`; auch `torch.from_numpy(a).clone()` geht."],
  aufloesung="`t` zeigt die 5, `k` nicht. `torch.from_numpy` legt keinen neuen Speicher an: Tensor und "
             "Array sind zwei Sichten auf dieselben Zahlen. `torch.tensor` kopiert die Zahlen, wie sie "
             "in diesem Moment sind.\n\n"
             "Das spart Zeit und Platz, wenn Daten aus NumPy kommen. Es wird zur Falle, wenn man das "
             "Array danach weiter verändert und den Fehler dann im Netz sucht.",
  ops=["from_numpy", "tensor"],
  signatur="kopie(a): NumPy-Array (n,) -> Tensor (n,), der spätere Änderungen an a nicht mitbekommt",
  check=_check_from_numpy,
  torch="def kopie(a):\n"
        "    # ein Tensor, der spätere Änderungen an a\n    # nicht mitbekommt\n"
        "    return torch.tensor(a)\n\na = np.zeros(3)\nt = torch.from_numpy(a)\nk = kopie(a)\n\n"
        "a[0] = 5\nprint(t)\n"
        "print(k)",
  hinweiskette=True)

T(id="1.15", welt=W, titel="Aneinanderhängen oder eine neue Achse",
  quelle="assess tensoren; Kap. 5",
  lernziel="`cat` verlängert eine Achse. `stack` fügt eine neue hinzu.",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Die Batch-Achse“",
  aufgabe="`a` und `b` sind zwei Matrizen mit dem Shape (2, 3). Hängen Sie sie auf drei Arten zusammen: mit "
          "`torch.cat` untereinander zu (4, 3) und nebeneinander zu (2, 6), und mit `torch.stack` über eine "
          "neue Achse vorn zu (2, 2, 3).",
  vorlage="cat0 = torch.cat([a, b], dim=...)   # Shape (4, 3)\ncat1 = torch.cat([a, b], dim=...)   # Shape (2, 6)\n"
          "st = ...                            # Shape (2, 2, 3)\nprint(cat0.shape, cat1.shape, st.shape)",
  hinweise=["`torch.cat` hängt entlang einer vorhandenen Achse an: Achse 0 sind die Zeilen, Achse 1 die "
            "Spalten.",
            "Für die neue Achse: `torch.stack([a, b])`."],
  aufloesung="`cat` verlängert eine Achse, die es schon gibt; `stack` legt eine neue an. Das ist der "
             "Unterschied zwischen „mehr Datenpunkte“ und „ein Batch aus Datenpunkten“.\n\n"
             "So entsteht ein Batch: `torch.stack` über eine Liste von Bildern mit dem Shape (28, 28) ergibt "
             "(N, 28, 28).",
  ops=["cat", "stack"], signatur="a, b: (2, 3) -> cat0 (4, 3), cat1 (2, 6), st (2, 2, 3)",
  setup=lambda r: dict(a=r.normal(size=(2, 3)), b=r.normal(size=(2, 3))),
  ref=lambda d: dict(cat0=np.concatenate([d["a"], d["b"]], 0), cat1=np.concatenate([d["a"], d["b"]], 1),
                     st=np.stack([d["a"], d["b"]])),
  torch="cat0 = torch.cat([a, b], dim=0)   # Shape (4, 3)\ncat1 = torch.cat([a, b], dim=1)   # Shape (2, 6)\n"
        "st = torch.stack([a, b])          # Shape (2, 2, 3)\n"
        "print(cat0.shape, cat1.shape, st.shape)",
  hinweiskette=True)

T(id="1.16", welt=W, titel="Farbkanäle nach vorn",
  quelle="assess tensoren/batch-achse-konvention",
  lernziel="`permute` ordnet die Achsen um.",
  skript="Kapitel 5 „Tensoren“, Abschnitt „Die Batch-Achse“",
  aufgabe="Bilder kommen oft in der Reihenfolge (N, H, W, C) an, mit den Farbkanälen hinten; PyTorch erwartet "
          "(N, C, H, W). `x` hat den Shape (2, 4, 4, 3). Ordnen Sie die Achsen mit `permute` um.",
  vorlage="y = x.permute(...)\nprint(y.shape)     # soll (2, 3, 4, 4) sein",
  hinweise=["`permute` bekommt die alten Achsennummern in der neuen Reihenfolge.",
            "N ist Achse 0, C ist Achse 3, H und W sind 1 und 2: `x.permute(0, 3, 1, 2)`."],
  aufloesung="Keine Zahl ändert sich, nur die Reihenfolge, in der PyTorch die Achsen liest.\n\n"
             "Ein `x.reshape(2, 3, 4, 4)` hätte denselben Shape ergeben, aber die Zahlen falsch verteilt: Es "
             "liest den Speicher der Reihe nach und vermischt dabei Kanäle und Pixel. Das ist einer der "
             "häufigsten stillen Fehler mit Bilddaten.",
  ops=["permute"], signatur="x: (2, 4, 4, 3) -> y: (2, 3, 4, 4)",
  setup=lambda r: dict(x=r.random(size=(2, 4, 4, 3))),
  ref=lambda d: dict(y=d["x"].transpose(0, 3, 1, 2)),
  torch="y = x.permute(0, 3, 1, 2)\nprint(y.shape)     # soll (2, 3, 4, 4) sein",
  hinweiskette=True)
