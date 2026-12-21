"""Welt 10 – GANs, Destillation, Adversarial Attacks (Kap. 22/25/27).

Seit dem 27.11.2026 im Format „Frage, Gerüst, Auflösung“ (Maßstab für Aufgabentexte): `aufgabe`
ist die Frage, `vorlage` steht beim Betreten der Aufgabe im Editor (Lücken sind `...`), `aufloesung`
erscheint nach dem Bestehen. Anrede „Sie“, Fachbegriffe wie im Fach. Quelle, Lernziel, Daten und
Prüfung sind aus der früheren Fassung übernommen; die steht in der Git-Geschichte. 10.4 fragt seitdem
nach den beiden Losses statt nach `gestiegen = True` (Maßstab Punkt 6).
"""
import numpy as np

from . import T, aufrufbar, fehlertext, grad_summe, linear_wie, tensor_wie


def _sm(z):
    e = np.exp(z - z.max())
    return e / e.sum()


W = "10 GANs, Destillation, Adversarial"

T(id="10.1", welt=W, titel="Softmax mit Temperatur",
  quelle="Skript Kap. 25 Übung 1–2",
  lernziel="Die Logits (3, 1, 0) ergeben bei T = 1 und T = 2 verschiedene Verteilungen. Eine höhere Temperatur macht "
                    "sie weicher und zeigt das dunkle Wissen.",
  skript="Kapitel 25 „Destillation“, Abschnitt „Dark Knowledge“",
  aufgabe="Die Logits (3, 1, 0) stehen in `z`. Der Softmax mit Temperatur T teilt sie erst durch T: p "
          "= softmax(z/T). Welche Wahrscheinlichkeit bekommt die größte Klasse bei T = 1, und welche "
          "bei T = 2? Schätzen Sie zuerst; e³ ist etwa 20,1.\n\n"
          "Ergänzen Sie die Verteilung bei T = 2.",
  vorlage="p_T1 = torch.softmax(z / 1, dim=0)\n"
          "# dieselben Logits bei der Temperatur 2\np_T2 = ...\nprint(p_T1)\n"
          "print(p_T2)",
  hinweise=["Wie in der Zeile darüber, nur durch 2 geteilt.",
            "`p_T2 = torch.softmax(z / 2, dim=0)`."],
  aufloesung="Bei T = 1 bekommt die größte Klasse 0,84, bei T = 2 nur noch 0,63: (0,84, 0,11, 0,04) "
             "gegen (0,63, 0,23, 0,14). Die Reihenfolge bleibt, die Verteilung wird weicher.\n\n"
             "Das Modell weiß mehr, als sein Urteil verrät. Die kleinen Wahrscheinlichkeiten der "
             "falschen Klassen tragen Information: Eine 7 sieht eher wie eine 1 aus als wie eine 0. Das "
             "Skript nennt das dunkle Wissen, eine höhere Temperatur holt es hervor, und darum lernt der "
             "Schüler bei der Destillation aus weichen Urteilen.",
  ops=["softmax", "/"],
  signatur="p_T1: (3,), p_T2: (3,)",
  setup=lambda r: dict(z=np.array([3., 1, 0])),
  ref=lambda d: dict(p_T1=_sm(d["z"].astype(np.float64)), p_T2=_sm(d["z"].astype(np.float64) / 2)),
  torch="p_T1 = torch.softmax(z / 1, dim=0)\n"
        "# dieselben Logits bei der Temperatur 2\np_T2 = torch.softmax(z / 2, dim=0)\nprint(p_T1)\n"
        "print(p_T2)",
  hinweiskette=True)

