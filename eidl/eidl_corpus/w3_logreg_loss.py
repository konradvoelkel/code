"""Welt 3 – Logistische Regression, Softmax, Kreuzentropie, Maße (Kap. 1/6/7, Blatt 5).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel, Daten und
Prüfung sind aus der früheren Fassung übernommen; die steht in der Git-Geschichte.
"""
import numpy as np

from . import T, gefordert, linear_vorhersage, nachgerechnet, to_np
from .data import blobs


def _sig(x):
    return 1 / (1 + np.exp(-x))


W = "3 Logistische Regression & Loss"

T(id="3.1", welt=W, titel="Die Sigmoidfunktion selbst schreiben",
  quelle="Kap. 6; Blatt 5 Aufgabe 1",
  lernziel="Die Sigmoide ist σ(x) = 1/(1 + exp(−x)). Du vergleichst sie mit der eingebauten Funktion.",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Logistische Sigmoidfunktion“",
  aufgabe="Die Sigmoidfunktion σ(x) = 1/(1 + e^(−x)) macht aus jeder Zahl eine Wahrscheinlichkeit "
          "zwischen 0 und 1. Schreiben Sie sie selbst, mit `torch.exp`, und vergleichen Sie mit der "
          "eingebauten `torch.sigmoid`. Rechnen beide gleich?",
  vorlage="def sigmoid(x):\n    return ...\n\ns = sigmoid(x)\ns_builtin = torch.sigmoid(x)\nprint(s)\n"
          "print(s_builtin)",
  hinweise=["Die Formel Zeichen für Zeichen; e^(−x) schreibt sich `torch.exp(-x)`.",
            "`return 1 / (1 + torch.exp(-x))`."],
  aufloesung="Für diese sieben Werte stimmen beide überein. Der Unterschied liegt am Rand: In float32 "
             "ist e^89 schon unendlich, und σ(−100) wird auf 0 gerundet.\n\n"
             "Wer davon später den Logarithmus nimmt, bekommt −∞, und ein Schritt später stehen in allen "
             "Gewichten `nan`. Darum rechnen die Loss-Funktionen in PyTorch, wo es geht, direkt mit den "
             "Logits und nicht mit σ.",
  ops=["exp", "/"],
  signatur="sigmoid(x): (n,) -> (n,); geprüft werden s: (7,) (selbst gebaut) und s_builtin: (7,) (mit der eingebauten Funktion)",
  setup=lambda r: dict(x=r.normal(scale=3, size=7)),
  ref=lambda d: dict(s=_sig(d["x"]), s_builtin=_sig(d["x"])),
  torch="def sigmoid(x):\n    return 1 / (1 + torch.exp(-x))\n\ns = sigmoid(x)\n"
        "s_builtin = torch.sigmoid(x)\nprint(s)\n"
        "print(s_builtin)",
  hinweiskette=True)

T(id="3.2", welt=W, titel="Ist die Sigmoidfunktion symmetrisch?",
  quelle="Skript Kap. 6 Übung 1",
  lernziel="Du prüfst die Identität numerisch. Gesucht ist die größte Abweichung.",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Symmetrie“, Übung 1",
  aufgabe="Im Skript steht: σ(−x) = 1 − σ(x). Prüfen Sie das an 25 Stellen zwischen −6 und 6. Wie "
          "groß ist die größte Abweichung, die der Rechner findet? `.abs()` nimmt den Betrag jedes "
          "Eintrags, `.max()` den größten.",
  vorlage="x = torch.linspace(-6, 6, 25)\n"
          "diff = torch.sigmoid(-x) - (1 - torch.sigmoid(x))\n\n# der größte Betrag in diff\n"
          "abweichung = ...\n"
          "print(abweichung)",
  hinweise=["Erst den Betrag jedes Eintrags, dann den größten davon.",
            "`abweichung = diff.abs().max()`."],
  aufloesung="Rund 6 · 10⁻⁸, nicht genau 0. Das ist die Rundung in float32, keine Lücke in der "
             "Mathematik. Darum prüft man solche Gleichungen am Rechner mit einer Toleranz und nie mit "
             "`== 0`.\n\n"
             "Die Symmetrie selbst ist der Grund, warum sich die Kreuzentropie für Label 0 und Label 1 "
             "in einer einzigen Formel schreiben lässt.",
  ops=["sigmoid", "abs", "max"],
  signatur="abweichung: ()",
  atol=1e-6,
  ref=lambda d: dict(abweichung=0.0),
  torch="x = torch.linspace(-6, 6, 25)\n"
        "diff = torch.sigmoid(-x) - (1 - torch.sigmoid(x))\n\n# der größte Betrag in diff\n"
        "abweichung = diff.abs().max()\n"
        "print(abweichung)",
  hinweiskette=True)

