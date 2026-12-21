#!/usr/bin/env python3
"""Prueft den Ersatz fuer Sentry: die Namen vorher, das Bundle hinterher.

Hintergrund (Abhängigkeitsabbau, Stufe C, 16.11.2026): ohne REACT_APP_SENTRY_DSN tut Sentry
nichts -- `Sentry.init` steht in `store.js` unter `if (sentryDsn)`, und `FeedbackMenuButton` gibt
ohne DSN `null` zurueck. Im Bundle lag es trotzdem: 57 Module, 308 kB Quelltext. `vite.config.js`
leitet darum `@sentry/react` auf `frontend/src/sentry_aus.jsx` um, solange kein DSN gesetzt ist.

Das verschiebt ein Risiko: fehlt in dem Ersatzmodul ein Name, den der Quelltext benutzt, bricht die
Seite erst zur Laufzeit ab -- und zwar in der Fehlerbehandlung, also genau dann, wenn schon etwas
schiefgegangen ist. Niemand faellt darueber beim Bauen. Deshalb:

  * vor dem Build: jedes `Sentry.<name>` im Quelltext muss in sentry_aus.jsx exportiert sein, und
    die Umleitung muss in vite.config.js stehen;
  * nach dem Build (mit Pfad auf den Ausgabebaum): im Bundle darf kein Modul aus @sentry/ und kein
    `sentry.io` mehr stehen.

Der zweite Teil ist die eigentliche Zusage, der erste faellt frueher und mit klarerer Begruendung.
Dass zur Laufzeit niemand zu Sentry telefoniert, misst `eidl/e2e/kein_firebase.js` im Browser (es
prueft auf *jeden* fremden Host); dass die ErrorBoundary noch faengt, misst
`eidl/e2e/ui_befunde.js`.

    python3 scripts/pruefe_sentry.py                    # nur die Namen und die Umleitung
    python3 scripts/pruefe_sentry.py frontend/eidl    # zusaetzlich das gebaute Bundle

Seit dem 17.11.2026 (§O) ist `@sentry/react` ausserdem aus `frontend/package.json` -- dieselbe
Operation wie bei `firebase` am selben Tag, mit derselben Folge: ein Build *mit*
`REACT_APP_SENTRY_DSN` loest den Namen nicht mehr auf, statt von dieser Pruefung erlaubt zu werden.
Ersatzmodul und Umleitung bleiben, und diese Pruefung bleibt auch -- sie prueft die Namen und nicht
die Abhaengigkeiten.

Rueckgabe 0 wenn alles stimmt, 1 mit Begruendung wenn nicht.
"""
from __future__ import annotations

import json
import re
import sys
import tarfile
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
QUELLE = HIER / "frontend" / "src"
ERSATZ = QUELLE / "sentry_aus.jsx"
BAUPLAN = HIER / "frontend" / "vite.config.js"   # bis zum 17.11.2026: craco.config.js
FEEDBACK = QUELLE / "Feedback.js"
CORE_IMPORTS = HIER / "core" / "core_imports.txt"

BENUTZT = re.compile(r"\bSentry\.([A-Za-z_$][\w$]*)")
EXPORTIERT = re.compile(r"^export\s+(?:async\s+)?(?:function|class|const|let|var)\s+([A-Za-z_$][\w$]*)",
                        re.MULTILINE)
# Der Alias muss als Alias dastehen: `"@sentry/react": <etwas mit sentry_aus>`. Ein blosses
# Vorkommen des Namens genuegt nicht -- diese Pruefung hat ihre eigene Gegenprobe zweimal nicht
# bestanden (16.11.2026): erst stand der Name auch im Kommentar, dann im Text des console.log
# daneben, und beides hielt die Zusage aufrecht, nachdem die Umleitung geloescht war.
# Vite schreibt die Umleitung als `{find: /^@sentry\\/react$/, replacement: ... sentry_aus.jsx}`,
# eine Zeile je Eintrag (18.11.2026, Stufe B; vorher `"@sentry/react": ...` in craco).
UMLEITUNG = re.compile(r"""\s*(aliasse\.push\()?\{\s*find:\s*/\^@sentry\\/react\$/.*sentry_aus""")
BEDINGUNG = re.compile(r"\s*if\s*\(\s*!\s*umgebung\.REACT_APP_SENTRY_DSN\s*\)\s*\{")