T(id="10.2", welt=W, titel="Der Distillation Loss",
  quelle="Kap. 25 (Hinton et al.); Skript Kap. 25 Übung 3",
  lernziel="Der Loss ist T²·KL(softmax(t/T) ‖ softmax(s/T)), gemittelt über den Batch.",
  skript="Kapitel 25 „Destillation“, Abschnitt „Distillation Loss“",
  aufgabe="Der Schüler soll die ganze Verteilung des Lehrers lernen, nicht nur sein Urteil. Der "
          "Distillation Loss ist T²·KL(p ‖ q), mit p = softmax(lehrer/T) für den Lehrer, q = "
          "softmax(schueler/T) für den Schüler und T = 2.\n\n"
          "`F.kl_div(eingabe, ziel)` erwartet als Eingabe Log-Wahrscheinlichkeiten und als Ziel "
          "Wahrscheinlichkeiten. Wer kommt auf welchen Platz? Ergänzen Sie die beiden.",
  vorlage="T_ = 2.0\np = torch.softmax(lehrer / T_, dim=-1)\n"
          "log_q = torch.log_softmax(schueler / T_, dim=-1)\n\nF = torch.nn.functional\n"
          "# erst Log-Wahrscheinlichkeiten, dann das Ziel\n"
          "kl = F.kl_div(..., ..., reduction=\"batchmean\")\nloss = T_ ** 2 * kl\n"
          "print(loss)",
  hinweise=["Das Ziel ist der Lehrer. Der Schüler kommt als Logarithmus.",
            "`F.kl_div(log_q, p, reduction=\"batchmean\")`."],
  aufloesung="Der Schüler kommt als `log_q` auf den ersten Platz, der Lehrer als `p` auf den zweiten, "
             "denn er ist das Ziel. Der Loss ist dann 1,49. Vertauscht man die beiden, kommt `nan` "
             "heraus.\n\n"
             "Der Faktor T² hat einen Grund: Die Gradienten dieses Terms schrumpfen mit 1/T², einmal "
             "durch die Kettenregel bei z/T und einmal, weil beide Verteilungen bei großem T fast "
             "gleichverteilt sind. Ohne T² müsste man bei jeder neuen Temperatur das Gewicht neu "
             "einstellen.",
  ops=["softmax", "log_softmax", "sum", "mean"],
  signatur="lehrer, schueler: (4, 5), T = 2 -> loss: ()",
  setup=lambda r: dict(lehrer=r.normal(scale=2, size=(4, 5)), schueler=r.normal(size=(4, 5))),
  rtol=1e-3,
  ref=lambda d: (lambda p, ls: dict(loss=4 * (p * (np.log(p) - ls)).sum(1).mean()))(
      np.apply_along_axis(_sm, 1, d["lehrer"] / 2), np.log(np.apply_along_axis(_sm, 1, d["schueler"] / 2))),
  torch="T_ = 2.0\np = torch.softmax(lehrer / T_, dim=-1)\n"
        "log_q = torch.log_softmax(schueler / T_, dim=-1)\n\nF = torch.nn.functional\n"
        "# erst Log-Wahrscheinlichkeiten, dann das Ziel\n"
        "kl = F.kl_div(log_q, p, reduction=\"batchmean\")\nloss = T_ ** 2 * kl\n"
        "print(loss)",
  hinweiskette=True)

T(id="10.3", welt=W, titel="Wie klein ist ein Angriff?",
  quelle="Skript Kap. 27 Übung 1–2",
  lernziel="Der Angriff ist x′ = x + ε·sign(∇ₓL). Jede Komponente ändert sich um genau ε, hier etwa 5/255.",
  skript="Kapitel 27 „Adversarial Attacks und Polysemie“, Übung 1 bis 2",
  aufgabe="Das Bild `x` hat drei Pixel zwischen 0 und 1, `g` ist der Gradient des Loss nach "
          "ihnen, und ε = 0,02 steht in `eps`. Der Angriff geht x′ = x + ε·sign(g). Um wie viele der "
          "255 Helligkeitsstufen ändert sich ein Pixel höchstens?\n\n"
          "Ergänzen Sie den Schritt; `g.sign()` liefert das Vorzeichen jedes Eintrags.",
  vorlage="print(g)\nx_adv = ...\n"
          "# die größte Änderung, in Stufen von 255\n"
          "max_aenderung_8bit = (x_adv - x).abs().max() * 255\n"
          "print(x_adv, max_aenderung_8bit)",
  hinweise=["Addiert wird ε mal das Vorzeichen, nicht ε mal der Gradient.",
            "`x_adv = x + eps * g.sign()`."],
  aufloesung="Jedes Pixel ändert sich um genau ε = 0,02, also um 5,1 der 255 Stufen: x′ = (0,52, 0,18, "
             "0,92).\n\n"
             "`sign` wirft den Betrag des Gradienten weg und behält nur die Richtung, darum ändert sich "
             "kein Pixel mehr als die anderen. So wenig sieht kein Mensch; das Netz sieht es trotzdem.",
  ops=["sign", "*", "+"],
  signatur="x_adv: (3,), max_aenderung_8bit: () – die größte Änderung, in 8-Bit-Stufen (mal 255)",
  setup=lambda r: dict(x=np.array([0.5, 0.2, 0.9]), g=np.array([0.03, -0.07, 0.01]), eps=0.02),
  rtol=1e-3,
  ref=lambda d: dict(x_adv=np.array([0.52, 0.18, 0.92]), max_aenderung_8bit=0.02 * 255),
  torch="print(g)\nx_adv = x + eps * g.sign()\n"
        "# die größte Änderung, in Stufen von 255\n"
        "max_aenderung_8bit = (x_adv - x).abs().max() * 255\n"
        "print(x_adv, max_aenderung_8bit)",
  hinweiskette=True)