T(id="3.3", welt=W, titel="Wie steil ist die Sigmoidfunktion bei 0?",
  quelle="Skript Kap. 6 Übung 2–3; Blatt 5 Aufgabe 1",
  lernziel="Du vergleichst die Ableitung aus Autograd mit der Formel σ(x)·σ(−x). Es gilt σ′(0) = ¼.",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Ableitung“, Übung 2 bis 3",
  aufgabe="Das Skript leitet her: σ′(x) = σ(x)·σ(−x). Wie groß ist die Steigung der Sigmoidfunktion "
          "bei x = 0? Rechnen Sie im Kopf und tragen Sie die Zahl ein.\n\n"
          "Der Code lässt PyTorch mit `backward()` die Ableitung an neun Stellen ausrechnen und zeigt "
          "daneben die Formel; die mittlere Stelle ist x = 0.",
  vorlage="x = torch.linspace(-4, 4, 9, requires_grad=True)\ntorch.sigmoid(x).sum().backward()\n"
          "grad = x.grad\n"
          "formel = torch.sigmoid(x) * torch.sigmoid(-x)\n\n# Ihre Zahl: die Steigung bei x = 0\n"
          "ableitung_0 = ...\n\nprint(grad)\n"
          "print(formel)",
  hinweise=["σ(0) = ½, und die Formel ist ein Produkt aus zwei Faktoren.",
            "σ(0)·σ(−0) = ½ · ½ = ¼, also `ableitung_0 = 0.25`."],
  aufloesung="¼, nicht ½. Wer ½ einträgt, hat σ(0) gerechnet statt σ′(0); genau davor warnt das Skript "
             "bei dieser Übung.\n\n"
             "Die Sigmoidfunktion ist bei 0 am steilsten, und selbst dort ist ihre Steigung nur ¼. Ein "
             "Gradient, der durch viele Sigmoidfunktionen zurückläuft, schrumpft bei jeder um mindestens "
             "den Faktor 4, wenn die Gewichte das nicht ausgleichen. Das ist ein Grund, warum tiefe "
             "Netze heute meist ReLU benutzen.",
  ops=["sigmoid", "backward", "grad"],
  signatur="grad: (9,), formel: (9,), ableitung_0: ()",
  ref=lambda d: (lambda x: dict(grad=_sig(x) * _sig(-x), formel=_sig(x) * _sig(-x), ableitung_0=0.25))(np.linspace(-4, 4, 9)),
  torch="x = torch.linspace(-4, 4, 9, requires_grad=True)\ntorch.sigmoid(x).sum().backward()\n"
        "grad = x.grad\n"
        "formel = torch.sigmoid(x) * torch.sigmoid(-x)\n\n# Ihre Zahl: die Steigung bei x = 0\n"
        "ableitung_0 = 0.25\n\nprint(grad)\n"
        "print(formel)",
  hinweiskette=True)

T(id="3.4", welt=W, titel="Die Softmax selbst schreiben",
  quelle="Blatt 5, Aufgabe 2 (u, v)",
  lernziel="Die Softmax ist sm_j(v) = exp(v_j)/Σ exp(v_k). Ihre Summe ist 1.",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Von Bernoulli zu Multinoulli“",
  aufgabe="Die Softmax macht aus beliebigen Zahlen eine Wahrscheinlichkeitsverteilung: erst jeden "
          "Eintrag mit `torch.exp` exponenzieren, dann durch die Summe teilen. Schreiben Sie sie "
          "selbst und wenden Sie sie auf `u` = (log 1, log 2, log 3) und `v` = (log ⅓, log ⅔, 0) an. "
          "Was kommt heraus?",
  vorlage="def softmax(v):\n    e = torch.exp(v)\n    return ...\n\nsm_u = softmax(u)\nsm_v = softmax(v)\n"
          "print(sm_u)\n"
          "print(sm_v)",
  hinweise=["Geteilt wird durch die Summe aller Einträge von `e`, also `e.sum()`.",
            "`return e / e.sum()`."],
  aufloesung="Beide Male (1/6, 1/3, 1/2). Bei `u` steht es fast schon da: Die Exponentialfunktion hebt "
             "den Logarithmus auf, und (1, 2, 3) geteilt durch 6 ist die Verteilung.\n\n"
             "`v` ergibt dasselbe, weil (⅓, ⅔, 1) nur ein Vielfaches von (1, 2, 3) ist. Die Softmax "
             "hängt also nur von den Unterschieden der Eingaben ab: Zu allen Einträgen dieselbe Zahl "
             "addieren ändert nichts. Das braucht die nächste Aufgabe.",
  ops=["exp", "sum", "/"],
  signatur="softmax(v): (3,) -> (3,); geprüft werden sm_u: (3,) und sm_v: (3,)",
  setup=lambda r: dict(u=np.log([1., 2, 3]), v=np.array([np.log(1 / 3), np.log(2 / 3), 0.])),
  ref=lambda d: dict(sm_u=np.array([1, 2, 3]) / 6, sm_v=np.array([1 / 6, 1 / 3, 1 / 2])),
  torch="def softmax(v):\n    e = torch.exp(v)\n    return e / e.sum()\n\nsm_u = softmax(u)\n"
        "sm_v = softmax(v)\nprint(sm_u)\n"
        "print(sm_v)",
  hinweiskette=True)