def namen_im_quelltext() -> dict[str, set[str]]:
    """Welche Sentry-Namen benutzt welche Datei? Das Ersatzmodul selbst zaehlt nicht mit."""
    treffer: dict[str, set[str]] = {}
    for datei in sorted(QUELLE.rglob("*.js")) + sorted(QUELLE.rglob("*.jsx")):
        if datei == ERSATZ:
            continue
        text = datei.read_text(encoding="utf-8")
        if "@sentry/react" not in text:
            continue
        namen = set(BENUTZT.findall(text))
        if namen:
            treffer[str(datei.relative_to(HIER))] = namen
    return treffer


def befunde_python(ausgabebaum: Path | None) -> list[str]:
    """Die Python-Seite: `sentry_sdk` ist seit dem 21.12.2026 keine Abhaengigkeit mehr.

    Vorher lag es nur mit DSN im Tar. Eine Zusammenfuehrung mit dem Upstream braechte es von selbst
    zurueck, darum bleibt die Zusage: nicht in der Paketliste und nicht im ausgelieferten Tar.
    """
    schlimm: list[str] = []
    if "sentry_sdk" in CORE_IMPORTS.read_text(encoding="utf-8").split():
        schlimm.append("core/core_imports.txt nennt `sentry_sdk`; das Paket laeuft dann im Browser "
                       "der Studierenden.")
    if ausgabebaum is not None:
        tars = sorted((ausgabebaum / "static" / "media").glob("python_core.tar*"))
        if not tars:
            schlimm.append(f"kein python_core.tar in {ausgabebaum}/static/media -- nichts zu "
                           f"pruefen.")
        for tar in tars:
            if tar.suffix in (".gz", ".zst"):
                continue
            with tarfile.open(tar) as t:
                namen = [n for n in t.getnames() if n.split("/")[0] == "sentry_sdk"]
            if namen:
                schlimm.append(f"{tar.name} enthaelt {len(namen)} Dateien aus `sentry_sdk`.")
    return schlimm