T(id="10.4", welt=W, titel="Ein Angriff mit dem Gradienten nach der Eingabe",
  quelle="Kap. 27 (Adversarial Attacks)",
  lernziel="Du leitest nach der Eingabe ab, nicht nach den Gewichten. Der Loss steigt dadurch.",
  skript="Kapitel 27 „Adversarial Attacks und Polysemie“, Abschnitt „Wie wird's gemacht?“",
  aufgabe="Ein Klassifikator rechnet p = σ(w·x); das richtige Label ist 1, der Loss L = −log p. "
          "Diesmal wird nach der Eingabe `x` abgeleitet, nicht nach `w`. Wie stark steigt der Loss "
          "nach einem FGSM-Schritt mit ε = 0,1?\n\n"
          "Ergänzen Sie die Richtung des Schritts: das Vorzeichen des Gradienten nach x.",
  vorlage="y = torch.tensor([1.0])\nbce = torch.nn.BCELoss()\n\ndef verlust(x):\n"
          "    p = torch.sigmoid(torch.dot(x, w)).reshape(1)\n    return bce(p, y)\n\n"
          "x.requires_grad_(True)\nloss = verlust(x)\nloss.backward()\n"
          "# das Vorzeichen des Gradienten nach x\nrichtung = ...\nx_adv = x.detach() + 0.1 * richtung\n"
          "loss_adv = verlust(x_adv)\n"
          "print(loss.item(), loss_adv.item())",
  hinweise=["Nach `loss.backward()` steht der Gradient in `x.grad`; das Vorzeichen liefert `.sign()`.",
            "`richtung = x.grad.sign()`."],
  aufloesung="Der Loss steigt von 0,32 auf 0,46. Für die Backpropagation ist die Eingabe nur ein "
             "weiteres Blatt im Rechengraphen, und der Gradient nach x zeigt dorthin, wo der Loss "
             "wächst. Das Skript nennt es Gradientenabstieg im Eingaberaum statt im Gewichtsraum.\n\n"
             "Das `.detach()` löst x danach vom Graphen, damit `x_adv` ein frischer Tensor ist und der "
             "zweite Loss nicht an den ersten Gradienten gerät.",
  ops=["sigmoid", "nn.BCELoss", "backward", "sign"],
  signatur="w, x: (4,), y = 1 -> richtung: (4,) – das Vorzeichen des Gradienten nach der Eingabe; loss, loss_adv: ()",
  setup=lambda r: dict(w=r.normal(size=4), x=r.normal(size=4)),
  ref=lambda d: (lambda s, w, x: (lambda xa: dict(richtung=np.sign((s - 1) * w), loss=-np.log(s), loss_adv=-np.log(1 / (1 + np.exp(-(w @ xa))))))(x + 0.1 * np.sign((s - 1) * w)))(1 / (1 + np.exp(-(d["w"] @ d["x"]))), d["w"], d["x"]),
  torch="y = torch.tensor([1.0])\nbce = torch.nn.BCELoss()\n\ndef verlust(x):\n"
        "    p = torch.sigmoid(torch.dot(x, w)).reshape(1)\n    return bce(p, y)\n\n"
        "x.requires_grad_(True)\nloss = verlust(x)\nloss.backward()\n"
        "# das Vorzeichen des Gradienten nach x\nrichtung = x.grad.sign()\n"
        "x_adv = x.detach() + 0.1 * richtung\nloss_adv = verlust(x_adv)\n"
        "print(loss.item(), loss_adv.item())",
  hinweiskette=True)