T(id="3.5", welt=W, titel="Wenn die Softmax überläuft",
  quelle="Blatt 5, Aufgabe 2 (w mit −31000); Kap. 6 Warnung zur Numerik",
  lernziel="Das Maximum abzuziehen ändert das Ergebnis nicht. Es verhindert aber den Überlauf.",
  skript="Kapitel 6 „Logistische Regression“, Warnbox „Obacht: eˣ und ln am Computer“",
  aufgabe="Was passiert, wenn die Eingaben der Softmax groß werden? In `gross` stehen (1000, 1000, "
          "0), in `w` stehen (1,099, 0,693, −31000). Führen Sie den Code aus: Die Softmax aus 3.4 "
          "versagt bei einem der beiden.\n\n"
          "Ergänzen Sie dann die stabile Fassung: Vor dem Exponenzieren wird von allen Einträgen der "
          "größte abgezogen, `v.max()`.",
  vorlage="def softmax(v):\n    e = torch.exp(v)\n    return e / e.sum()\n\n"
          "print(softmax(gross), softmax(w))\n\ndef softmax_stabil(v):\n    e = torch.exp(...)\n"
          "    return e / e.sum()\n\nsm_gross = softmax_stabil(gross)\nsm_w = softmax_stabil(w)\n"
          "print(sm_gross, sm_w)",
  hinweise=["Zieht man von allen Einträgen dieselbe Zahl ab, ändert sich die Softmax nicht; das war die "
            "Pointe von 3.4. Welche Zahl verhindert, dass `torch.exp` überläuft?",
            "`e = torch.exp(v - v.max())`."],
  aufloesung="Bei `gross` liefert die einfache Formel `nan`: e^1000 ist in float32 unendlich, und "
             "unendlich geteilt durch unendlich ist keine Zahl. Bei `w` geht sie noch gut, denn "
             "e^(−31000) ist bloß 0.\n\n"
             "Mit dem abgezogenen Maximum ist der größte Exponent 0, nichts läuft mehr über, und es "
             "kommen (½, ½, 0) und rund (0,6, 0,4, 0) heraus. Das ist der log-sum-exp-Trick; die "
             "eingebauten Funktionen rechnen ihn immer mit.",
  ops=["max", "exp", "softmax"],
  signatur="softmax_stabil(v) -> (3,); geprüft werden sm_w: (3,) und sm_gross: (3,)",
  setup=lambda r: dict(w=np.array([1.099, 0.693, -31000.]), gross=np.array([1000., 1000, 0])),
  ref=lambda d: dict(sm_w=np.exp([1.099, 0.693, -np.inf]) / np.exp([1.099, 0.693]).sum(),
                     sm_gross=np.array([0.5, 0.5, 0.0])),
  torch="def softmax(v):\n    e = torch.exp(v)\n    return e / e.sum()\n\n"
        "print(softmax(gross), softmax(w))\n\ndef softmax_stabil(v):\n    e = torch.exp(v - v.max())\n"
        "    return e / e.sum()\n\nsm_gross = softmax_stabil(gross)\nsm_w = softmax_stabil(w)\n"
        "print(sm_gross, sm_w)",
  hinweiskette=True)

