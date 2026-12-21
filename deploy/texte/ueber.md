# Über EiDL interaktiv

Hier üben Sie die Programmieraufgaben zur Vorlesung *Einführung in Deep Learning*. Alles läuft im Browser: kein Konto, keine Installation, kein Server, der Ihren Code sieht.

## Woher die Aufgaben kommen

Die Aufgaben sind aus dem Vorlesungsskript und den Übungsblättern zu „Einführung in Deep Learning“ abgeleitet. Aufgabentexte, Musterlösungen und Prüfungen hat ein Sprachmodell (Claude von Anthropic) erstellt.

Jede Musterlösung ist zweifach geprüft: gegen eine von Hand geschriebene Referenzrechnung und gegen echtes PyTorch. Das geschieht bei jedem Bauen der Seite zweimal, einmal mit PyTorch 2.15 auf einem normalen Rechner und einmal im Browser mit genau dem PyTorch 2.13, das hier rechnet. Erst was überall dasselbe Ergebnis liefert, steht hier. Fehler sind trotzdem möglich – bitte melden Sie sie per E-Mail an die [im Impressum](../impressum/) genannte Adresse, mit dem Namen der Aufgabe.

## Was im Browser wirklich rechnet

Dies ist der ungewöhnliche Teil, und er erklärt, warum die Seite beim ersten Besuch einen Moment braucht.

**Python läuft in Ihrem Browser.** [Pyodide](https://pyodide.org/) ist CPython 3.14, nach WebAssembly übersetzt. Es führt Ihren Code lokal aus, ohne Server.

**Und PyTorch auch.** Es rechnet das echte PyTorch 2.13, für Pyodide gebaut vom Projekt [pyodide-pytorch](https://github.com/mmtftr/pyodide-pytorch); PyTorch selbst veröffentlicht keine Browser-Fassung. Mit demselben `torch.manual_seed` gibt Ihr Code hier und auf dem eigenen Rechner dieselben Zufallszahlen. Es fehlt, was eine Grafikkarte oder einen Compiler braucht (`torch.cuda`, `torch.compile`), und torchvision; gerechnet wird auf einem Prozessorkern, um ein Vielfaches langsamer als zu Hause, für die kleinen Netze der Aufgaben aber in Sekunden. Dafür lädt die Seite einmal rund 40 MB, sobald Sie zum ersten Mal in den Editor klicken; danach kommt es aus dem Zwischenspeicher des Browsers.

**Ihr Code läuft in einem eigenen Thread**, damit die Seite bedienbar bleibt und sich eine Endlosschleife abbrechen lässt. Dafür braucht der Browser `SharedArrayBuffer`, und dafür wiederum schickt der Server zwei Kopfzeilen (`Cross-Origin-Opener-Policy` und `Cross-Origin-Embedder-Policy`). Das ist auch der Grund, warum diese Seite nichts von fremden Servern nachlädt – sie dürfte es gar nicht.

**Ihr Fortschritt bleibt bei Ihnen.** Code und Stand liegen im Speicher Ihres Browsers, nicht auf einem Server. Ein anderes Gerät kennt sie nicht, und ein geleerter Browserspeicher setzt sie zurück. Was dabei genau gespeichert wird, steht im [Datenschutz](../datenschutz/).

## Für Lehrende

Die Aufgaben stehen wie das Skript unter [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.de). Lehrende dürfen sie in der eigenen Lehre verwenden, verändern und weitergeben, wenn sie die Quelle nennen und ihre Fassung unter dieselbe Lizenz stellen. Eine Quellenangabe kann so lauten:

> Aufgaben aus „EiDL interaktiv“ (__ORIGIN__/eidl/), nach dem Skript „Einführung in Deep Learning“ von Konrad Völkel, CC BY-SA 4.0.

**Verlinken.** Jedes Kapitel hat eine eigene, feste Adresse, die sich im eigenen Kursmaterial direkt verlinken lässt; die Liste aller Kapitel steht auf der [Startseite](/). Wer den Link zum ersten Mal öffnet, beginnt bei der ersten Aufgabe des Kapitels; die weiteren werden nacheinander freigegeben.

**Was Lehrende nicht sehen.** Es gibt keine Konten und keinen Server, der Lösungen einsammelt. Der Fortschritt der Studierenden bleibt in deren Browser; eine Auswertung für Lehrende gibt es nicht.

**Wie die Aufgaben geprüft sind**, steht oben unter „Woher die Aufgaben kommen“. Wer die Aufgaben in einem eigenen Kurs einsetzen oder weiterentwickeln möchte oder einen Fehler findet, schreibt an die [im Impressum](../impressum/) genannte Adresse.

## Lizenzen

Das Skript „Einführung in Deep Learning“ von <span id="autor">Konrad Völkel</span> steht unter der Lizenz [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.de); die daraus abgeleiteten Aufgaben ebenso.

Diese Website nutzt freie Software: [futurecoder](https://github.com/alexmojaki/futurecoder) (MIT) als Lernumgebung, [Pyodide](https://pyodide.org/) (MPL 2.0) und [NumPy](https://numpy.org/) (BSD) für Python im Browser, [PyTorch](https://pytorch.org/) (BSD) für Tensoren und Gradienten, in der Browser-Fassung von [pyodide-pytorch](https://github.com/mmtftr/pyodide-pytorch), dazu [SymPy](https://www.sympy.org/) und mpmath (BSD), die PyTorch beim Training lädt. Der Iris-Datensatz stammt aus dem UCI Machine Learning Repository (CC BY 4.0).

Die vollständigen Lizenztexte aller mitgelieferten Software – der Python-Pakete, die Ihr Browser ausführt, und des JavaScript-Bündels – stehen in [LIZENZEN.txt](/LIZENZEN.txt). Sie sind nicht abgeschrieben, sondern beim Bauen aus dem ausgelieferten Paket selbst erzeugt.
