# Lizenztexte von Hand

`scripts/erzeuge_lizenzen.py` holt die Lizenztexte der ausgelieferten Software aus dem Baum selbst:
für die Python-Pakete im `python_core.tar` aus deren `dist-info`-Verzeichnissen in
`.venv/lib/python3.12/site-packages/`, für die Räder und Archive unter `dist/course/pyodide/` aus
den Archiven selbst. Für die meisten Bestandteile genügt das.

Dieses Verzeichnis ist für die Fälle, in denen es nicht genügt — wenn ein Paket seinen Lizenztext
gar nicht mitbringt. Dann muss der Text von Hand aus dem Projektarchiv kommen, und er wird hier
eingecheckt. `scripts/pruefe_lizenzen.py` bricht den Build ab, wenn ein ausgelieferter Bestandteil
ohne zuständigen Text bleibt.

## Zwei Orte

| Ort | Für |
|---|---|
| `<verteilung>.txt` | ein Paket aus dem `python_core.tar`. `<verteilung>` ist der Name in Kleinbuchstaben vor dem Bindestrich im `dist-info`-Verzeichnis (`bettererrormessages-0.4.dist-info` → `bettererrormessages`), **nicht** der Importname (`didyoumean`). |
| `pyodide/<name>.txt` | eine oder mehrere Dateien unter `dist/course/pyodide/`. Welche, sagt die `# deckt:`-Zeile. |
| `<verteilung>.ohne-volltext.md` | die **begründete Ausnahme**, wenn es keinen Volltext gibt: was das Projekt zur Lizenz sagt, wo der Text liegt, warum er hier fehlt. Nur für Pakete aus dem Tar. |

## Kopfzeilen

Eine `.txt` hier beginnt mit Kopfzeilen, die mit `#` anfangen; ab der ersten Zeile ohne `#` ist
alles Lizenztext und wird wörtlich ausgeliefert. Fortsetzungszeilen werden eingerückt.

```
# deckt: pyodide.asm.* package.json pyodide-lock.json
# quelle: https://raw.githubusercontent.com/pyodide/pyodide/0.26.4/LICENSE
# geholt: 2026-11-16
# hinweis: Pyodide steht unter MPL 2.0; deren Paragraph 3.2 verlangt bei der Weitergabe eine
#   Kopie der Lizenz, und das npm-Paket bringt keine mit.
Mozilla Public License Version 2.0
==================================
...
```

| Schlüssel | Bedeutung |
|---|---|
| `deckt` | Dateinamen oder Muster (`fnmatch`) unter `dist/course/pyodide/`. Nur dort nötig; für ein Paket aus dem Tar sagt der Dateiname schon, wofür der Text gilt. |
| `quelle` | die Adresse, von der der Text geholt wurde — möglichst an der **ausgelieferten Fassung** festgemacht (`.../pyodide/0.26.4/LICENSE`, nicht `.../main/LICENSE`). |
| `geholt` | wann. Ohne Datum ist in einem halben Jahr nicht zu sagen, auf welchen Stand sich der Text bezieht. |
| `hinweis` | Prosa, die in `dist/LIZENZEN.txt` über dem Text steht. |

`quelle` und `geholt` sind nicht Zierrat: ein Lizenztext ohne Herkunft ist eine Behauptung. Beides
wird mit ausgeliefert, damit auch ein Leser der Seite nachsehen kann.

## Was der Build damit prüft

* **Jede** Datei unter `dist/course/pyodide/` muss entweder ihren Lizenztext selbst tragen (die
  Archive werden dafür aufgemacht, nicht vermutet) oder von einer `# deckt:`-Zeile genannt sein.
  Eine neu ausgelieferte Datei ohne Zuständigen bricht ab.
* Eine `# deckt:`-Zeile, die **keine** ausgelieferte Datei mehr trifft, bricht ebenso ab — dann hat
  sich der Baum geändert und die Angabe nicht.
* Der Text muss zeichengenau in `dist/LIZENZEN.txt` stehen und ein Erkennungsmerkmal einer Lizenz
  tragen (`Permission is hereby granted`, `Mozilla Public License`,
  `PYTHON SOFTWARE FOUNDATION LICENSE`, …), damit hier keine Notiz als Lizenztext durchgeht.
  Kommt eine Lizenzart neu dazu, gehört ihr Merkmal in `MERKMALE` in
  `scripts/pruefe_lizenzen.py` — die Liste fällt zur richtigen Seite: ein unbekannter Text wird
  abgelehnt, nicht stillschweigend angenommen.

Der Inhalt aller Dateien hier wird in `dist/LIZENZEN.txt` ausgeliefert. Eine Entscheidung, die nur
im Repo steht, erreicht niemanden — das Repo ist privat.