T(id="3.6", welt=W, titel="Softmax mit zwei Klassen",
  quelle="Blatt 5, Aufgabe 3",
  lernziel="Mit v = (x, 0) gilt sm₁(v) = σ(x).",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Von Bernoulli zu Multinoulli“",
  aufgabe="Mit zwei Klassen ist die Softmax nichts Neues. Im Editor kommt neben jeden Wert aus `x` "
          "eine 0, sodass Paare (x, 0) entstehen. Wenden Sie `torch.softmax` so an, dass jede Zeile "
          "für sich normiert wird. Mit welcher Funktion stimmt der erste Eintrag überein?",
  vorlage="# je Zeile ein Paar (x, 0), Shape (6, 2)\n"
          "v = torch.stack([x, torch.zeros_like(x)], dim=1)\n\n"
          "# Softmax je Zeile, davon die erste Spalte\nsm1 = torch.softmax(v, dim=...)[:, 0]\n\n"
          "print(sm1)\n"
          "print(torch.sigmoid(x))",
  hinweise=["Normiert wird jede Zeile für sich, also über die Spalten.",
            "`dim=1`."],
  aufloesung="Mit der Sigmoidfunktion: e^x/(e^x + e^0) = 1/(1 + e^(−x)) = σ(x).\n\n"
             "Ein Netz mit zwei Ausgängen und Softmax kann also genau dasselbe wie eines mit einem "
             "Ausgang und Sigmoidfunktion; es hat nur Parameter, die nichts hinzufügen. Das Skript "
             "erwartet den Vektor (σ(ŷ), 1 − σ(ŷ)) ausdrücklich, noch bevor es die Softmax definiert.",
  ops=["stack", "softmax", "sigmoid"],
  signatur="x: (n,) -> sm1: (n,)",
  setup=lambda r: dict(x=r.normal(scale=2, size=6)),
  ref=lambda d: dict(sm1=_sig(d["x"])),
  torch="# je Zeile ein Paar (x, 0), Shape (6, 2)\n"
        "v = torch.stack([x, torch.zeros_like(x)], dim=1)\n\n"
        "# Softmax je Zeile, davon die erste Spalte\nsm1 = torch.softmax(v, dim=1)[:, 0]\n\n"
        "print(sm1)\n"
        "print(torch.sigmoid(x))",
  hinweiskette=True)

T(id="3.7", welt=W, titel="Kreuzentropie, Entropie, KL-Divergenz",
  quelle="Skript Kap. 7 Übung 1–2; Blatt 5 Aufgabe 4",
  lernziel="Es gilt D(q‖p) = BCE(q, p) − H(q). Bei einem harten Label ist D = BCE.",
  skript="Kapitel 7 „Loss-Funktionen und Maximum Likelihood“, Übung 1 bis 2",
  aufgabe="Das Label ist `q` = (0, 1), die Vorhersage `p` = (0,2, 0,8). Wie groß ist die "
          "Kreuzentropie, wie groß die Entropie des Labels, und was bleibt als KL-Divergenz? Dasselbe "
          "dann für ein weiches Label `q2` = (0,3, 0,7) mit der Vorhersage `p2` = (0,6, 0,4).\n\n"
          "`torch.xlogy(a, b)` rechnet a·log b und setzt dabei 0·log 0 = 0.",
  vorlage="def kreuzentropie(q, p):\n    return -torch.xlogy(q, p).sum()\n\ndef entropie(q):\n"
          "    return ...\n\nbce = kreuzentropie(q, p)\nh = entropie(q)\nkl = bce - h\n\n"
          "bce2 = kreuzentropie(q2, p2)\nkl2 = bce2 - entropie(q2)\n\nprint(bce, h, kl)\n"
          "print(bce2, kl2)",
  hinweise=["Die Entropie ist die Kreuzentropie eines Labels mit sich selbst.",
            "`return -torch.xlogy(q, q).sum()`."],
  aufloesung="Beim harten Label ist die Entropie 0, und die KL-Divergenz ist genau die Kreuzentropie, "
             "−log 0,8 ≈ 0,223. Deshalb darf man beim Training die Kreuzentropie minimieren statt der "
             "KL-Divergenz.\n\n"
             "Beim weichen Label fallen beide auseinander: 0,795 gegen 0,184. Der Unterschied ist H(q2), "
             "und der hängt nicht von der Vorhersage ab, ändert also am Optimum nichts. Ohne die Regel "
             "0·log 0 = 0 wäre schon der erste Fall `nan`.",
  ops=["log", "*", "sum"],
  signatur="bce: (), h: (), kl: () – zum harten Label; bce2: (), kl2: () – zum weichen",
  setup=lambda r: dict(q=np.array([0., 1]), p=np.array([0.2, 0.8]), q2=np.array([0.3, 0.7]), p2=np.array([0.6, 0.4])),
  ref=lambda d: dict(bce=-np.log(0.8), h=0.0, kl=-np.log(0.8), bce2=-(0.3 * np.log(0.6) + 0.7 * np.log(0.4)),
                     kl2=0.3 * np.log(0.3 / 0.6) + 0.7 * np.log(0.7 / 0.4)),
  torch="def kreuzentropie(q, p):\n    return -torch.xlogy(q, p).sum()\n\ndef entropie(q):\n"
        "    return -torch.xlogy(q, q).sum()\n\nbce = kreuzentropie(q, p)\nh = entropie(q)\n"
        "kl = bce - h\n\nbce2 = kreuzentropie(q2, p2)\nkl2 = bce2 - entropie(q2)\n\nprint(bce, h, kl)\n"
        "print(bce2, kl2)",
  hinweiskette=True)

