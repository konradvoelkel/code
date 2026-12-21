# Grader-Proben

Die Messungen hinter dem Grader-Durchgang 001, der Sicherheitsprüfung und der Moderationsansicht
(`?mod=1`). Die Berichte dazu sind Arbeitsnotizen und liegen nicht im Repository.
Keines der Skripte ändert den Korpus im Arbeitsbaum; `texte_moderation.py` patcht eine Kopie in einem
Temporärverzeichnis und setzt `EIDL_TEXTE=`, damit eine liegengebliebene `texte.json` nicht mitmisst.
Aufruf aus dem Repo-Wurzelverzeichnis, mit dem Build-venv:

```bash
PYTHONPATH=.:eidl .venv/bin/python eidl/grader_proben/konstruktion.py
```

| Datei | Was es misst | Stand 15.11.2026 |
|---|---|---|
| `abkuerzung_alle.py` | Wie viele `ref`-Aufgaben eine reine Konstantenlösung durchlässt. | 90 von 90 (am Morgen 98 von 98; acht sind seither `check`-Aufgaben). |
| `abkuerzung_check.py` | Dasselbe für die 16 handgeschriebenen `check`-Fälle des Berichts. | 12 fallen durch, 4 bestehen – und bei allen vieren *ist* die Abkürzung die Lösung (0.4, 0.9, 8.2, 6.10). |
| `kennzahlen.py` | Entscheidung 2: elf Prüfungen, die eine gemeldete Zahl nachrechnen, je gegen die alte und die nächste Abkürzung. | 20 Abkürzungen, alle abgelehnt; die bekannte 5.6-Lücke meldet sich als „fällt inzwischen durch“. |
| `konstruktion.py` | Entscheidung 3: neun Aufgaben, bei denen der Grader die Funktion selbst aufruft. | 21 Abkürzungen, alle abgelehnt, neun Musterlösungen bestehen. |
| `muster_7_7.py` | Der Schlüsselkonflikt in 7.7s `torch`-Musterlösung, alte und reparierte Fassung nebeneinander. | Entscheidung 1, umgesetzt. |
| `muster_10_6.py` | Der Prototyp, aus dem 10.6 geworden ist. | Entscheidung 3, umgesetzt; der Prototyp bleibt als Beleg stehen. |
| `rueckmeldung_html.py` | Befund 2 des Audits: HTML aus Studierendencode auf dem echten Weg bis `highlighted_markdown`. | 8 Punkte, mit Gegenprobe ohne `fehlertext()`. |
| `texte_moderation.py` | Die Überlagerung aus `texte.json` und `patch_korpus.py` auf einer Kopie des Korpus. | 21 Punkte, zwei davon Gegenproben (14.11.2026). |
| `firebase_aus.py` | Die Sicherung, die den Build abbricht, wenn Firebase nicht abgeschaltet ist (Audit-Befund „Firebase-Rückfall"). | 18 Punkte, acht davon Gegenproben; braucht kein venv (14.11.2026, Punkt 13/14 zu den Workflows am 15.11.2026). |
| `lieferkette.py` | Die Hashes der Abhängigkeiten: `uv.lock`, der Aufruf im Build, echte `uv`-Läufe mit verfälschter Summe (Audit-Befund „Lieferkette“). | 13 Punkte, fünf davon Gegenproben; braucht `uv` und Netz (21.12.2026). |
| `grader_probe.js` | Liest im echten Browser, ob der Korpus aus dem Editor der Studierenden erreichbar ist. | Braucht Playwright über `NODE_PATH`, siehe `../e2e/e2e_browser.js`. |

**Wo der Korpus heute steht.** 113 sichtbare Aufgaben: 89 mit `ref`-Orakel, 24 mit eigener Prüfung.
Die 89 bestehen weiterhin, wenn man die erwarteten Werte hinschreibt – das ist Befund 1 des Berichts
und clientseitig nicht zu beheben, nur durch das 0.3-Muster zu verschieben. Von den 24 lehnen 20 jede
gemessene Abkürzung ab; bei den übrigen vier ist die Abkürzung die Lösung.
