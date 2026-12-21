"""Die Titel der Aufgaben einer Buchseite, aus dem Korpus gelesen.

Gelesen wird die Form, die `core/text.py` erzeugt: jeder Aufgabentext beginnt mit
`<h2 class="aufgabe-titel">Titel</h2>` (bis zum 23.11.2026 `<p><strong>Titel</strong><br/>`). Faellt sie weg, kommt eine leere Liste zurueck -- und beide
Aufrufer sagen das laut, statt still weniger zu schreiben.

WARUM DAS EIN EIGENES MODUL IST (SEO-Durchgang 19.11.2026, Befund 4). Es hat zwei Leser, und sie
laufen in verschiedenen Schritten des Builds:

  * `scripts/generate_static_files.py` baut daraus die Beschreibung je Kapitel fuer den Buchindex
    (`kapitelbeschreibung`), und zwar vor dem Bauen des Buendels,
  * `deploy/site_texte.py` baut daraus die Aufgabenliste in `dist/llms.txt`, und zwar danach.

Die 124 Titel stehen ABSICHTLICH nicht im Buchindex, obwohl sie dort bequemer zu holen waeren:
der Index kommt mit jeder ersten Ladung mit (5 826 Byte, Budget 6 500 in `pruefe_budget.py`), und
vier Kilobyte Titel, die nur eine statische Textdatei braucht, haben im Browser nichts zu suchen.
Darum wird der Korpus zweimal gelesen und die Regel steht einmal da.
"""
import re


def aufgabentitel(seite):
    """Die Titel der `aufgabe*`-Schritte einer Seite, in ihrer Reihenfolge.

    `final_text` und andere Schritte ohne `aufgabe`-Namen fallen weg: sie sind Abschluss und
    Begruessung, keine Aufgaben. Eine Seite ohne Aufgaben (`Willkommen`) gibt `[]`.
    """
    namen = []
    for schritt in seite["steps"]:
        if not schritt["name"].startswith("aufgabe"):
            continue
        # `<h2 class="aufgabe-titel">` seit dem 23.11.2026 (core/eidl_steps.py, erstes SEO-Audit);
        # vorher das erste `<strong>` -- das ist jetzt „Lernziel:".
        treffer = re.search(r'<h2 class="aufgabe-titel"[^>]*>(.*?)</h2>', schritt["text"], re.S)
        if treffer:
            # Ohne die Nummer davor (`<span class="aufgabe-nr">`, seit dem 27.11.2026).
            titel = re.sub(r'<span class="aufgabe-nr">.*?</span>', "", treffer.group(1), flags=re.S)
            namen.append(" ".join(re.sub(r"<[^>]+>", "", titel).split()))
    return namen