T(id="3.8", welt=W, titel="Binäre Kreuzentropie über einen Batch",
  quelle="Kap. 7; assess loss-funktionen (nn.BCELoss)",
  lernziel="Die BCE ist der Mittelwert von −[y·log p + (1−y)·log(1−p)]. Du vergleichst sie mit der eingebauten "
                    "Funktion.",
  skript="Kapitel 7 „Loss-Funktionen und Maximum Likelihood“, Abschnitt „Woher kommt die "
         "Kreuzentropie? Maximum Likelihood“",
  aufgabe="`p` enthält acht vorhergesagte Wahrscheinlichkeiten für die Klasse 1, `y` die acht Labels. "
          "Rechnen Sie die binäre Kreuzentropie als Mittelwert von −[y·log p + (1 − y)·log(1 − p)] "
          "aus, mit `torch.log` und `.mean()`. Kommt dasselbe heraus wie bei der eingebauten "
          "`torch.nn.BCELoss`?",
  vorlage="bce = ...\nbce_builtin = torch.nn.BCELoss()(p, y)\n"
          "print(bce, bce_builtin)",
  hinweise=["Die Formel Stück für Stück: `y * torch.log(p)` und `(1 - y) * torch.log(1 - p)`, addiert, "
            "mit Minus davor, gemittelt.",
            "`bce = -(y * torch.log(p) + (1 - y) * torch.log(1 - p)).mean()`."],
  aufloesung="Beide ergeben rund 1,147. Der Wert ist hoch, weil das Modell mehrere Punkte mit großer "
             "Sicherheit falsch einordnet: Der erste Punkt hat das Label 0, vorhergesagt sind 0,76.\n\n"
             "`torch.nn.BCELoss` rechnet auf Wahrscheinlichkeiten und fängt log 0 ab, indem es den "
             "Logarithmus bei −100 abschneidet; das Skript nennt das ein Pflaster. Stabil rechnet "
             "`torch.nn.BCEWithLogitsLoss`, das die Logits vor der Sigmoidfunktion bekommt.",
  ops=["log", "mean", "nn.BCELoss"],
  signatur="p, y: (n,) -> bce: (), bce_builtin: ()",
  setup=lambda r: dict(p=r.uniform(0.05, 0.95, size=8), y=(r.random(8) > 0.5).astype(np.float32)),
  ref=lambda d: (lambda b: dict(bce=b, bce_builtin=b))(-(d["y"] * np.log(d["p"]) + (1 - d["y"]) * np.log(1 - d["p"])).mean()),
  torch="bce = -(y * torch.log(p) + (1 - y) * torch.log(1 - p)).mean()\n"
        "bce_builtin = torch.nn.BCELoss()(p, y)\n"
        "print(bce, bce_builtin)",
  hinweiskette=True)