T(id="10.5", welt=W, titel="Die beiden Losses eines GAN",
  quelle="Kap. 22; assess gans",
  lernziel="Es gilt L_D = −[log D(x) + log(1 − D(G(z)))] und L_G = −log D(G(z)). Die zweite Form sättigt nicht.",
  skript="Kapitel 22 „Generative Adversarial Networks“, Abschnitt „GAN-Training“",
  aufgabe="Der Diskriminator sagt zu einem echten Bild D(x) = 0,9 und zu einem erzeugten D(G(z)) = "
          "0,2. Welcher Loss ist größer: der des Diskriminators, L_D = −[log D(x) + log(1 − "
          "D(G(z)))], oder der des Generators, L_G = −log D(G(z))?\n\n"
          "Ergänzen Sie L_D noch einmal mit der eingebauten Kreuzentropie: für das echte Bild mit "
          "Ziel 1, für das erzeugte mit Ziel 0.",
  vorlage="echt_teil = torch.log(d_echt)\nfake_teil = torch.log(1 - d_fake)\n"
          "L_D = -(echt_teil + fake_teil).sum()\nL_G = -torch.log(d_fake).sum()\nprint(L_D, L_G)\n\n"
          "# dasselbe L_D mit der eingebauten Kreuzentropie\nbce = torch.nn.BCELoss()\n"
          "L_D_bce = bce(d_echt, torch.ones(1)) + ...\n"
          "print(L_D_bce)",
  hinweise=["Das erzeugte Bild soll der Diskriminator als falsch erkennen, sein Ziel ist also 0.",
            "`bce(d_fake, torch.zeros(1))`."],
  aufloesung="L_D ist 0,33, L_G ist 1,61: Der Diskriminator liegt gut, der Generator noch schlecht. "
             "Beide sind nur die binäre Kreuzentropie, zweimal benutzt, und darum stimmen `L_D` und "
             "`L_D_bce` überein.\n\n"
             "Der Generator nimmt −log D(G(z)) statt log(1 − D(G(z))), weil die zweite Form sättigt: Ist "
             "der Diskriminator zu schnell zu gut, kommt beim Generator kaum Gradient an. Das Skript "
             "rechnet vor, dass die Ableitung dort etwa 0 ist und bei der ersten Form etwa −1.",
  ops=["log", "nn.BCELoss"],
  signatur="L_D: (), L_G: (), L_D_bce: () – dasselbe L_D noch einmal über die eingebaute BCE",
  setup=lambda r: dict(d_echt=np.array([0.9]), d_fake=np.array([0.2])),
  ref=lambda d: dict(L_D=-(np.log(0.9) + np.log(0.8)), L_G=-np.log(0.2), L_D_bce=-(np.log(0.9) + np.log(0.8))),
  torch="echt_teil = torch.log(d_echt)\nfake_teil = torch.log(1 - d_fake)\n"
        "L_D = -(echt_teil + fake_teil).sum()\nL_G = -torch.log(d_fake).sum()\nprint(L_D, L_G)\n\n"
        "# dasselbe L_D mit der eingebauten Kreuzentropie\nbce = torch.nn.BCELoss()\n"
        "L_D_bce = bce(d_echt, torch.ones(1)) + bce(d_fake, torch.zeros(1))\n"
        "print(L_D_bce)",
  hinweiskette=True)

# Entscheidung 3 aus dem Grader-Durchgang 001 (13.11.2026): der Grader baut Generator und Diskriminator
# selbst und ruft die beiden Schritte damit auf. Vorher genügten zwei hingeschriebene `True`.
_GAN_Z = np.array([[0.4, -1.2], [-0.7, 0.3], [1.1, 0.9], [-0.2, -0.5]])
_GAN_X = np.array([[0.2, -0.9, 1.4], [-1.1, 0.6, -0.3], [0.8, 0.1, 0.5], [-0.4, 1.3, -1.0]])


def _check_gan(ns, d):
    d_schritt = aufrufbar(ns, "d_schritt", "baut Generator und Diskriminator selbst und ruft den D-Schritt damit auf")
    g_schritt = aufrufbar(ns, "g_schritt", "ruft den G-Schritt mit denselben beiden Netzen auf")
    G, D = linear_wie(ns, 2, 3), linear_wie(ns, 3, 1)
    z, x_echt = tensor_wie(ns, _GAN_Z), tensor_wie(ns, _GAN_X)
    teile = [G.weight, G.bias, D.weight, D.bias]

    for name, fn, args in (("d_schritt", d_schritt, (G, D, z, x_echt)), ("g_schritt", g_schritt, (G, D, z))):
        for p in teile:
            p.grad = None
        try:
            fn(*args)
        except Exception as e:  # noqa: BLE001 -- der Fehler gehört als Rückmeldung auf die Seite
            raise AssertionError(f"`{name}(...)` bricht ab: {fehlertext(e)}") from None
        if name == "d_schritt":
            if grad_summe(D.weight) == 0:
                raise AssertionError("Nach dem D-Schritt hat der Diskriminator keinen Gradienten. Fehlt "
                                     "`backward()`, oder geht der Loss gar nicht durch D?")
            if grad_summe(G.weight) > 0:
                raise AssertionError("Nach dem D-Schritt hat der Generator einen Gradienten. Fehlt `detach()` "
                                     "hinter dem Ausgang des Generators?")
        elif grad_summe(G.weight) == 0:
            raise AssertionError("Nach dem G-Schritt hat der Generator keinen Gradienten. Hier soll der "
                                 "Gradient durch D hindurch bis in G fließen, hier steht also kein `detach()`.")