def befunde(ausgabebaum: Path | None) -> list[str]:
    schlimm: list[str] = []

    if not ERSATZ.is_file():
        return [f"{ERSATZ.relative_to(HIER)} fehlt, aber vite.config.js leitet darauf um."]

    # Nur Code zaehlt, nicht der Kommentar darueber (und nicht der Text eines console.log).
    code = [z for z in BAUPLAN.read_text(encoding="utf-8").splitlines()
            if not z.lstrip().startswith("//")]
    if not any(UMLEITUNG.match(z) for z in code):
        schlimm.append("vite.config.js enthaelt keinen Alias-Eintrag, der @sentry/react auf "
                       "sentry_aus.jsx umleitet; dann liegt das echte SDK wieder im Bundle.")
    # An das `if` gebunden, nicht an irgendein Vorkommen des Namens, und an die Reihenfolge: die
    # Bedingung muss vor der Alias-Zeile stehen. Diese Pruefung hat ihre Gegenprobe in dieser Form
    # bestanden, die gleichlautende in pruefe_firebase.py aber nicht -- dort stand der Name daneben
    # im Text eines console.log und hielt die Zusage aufrecht (16.11.2026). Hier war es Glueck,
    # nicht Sorgfalt; also steht es jetzt in beiden Skripten gleich.
    bedingung = [i for i, z in enumerate(code) if BEDINGUNG.match(z)]
    aliaszeile = next((i for i, z in enumerate(code) if UMLEITUNG.match(z)), None)
    if not bedingung or (aliaszeile is not None and min(bedingung) > aliaszeile):
        schlimm.append("vite.config.js bindet die Umleitung nicht mehr an eine Zeile der Form "
                       "`if (!umgebung.REACT_APP_SENTRY_DSN) {` davor; dann gilt sie auch fuer "
                       "einen Build *mit* DSN, und Sentry waere kaputt statt aus. Ein Vorkommen "
                       "des Namens irgendwo in der Datei genuegt nicht.")

    vorhanden = set(EXPORTIERT.findall(ERSATZ.read_text(encoding="utf-8")))
    benutzt = namen_im_quelltext()
    if not benutzt:
        schlimm.append("kein einziges `Sentry.<name>` im Quelltext gefunden -- diese Pruefung "
                       "prueft dann nichts mehr, der Ausdruck dafuer ist kaputt.")
    for datei, namen in sorted(benutzt.items()):
        for name in sorted(namen - vorhanden):
            schlimm.append(f"{datei} benutzt `Sentry.{name}`, aber "
                           f"{ERSATZ.relative_to(HIER)} exportiert das nicht -- ohne DSN waere das "
                           f"zur Laufzeit ein TypeError.")

    if ausgabebaum is not None:
        js = sorted((ausgabebaum / "static" / "js").glob("main.*.js"))
        if not js:
            schlimm.append(f"kein main.*.js in {ausgabebaum}/static/js -- nichts zu pruefen.")
        for datei in js:
            text = datei.read_text(encoding="utf-8", errors="replace")
            # `sentry.io` steht noch genau einmal im Bundle, und zwar nicht aus dem SDK: der
            # Upstream schickt die Rueckmeldung aus dem Formular per axios an
            # sentry.io/api/0/projects/futurecoder/frontend/user-feedback/ (Feedback.js). Dieser
            # Weg ist ohne DSN unerreichbar -- `FeedbackMenuButton` gibt dann `null` zurueck, der
            # Knopf existiert also nicht. Eine Zeichenkette ist kein Code; was zaehlt, ist, dass
            # der Riegel steht. Jedes *andere* Vorkommen faellt durch (gemessen am 16.11.2026:
            # vorher war diese Zusage „kein sentry.io", und sie ist genau daran durchgefallen).
            erlaubt = "sentry.io/api/0/projects/futurecoder/frontend/user-feedback/"
            anzahl = text.count("sentry.io")
            if anzahl > text.count(erlaubt) or anzahl > 1:
                schlimm.append(f"{datei.name} enthaelt `sentry.io` an einer anderen Stelle als der "
                               f"einen unerreichbaren Rueckmelde-Adresse ({anzahl} Vorkommen).")
            if anzahl and "if (!SENTRY_DSN) {" not in FEEDBACK.read_text(encoding="utf-8"):
                schlimm.append("frontend/src/Feedback.js hat den Riegel `if (!SENTRY_DSN)` nicht "
                               "mehr, mit dem `FeedbackMenuButton` ohne DSN `null` zurueckgibt -- "
                               "dann ist die Rueckmelde-Adresse im Bundle erreichbar.")
            karte = datei.with_suffix(".js.map")
            if not karte.is_file():
                schlimm.append(f"{karte.name} fehlt -- ohne Source Map ist nicht nachzusehen, "
                               f"welche Module im Bundle liegen.")
                continue
            # Spuren im Code, nicht nur im Pfad. Der Pfad allein genuegt nicht: von den 73 Modulen,
            # die Sentry am 16.11.2026 im Bundle hatte, trugen 16 nur `../node_modules/src/...` --
            # die Herkunft stand nicht drin, ein Ausdruck auf `@sentry` haette sie durchgelassen.
            # Die Zeichenketten unten stehen alle im Bundle *mit* SDK und in keinem ohne (gemessen
            # am selben Tag an beiden Bundles).
            for spur in ("sentry.javascript", "sentry_key", "x-sentry", "@sentry/", "getCurrentHub"):
                if spur in text:
                    schlimm.append(f"{datei.name} enthaelt `{spur}` -- das steht im SDK, nicht in "
                                   f"unserem Ersatz. Liegt @sentry/react wieder im Bundle?")
            quellen = json.loads(karte.read_text(encoding="utf-8")).get("sources", [])
            if not any("sentry_aus" in q for q in quellen):
                schlimm.append(f"{datei.name} enthaelt das Ersatzmodul sentry_aus.jsx nicht -- "
                               f"dann hat die Umleitung nicht gegriffen (oder niemand importiert "
                               f"mehr @sentry/react, dann gehoert diese Pruefung ueberarbeitet).")
            aus_sentry = [q for q in quellen if "node_modules/@sentry" in q]
            if aus_sentry:
                schlimm.append(f"{datei.name} enthaelt {len(aus_sentry)} Module aus @sentry/ "
                               f"(z.B. {aus_sentry[0]}).")
    return schlimm


def main(argv: list[str]) -> int:
    leise = "--leise" in argv
    pfade = [a for a in argv if not a.startswith("-")]
    ausgabebaum = (HIER / pfade[0]).resolve() if pfade else None

    schlimm = befunde(ausgabebaum) + befunde_python(ausgabebaum)
    if schlimm:
        print("pruefe_sentry: der Build wird abgebrochen.", file=sys.stderr)
        for satz in schlimm:
            print(f"  * {satz}", file=sys.stderr)
        return 1
    if not leise:
        benutzt = namen_im_quelltext()
        anzahl = len({n for namen in benutzt.values() for n in namen})
        wo = "" if ausgabebaum is None else (
            ", im Bundle kein Modul aus @sentry/ und von sentry.io nur die eine "
            "Rueckmelde-Adresse, die ohne DSN unerreichbar ist")
        print(f"pruefe_sentry: {anzahl} benutzte Sentry-Namen in {len(benutzt)} Dateien, alle von "
              f"sentry_aus.jsx exportiert{wo}; kein sentry_sdk im Python-Teil.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