T(id="3.9", welt=W, titel="Kreuzentropie mit drei Klassen",
  quelle="Kap. 7; assess loss-funktionen (CrossEntropyLoss)",
  lernziel="`log_softmax` und die Auswahl der richtigen Klasse ergeben zusammen die Kreuzentropie.",
  skript="Kapitel 7 „Loss-Funktionen und Maximum Likelihood“",
  aufgabe="Fünf Datenpunkte, drei Klassen: `logits` enthält je Zeile die drei Logits, `y` die "
          "richtigen Klassen. Rechnen Sie die Kreuzentropie von Hand: `torch.log_softmax` macht aus "
          "jeder Zeile logarithmierte Wahrscheinlichkeiten, davon zählt nur der Eintrag der richtigen "
          "Klasse, und der Loss ist das Negative des Mittelwerts. Stimmt er mit "
          "`torch.nn.CrossEntropyLoss` überein?",
  vorlage="log_p = torch.log_softmax(logits, dim=1)\n\n"
          "# je Zeile der Eintrag der richtigen Klasse\nrichtig = log_p[torch.arange(5), y]\n\nce = ...\n"
          "ce_builtin = torch.nn.CrossEntropyLoss()(logits, y)\n"
          "print(ce, ce_builtin)",
  hinweise=["Der Loss ist das Negative des Mittelwerts von `richtig`.",
            "`ce = -richtig.mean()`."],
  aufloesung="Beide ergeben rund 1,145. `torch.nn.CrossEntropyLoss` nimmt Logits, keine "
             "Wahrscheinlichkeiten, und rechnet die Softmax selbst.\n\n"
             "Wer vorher noch eine Softmax anwendet, rechnet sie zweimal; hier käme dann 1,047 heraus. "
             "Beim Training sinkt der Loss trotzdem brav, und nichts deutet auf den Fehler hin.",
  ops=["log_softmax", "one_hot", "nn.CrossEntropyLoss"],
  signatur="logits: (5, 3), y: (5,) -> ce: (), ce_builtin: ()",
  setup=lambda r: dict(logits=r.normal(size=(5, 3)), y=np.array([0, 2, 1, 1, 0])),
  ref=lambda d: (lambda ls: dict(ce=-ls[np.arange(5), d["y"]].mean(), ce_builtin=-ls[np.arange(5), d["y"]].mean()))(
      d["logits"] - np.log(np.exp(d["logits"]).sum(1, keepdims=True))),
  torch="log_p = torch.log_softmax(logits, dim=1)\n\n"
        "# je Zeile der Eintrag der richtigen Klasse\nrichtig = log_p[torch.arange(5), y]\n\n"
        "ce = -richtig.mean()\n"
        "ce_builtin = torch.nn.CrossEntropyLoss()(logits, y)\n"
        "print(ce, ce_builtin)",
  hinweiskette=True)

T(id="3.10", welt=W, titel="Die Ableitung der Kreuzentropie nach dem Logit",
  quelle="Blatt 5, Aufgabe 1b",
  lernziel="Autograd bestätigt L′(z) = σ(z) − y.",
  skript="Kapitel 8 „Gradientenabstieg“, Abschnitt „Und zurück zur logistischen Regression“",
  aufgabe="Leitet man die binäre Kreuzentropie nach dem Logit z ab, kommt etwas überraschend "
          "Einfaches heraus. Im Editor rechnet PyTorch die Ableitung mit `backward()` aus. Ergänzen "
          "Sie daneben σ(z) − y und vergleichen Sie die beiden Zeilen.",
  vorlage="z.requires_grad_(True)\ns = torch.sigmoid(z)\n"
          "L = -(y * torch.log(s) + (1 - y) * torch.log(1 - s)).sum()\nL.backward()\ngrad = z.grad\n\n"
          "# zum Vergleich: σ(z) − y\nvergleich = ...\n\nprint(grad)\n"
          "print(vergleich)",
  hinweise=["σ(z) ist `torch.sigmoid(z)`.",
            "`vergleich = torch.sigmoid(z) - y`."],
  aufloesung="Beide Zeilen stimmen überein: dL/dz = σ(z) − y. Alle Logarithmen und Sigmoidfunktionen "
             "heben sich gegenseitig auf; das Skript rechnet es in vier Zeilen vor.\n\n"
             "Praktisch heißt das: Der Gradient ist genau der Vorhersagefehler. Ein Punkt, bei dem sich "
             "das Modell sicher irrt, zieht am stärksten; einer, den es richtig einordnet, kaum.",
  ops=["sigmoid", "log", "backward"],
  signatur="z: (n,), y: (n,) -> grad: (n,)",
  setup=lambda r: dict(z=r.normal(size=6), y=(r.random(6) > 0.5).astype(np.float32)),
  ref=lambda d: dict(grad=_sig(d["z"]) - d["y"], vergleich=_sig(d["z"]) - d["y"]),
  torch="z.requires_grad_(True)\ns = torch.sigmoid(z)\n"
        "L = -(y * torch.log(s) + (1 - y) * torch.log(1 - s)).sum()\nL.backward()\ngrad = z.grad\n\n"
        "# zum Vergleich: σ(z) − y\nvergleich = torch.sigmoid(z) - y\n\nprint(grad)\n"
        "print(vergleich)",
  hinweiskette=True)


