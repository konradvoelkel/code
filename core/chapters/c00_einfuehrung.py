# flake8: NOQA E501
from core.text import Page, VerbatimStep

CHAPTER_TITLE = "Einführung"


class Willkommen(Page):
    title = "Willkommen zu EiDL interaktiv"

    class torch_importieren(VerbatimStep):
        """
Hier üben Sie die Programmieraufgaben zur Vorlesung *Einführung in Deep Learning*. Alles läuft im Browser, ohne Installation.

Sie schreiben PyTorch-Code wie in Vorlesung und Übungsblättern, und es rechnet auch PyTorch: Fassung 2.13, für den
Browser gebaut ([pyodide-pytorch](https://github.com/mmtftr/pyodide-pytorch)), auf einem Prozessorkern. Mit demselben
`torch.manual_seed` gibt Ihr Code hier und zu Hause dieselben Zufallszahlen. Es fehlt, was eine Grafikkarte oder einen
Compiler braucht (`torch.cuda`, `torch.compile`), und torchvision. Dafür lädt die Seite einmal rund 40 MB, sobald Sie
zum ersten Mal in den Editor klicken. Kleine Netze trainieren hier in Sekunden; große Modelle trainieren Sie weiterhin lokal.

Führen Sie zum Start diesen Code im Editor aus:

__program_indented__
        """

        program = """\
import torch

x = torch.tensor([1.0, 2.0, 3.0], requires_grad=True)
y = (x ** 2).sum()
y.backward()
print(x.grad)
"""

    final_text = """
`x.grad` ist der Gradient von y = Σ xᵢ² nach x, also 2x.

Jede Aufgabe danach stellt eine Frage, und im Editor steht schon Code dazu. Wo noch `...` steht, fehlt etwas:
Ergänzen Sie es und führen Sie den Code aus. Die Eingabedaten sind meist schon als Variablen definiert. Nach dem
Bestehen erscheint unter der Aufgabe die Auflösung, mit einem Verweis ins Skript.

Verlangt eine Aufgabe eine einzelne Zahl, dann darf das eine Python-Zahl sein oder ein Tensor ohne Achse, wie `.sum()`,
`.mean()` oder `torch.dot` ihn liefern – nicht aber ein Tensor mit dem Shape (1,). Bei `True` oder `False` gilt dasselbe.
Verglichen wird der Wert, mit einer kleinen Toleranz, und bei Tensoren zusätzlich der Shape.
"""