T(id="10.6", welt=W, titel="Wo der Generator nichts lernen darf",
  quelle="Kap. 22 (Training im Wechsel); assess gans",
  lernziel="Im D-Schritt steht `fake.detach()`. Der Generator bekommt dadurch keinen Gradienten.",
  skript="Kapitel 22 „Generative Adversarial Networks“, Abschnitt „GAN-Training“",
  aufgabe="Ein GAN trainiert Generator G und Diskriminator D im Wechsel. Im D-Schritt darf nur D "
          "einen Gradienten bekommen, im G-Schritt soll der Gradient durch D hindurch bis in G "
          "fließen. An welcher Stelle muss der Rechengraph im D-Schritt abgeschnitten werden?\n\n"
          "`.detach()` schneidet ihn hinter einem Tensor ab. Ergänzen Sie in beiden Schritten, was D "
          "für die erzeugten Daten bekommt. Geprüft wird mit einem eigenen Generator und "
          "Diskriminator: Danach wird nachgesehen, welches Netz einen Gradienten hat.",
  vorlage="bce = torch.nn.BCELoss()\n\ndef d_schritt(G, D, z, x_echt):\n"
          "    echt = torch.sigmoid(D(x_echt))\n"
          "    # erzeugte Daten: nur D soll lernen\n    falsch = torch.sigmoid(D(...))\n"
          "    eins = torch.ones(*echt.shape)\n    null = torch.zeros(*falsch.shape)\n"
          "    verlust = bce(echt, eins) + bce(falsch, null)\n    verlust.backward()\n\n"
          "def g_schritt(G, D, z):\n"
          "    # der Gradient soll bis in G fließen\n    score = torch.sigmoid(D(...))\n"
          "    bce(score, torch.ones(*score.shape)).backward()\n\n"
          "# Wer hat nach dem D-Schritt einen Gradienten?\n"
          "G, D = torch.nn.Linear(2, 3), torch.nn.Linear(3, 1)\n"
          "z, x_echt = torch.randn(4, 2), torch.randn(4, 3)\nd_schritt(G, D, z, x_echt)\n"
          "print(\"G:\", G.weight.grad is not None)\n"
          "print(\"D:\", D.weight.grad is not None)",
  hinweise=["Der Schnitt sitzt zwischen Generator und Diskriminator, hinter `G(z)`, und nur im "
            "D-Schritt.",
            "`D(G(z).detach())` im D-Schritt, `D(G(z))` im G-Schritt."],
  aufloesung="Im D-Schritt steht `D(G(z).detach())`: Die erzeugten Daten sind für den Rechengraphen dann "
             "nur noch Zahlen, und in G kommt nichts an. Ohne den Schnitt lernte der Generator, den "
             "Diskriminator besser zu machen, also gegen sich selbst.\n\n"
             "Im G-Schritt fehlt der Schnitt mit Absicht. Dabei bekommt auch D einen Gradienten; im "
             "echten Training ändert der Optimizer des Generators trotzdem nur G. Das `detach()` ist der "
             "Schalter zwischen den beiden Fällen.",
  ops=["nn.Linear", "detach", "backward"],
  signatur="d_schritt(G, D, z, x_echt), g_schritt(G, D, z) -> None; der Grader baut G, D, z und x_echt selbst und "
           "sieht danach die Gradienten seiner eigenen Netze an",
  check=_check_gan,
  torch="bce = torch.nn.BCELoss()\n\ndef d_schritt(G, D, z, x_echt):\n"
        "    echt = torch.sigmoid(D(x_echt))\n"
        "    # erzeugte Daten: nur D soll lernen\n"
        "    falsch = torch.sigmoid(D(G(z).detach()))\n    eins = torch.ones(*echt.shape)\n"
        "    null = torch.zeros(*falsch.shape)\n"
        "    verlust = bce(echt, eins) + bce(falsch, null)\n    verlust.backward()\n\n"
        "def g_schritt(G, D, z):\n"
        "    # der Gradient soll bis in G fließen\n    score = torch.sigmoid(D(G(z)))\n"
        "    bce(score, torch.ones(*score.shape)).backward()\n\n"
        "# Wer hat nach dem D-Schritt einen Gradienten?\n"
        "G, D = torch.nn.Linear(2, 3), torch.nn.Linear(3, 1)\n"
        "z, x_echt = torch.randn(4, 2), torch.randn(4, 3)\nd_schritt(G, D, z, x_echt)\n"
        "print(\"G:\", G.weight.grad is not None)\n"
        "print(\"D:\", D.weight.grad is not None)",
  hinweiskette=True)