def _check_logreg(ns, d):
    # σ(x·w) > 0.5 ist dasselbe wie x·w > 0, also rechnet der Grader die Genauigkeit aus `w` nach.
    gefordert(ns, "w", "acc")
    y = np.asarray(d["y"], dtype=np.float64)
    acc = float((linear_vorhersage(ns["w"], d["X"], 3) == y).mean())
    nachgerechnet(ns["acc"], acc, "acc")
    assert acc >= 0.95, f"Genauigkeit {acc:.2f} < 0.95"


T(id="3.11", welt=W, titel="Logistische Regression trainieren",
  quelle="Blatt 5 Aufgabe 1b; Kap. 8 „Zurück zur logistischen Regression“",
  lernziel="Die Regel lautet w ← w + (ρ/n)·Xᵀ·(y − σ(Xw)). Sie ist die Perzeptronregel mit σ.",
  skript="Kapitel 8 „Gradientenabstieg“, Abschnitt „Und zurück zur logistischen Regression“",
  aufgabe="Logistische Regression ist die Perzeptronregel mit der Sigmoidfunktion statt der Stufe: w "
          "← w + (ρ/n)·Xᵀ·(y − σ(Xw)), angewandt auf alle n = 60 Punkte zugleich. Die Schleife steht "
          "im Editor; ergänzen Sie das Update.",
  vorlage="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nw = torch.zeros(3)\nrho = 0.05\n\n"
          "for epoche in range(100):\n    p = torch.sigmoid(X1 @ w)\n"
          "    # die Regel für alle Punkte zugleich\n    w = ...\n\np = torch.sigmoid(X1 @ w)\n"
          "acc = ((p > 0.5).float() == y).float().mean()\n"
          "print(acc)",
  hinweise=["Wie das Update in 2.7, nur mit `p` statt der Stufe und geteilt durch die Zahl der Punkte.",
            "`w = w + rho * X1.T @ (y - p) / len(X)`."],
  aufloesung="Die Genauigkeit ist 1,0. Der Unterschied zur Perzeptronregel: Jetzt trägt jeder Punkt bei, "
             "auch ein richtig eingeordneter, und zwar umso weniger, je sicherer das Modell bei ihm ist.\n"
             "\n"
             "Darum kommt das Verfahren auch auf Daten zur Ruhe, die sich nicht sauber trennen lassen. "
             "Das Skript nennt die Regel „buchstäblich die Perzeptronregel“; nur steht σ, wo vorher die "
             "Stufe stand.",
  ops=["sigmoid", "@", ".T"],
  signatur="X: (60, 2), y: (60,) -> w: (3,), acc (der Grader rechnet die Genauigkeit aus w nach)",
  setup=lambda r: dict(zip(("X", "y"), blobs(r, n=60, std=1.0, abstand=1.5))),
  check=_check_logreg,
  torch="X1 = torch.cat([torch.ones(len(X), 1), X], dim=1)\nw = torch.zeros(3)\nrho = 0.05\n\n"
        "for epoche in range(100):\n    p = torch.sigmoid(X1 @ w)\n"
        "    # die Regel für alle Punkte zugleich\n"
        "    w = w + rho * X1.T @ (y - p) / len(X)\n\np = torch.sigmoid(X1 @ w)\n"
        "acc = ((p > 0.5).float() == y).float().mean()\n"
        "print(acc)",
  hinweiskette=True)

T(id="3.12", welt=W, titel="Precision und Recall eines Rissdetektors",
  quelle="Skript Kap. 1 Übung (Rissdetektor)",
  lernziel="Du zählst TP, FP und FN aus zwei Label-Tensoren.",
  skript="Kapitel 1 „Was ist Deep Learning?“, Übung",
  aufgabe="Ein Rissdetektor hat 200 Bauteile untersucht. `y_true` sagt, welche wirklich einen Riss "
          "haben, `y_pred`, welche er gemeldet hat; 1 heißt Riss. Wie viele seiner Meldungen stimmen "
          "(Precision), und wie viele der echten Risse findet er (Recall)?",
  vorlage="# richtig gemeldete Risse\ntp = (y_true * y_pred).sum()\n"
          "print(tp, y_pred.sum(), y_true.sum())\n\n"
          "# Anteil richtiger unter allen Meldungen\nprecision = ...\n\n"
          "# Anteil gefundener unter allen echten Rissen\n"
          "recall = ...",
  hinweise=["Precision teilt durch die Zahl aller Meldungen, Recall durch die Zahl aller echten Risse.",
            "`precision = tp / y_pred.sum()` und `recall = tp / y_true.sum()`."],
  aufloesung="Precision 0,8, Recall 0,6: 24 von 30 Meldungen sind echte Risse, aber nur 24 von 40 Rissen "
             "werden gefunden. Derselbe Zähler, zwei Nenner, zwei ganz verschiedene Aussagen.\n\n"
             "Welche zählt, hängt davon ab, was ein Fehler kostet: ein übersehener Riss oder ein unnötig "
             "untersuchtes Bauteil. Eine Prozentzahl allein sagt deshalb nichts, solange nicht "
             "dabeisteht, welche der beiden sie ist.",
  ops=["*", "sum", "/"],
  signatur="y_true, y_pred: (200,) -> precision, recall",
  setup=lambda r: dict(y_true=np.r_[np.ones(24), np.ones(16), np.zeros(6), np.zeros(154)],
                       y_pred=np.r_[np.ones(24), np.zeros(16), np.ones(6), np.zeros(154)]),
  ref=lambda d: dict(precision=24 / 30, recall=24 / 40),
  torch="# richtig gemeldete Risse\ntp = (y_true * y_pred).sum()\n"
        "print(tp, y_pred.sum(), y_true.sum())\n\n"
        "# Anteil richtiger unter allen Meldungen\nprecision = tp / y_pred.sum()\n\n"
        "# Anteil gefundener unter allen echten Rissen\n"
        "recall = tp / y_true.sum()",
  hinweiskette=True)

T(id="3.13", welt=W, titel="Logit und Chancen",
  quelle="Kap. 6 (Odds); Skript Kap. 6 Übung 3",
  lernziel="Der Logit ist log(p/(1−p)). Es gilt σ(logit(p)) = p. Bei p = 0.5 stehen die Chancen 1 zu 1.",
  skript="Kapitel 6 „Logistische Regression“, Abschnitt „Sigmoid und Logit“",
  aufgabe="Der Logit ist die Umkehrung der Sigmoidfunktion und rechnet in Chancen (Odds): log(p/(1 − "
          "p)). In `p` stehen 0,1, 0,5, 0,9 und 0,99. Schicken Sie die Logits mit `torch.sigmoid` "
          "zurück. Und welche Chance gehört zu p = 0,5?",
  vorlage="logit = torch.logit(p)\n\n# wieder durch die Sigmoidfunktion\nzurueck = ...\nprint(logit)\n"
          "print(zurueck)\n\n# die Chance p/(1 − p) bei p = 0,5\n"
          "odds_halb = ...",
  hinweise=["`torch.sigmoid(logit)`; für die Chance setzen Sie 0,5 in p/(1 − p) ein.",
            "`zurueck = torch.sigmoid(logit)` und `odds_halb = 0.5 / (1 - 0.5)`, also 1."],
  aufloesung="Die Logits sind −2,20, 0, 2,20 und 4,60, und die Sigmoidfunktion macht daraus wieder die "
             "Wahrscheinlichkeiten. Bei p = 0,5 stehen die Chancen 1 zu 1, und der Logit ist 0.\n\n"
             "Logits sind also keine „fast Wahrscheinlichkeiten“, sondern logarithmierte Chancen: Steigt "
             "der Logit um ln 2 ≈ 0,69, verdoppeln sich die Chancen, gleich wo man startet. 0,9 und 0,99 "
             "liegen als Wahrscheinlichkeiten nah beieinander, als Logits 2,4 auseinander.",
  ops=["log", "sigmoid"],
  signatur="logit: (4,), zurueck: (4,), odds_halb: ()",
  setup=lambda r: dict(p=np.array([0.1, 0.5, 0.9, 0.99])),
  rtol=1e-3,
  ref=lambda d: (lambda p: dict(logit=np.log(p / (1 - p)), zurueck=p, odds_halb=1.0))(d["p"].astype(np.float64)),
  torch="logit = torch.logit(p)\n\n# wieder durch die Sigmoidfunktion\nzurueck = torch.sigmoid(logit)\n"
        "print(logit)\nprint(zurueck)\n\n# die Chance p/(1 − p) bei p = 0,5\n"
        "odds_halb = 0.5 / (1 - 0.5)",
  hinweiskette=True)
