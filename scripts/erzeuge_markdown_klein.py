#!/usr/bin/env python3
"""Erzeugt `frontend/src/css/markdown_klein.css` aus dem mitgelieferten github-markdown-css.

    python3 scripts/erzeuge_markdown_klein.py            # schreibt die Datei
    python3 scripts/erzeuge_markdown_klein.py --pruefen  # bricht ab, wenn sie nicht mehr passt

WARUM ES DAS GIBT (18.11.2026, Verschlankung Stufe 2). `frontend/vendor/github-markdown.css`
ist **github-markdown-css 3.0.1** -- nachgemessen, nicht geraten: von den 140 Selektoren
unserer Fassung stehen 139 wortgleich in 3.0.1, die 51 fehlenden sind die 50 `.pl-*`-Regeln der
GitHub-Syntaxpalette und `.commit-tease-sha` (am 18.11.2026 geloescht, siehe den Kopf der
Quelldatei), und der eine Selektor, den nur wir haben, ist `.markdown-body h1 code` aus dem
zwanzigsten Deploy. Es stylt, was **GitHub** in gerendertem Markdown anzeigt -- Dateilisten,
Zeilennummern, Aufgabenlisten mit Kaestchen, Tastenkappen, Anker an Ueberschriften. Diese Seite
zeigt davon nichts.

Gemessen an dem, was wirklich in `.markdown-body` landen kann:

  * In den Aufgabentexten, Hinweisen, Loesungen und Oberflaechentexten kommen genau diese
    Elemente vor: `a br code em li p pre span strong ul`. **Keine** Tabelle, **kein** `kbd`,
    **kein** `img`, **keine** Ueberschrift ausser der, die React selbst setzt.
  * Dazu, was die vier Komponenten in der Textspalte selbst malen (siehe `ORTE`).
  * Die Datei traegt ein **vollstaendiges WOFF als data:-Adresse** (`octicons-link`,
    2 292 Byte base64) fuer das Ankersymbol an Ueberschriften -- ein Symbol, das diese Seite
    nicht hat. `aus_einem_guss.js` Punkt 8 zaehlt Schriftadressen und hat es nie gesehen:
    eine Schrift, die als data:-Adresse mitreist, steht in keiner Netzanfrage.

DIE REGEL ist dieselbe wie bei Bootstrap (`scripts/erzeuge_bootstrap_klein.py`), nur um die
Elementnamen erweitert: **ein Selektor bleibt, wenn jeder Klassenname UND jeder Elementname
darin erreichbar ist.** Ein Selektor ohne Namen (`.markdown-body`, `.markdown-body *`,
`.markdown-body:before`) bleibt immer. Die Klassennamen kommen aus derselben Wortsuche ueber die
Auslieferung wie dort; die Elementnamen koennen so nicht gesucht werden (`table`, `p`, `code`
sind in jedem Buendel gewoehnliche Woerter), also werden sie an den Stellen gemessen, die
tatsaechlich in `.markdown-body` hineinschreiben.

WAS DIESE REGEL NICHT SIEHT, und darum steht `pruefe_korpus()` darunter: der Markdown-Renderer
laeuft mit `markdown.extensions.tables` (`core/utils.py`), eine Aufgabe oder eine Meldung des
Graders koennte also eine Tabelle erzeugen, ohne dass irgendwo `<table` im Text steht. Gemessen
am 18.11.2026: in `pages.json`, `terms.json`, `translations/ui_de.json` und in allen Dateien
unter `core/` kommt **keine** Trennzeile einer Markdown-Tabelle vor. `pruefe_korpus()` sucht
danach und bricht ab, wenn sich das aendert.

Die Abnahme bleibt wie in Stufe 1: `eidl/e2e/bilder.js` nimmt alle sechs Seiten in beiden
Schemata auf, `eidl/e2e/vergleiche_bilder.py` zaehlt die Pixel. Ohne diesen Vergleich ist
"dieselbe Optik" eine Behauptung.

LIZENZ, und das ist der zweite Befund dieses Durchgangs: github-markdown-css steht unter MIT,
und sein Hinweis stand **nirgends** -- nicht in der Datei (sie traegt keine Copyright-Zeile),
nicht in `dist/LIZENZEN.txt`. Bootstrap hatte seinen wenigstens in der eigenen Datei. Hier
reiste ein fremdes Blatt seit dem ersten Deploy ohne jeden Hinweis mit. Der vollstaendige
MIT-Text steht jetzt als `/*! */`-Block oben in der erzeugten Datei, reist also im Blatt mit,
und `scripts/erzeuge_lizenzen.py` sammelt ihn von dort in `LIZENZEN.txt` ein.
"""
import json
import re
import sys
from pathlib import Path

# Der CSS-Zerleger steht in `erzeuge_bootstrap_klein.py` und wird hier benutzt statt kopiert:
# zwei Zerleger waeren zwei Orte, an denen derselbe Fehler wohnen kann.
from erzeuge_bootstrap_klein import klassen_von, zerlege

HIER = Path(__file__).resolve().parent.parent
QUELLE = HIER / "frontend" / "vendor" / "github-markdown.css"
ZIEL = HIER / "frontend" / "src" / "css" / "markdown_klein.css"

# Der MIT-Hinweis, der der Quelldatei fehlt. Wortlaut aus dem Paket selbst
# (`npm pack github-markdown-css@3.0.1`, Datei `license`), nicht nachgedichtet.
BANNER = """/*!
 * github-markdown-css 3.0.1 -- hier gekuerzt mitgeliefert (siehe
 * scripts/erzeuge_markdown_klein.py). Diese Datei ist erzeugt; die Zutat liegt in
 * frontend/vendor/github-markdown.css.
 *
 * MIT License
 *
 * Copyright (c) Sindre Sorhus <sindresorhus@gmail.com> (https://sindresorhus.com)
 *
 * Permission is hereby granted, free of charge, to any person obtaining a copy of this software
 * and associated documentation files (the "Software"), to deal in the Software without
 * restriction, including without limitation the rights to use, copy, modify, merge, publish,
 * distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
 * Software is furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice shall be included in all copies or
 * substantial portions of the Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING
 * BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
 * NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
 * DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
 * OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
 */"""

# Wer malt in `.markdown-body` hinein? `Buch.js` legt die Klasse auf die ganze Textspalte
# (`<div className="book-text markdown-body">`), also gilt sie fuer alles darin -- den
# Aufgabentext, die drei Aufklappboxen des Assistenten, die Fusszeile.
#
# GELESEN WIRD DARUM **JEDE** QUELLDATEI, und ausgenommen werden nur die, die nachweislich
# ausserhalb der Spalte malen. Diese Richtung ist Absicht, und sie ist am 18.11.2026 teuer
# gelernt: hier stand erst eine Liste der vier Dateien, die hineinmalen -- und als das
# Code-Splitting das Buch von `App.js` nach `Buch.js` schob, verschwanden `h1` und `img`
# lautlos aus den erreichbaren Namen. Der Seitentitel haette seine Groesse verloren. Eine
# Ausnahmeliste irrt in die andere Richtung: eine neue oder verschobene Datei wird zu viel
# gelesen, nie zu wenig, und zu viel heisst hier nur „eine Regel bleibt stehen".
QUELLEN = ["frontend/src/**/*.js", "frontend/src/**/*.jsx"]
NICHT_IN_DER_SPALTE = [
    ("frontend/src/shell/TerminalMessage.jsx",
     "malt `table`, `tbody`, `tr`, `td` -- das Terminal liegt in `.ide`, nicht in der Spalte"),
    ("frontend/src/shell/Terminal.jsx", "malt `input` (die Eingabezeile), ebenfalls in `.ide`"),
    ("frontend/src/TableOfContents.js",
     "malt `ol`, `h2`, `main` -- eine eigene Seite, die `markdown-body` nicht benutzt"),
    ("frontend/src/toggle_aus.jsx", "malt `input` im Einstellungsfenster (ein Popup)"),
    ("frontend/src/Symbol.jsx", "malt `svg`, `path`, `style` -- dafuer gibt es keine Regel"),
]

# Der Inhalt, der als HTML in die Spalte geht. Hier wird nach `<tag` gesucht, denn diese Texte
# sind schon gerendert (pages.json) oder tragen HTML von Hand (die Oberflaechentexte).
KORPUS = [
    # Seit dem Schnitt an `pages.json` (Verschlankung Stufe 2) eine Datei je Buchseite. Das
    # Muster und nicht die zwoelf Namen: eine dreizehnte Seite soll hier von selbst mitgelesen
    # werden, sonst waere die Messung eines Tages still unvollstaendig.
    ("frontend/src/book/seiten/*.json.load_by_url", "Aufgabentexte, Hinweise, Loesungen"),
    ("frontend/src/terms.json", "die Oberflaechentexte der gebauten Sprache"),
    ("translations/ui_de.json", "dieselben Texte vor dem Bauen"),
]

# Wo nach benutzten KLASSEN gesucht wird -- dieselbe Obergrenze wie bei Bootstrap. Die erzeugten
# Blaetter stehen nicht dabei: ein Ergebnis darf seine eigene Voraussetzung nicht stuetzen.
SUCHORTE = [
    ("dist/eidl/static/js/*.js", "das Buendel"),
    ("dist/eidl/index.html", "die Seite"),
    # Seit dem Schnitt an `pages.json` (18.11.2026) ist das Buch ein Index plus eine Datei
    # je Seite. Das Muster nennt nur die JSON-Mitbringsel: `python_core.tar` liegt im
    # selben Verzeichnis und ist 4,7 MB Archiv, in dem keine Klassennamen stehen.
    ("dist/eidl/static/media/*.json.*.load_by_url", "die Aufgabentexte und der Buchindex"),
    ("frontend/src/**/*.js", "Quelltext"),
    ("frontend/src/**/*.jsx", "Quelltext"),
    ("frontend/src/**/*.scss", "Quelltext"),
    ("frontend/index.html", "Quelltext"),
    ("translations/ui_de.json", "Oberflaechentexte (sie tragen HTML mit Klassen)"),
]

# Elementnamen, die bleiben, obwohl sie an keiner der Stellen oben stehen. Leer zu sein ist hier
# ein gutes Zeichen.
IMMER_TAGS: list[tuple[str, str]] = []

# Eine Markdown-Tabelle entsteht aus einer Trennzeile (`|---|---|`) und nicht aus `<table`.
TRENNZEILE = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*\|", re.M)

# Elementnamen in einem Selektor. `.markdown-body table tr:nth-child(2n)` -> {table, tr}.
# Klassen, Pseudoklassen, Attribute und Kombinatoren werden vorher entfernt, damit aus
# `:nth-child` kein Element `nth` wird.
def tags_von(sel: str) -> set:
    rest = re.sub(r"\[[^\]]*\]", " ", sel)            # [type=checkbox], [align=right]
    rest = re.sub(r"::?[\w-]+(\([^)]*\))?", " ", rest)  # :hover, :nth-child(2n), ::before
    rest = re.sub(r"\.[\w-]+", " ", rest)              # Klassen
    rest = re.sub(r"#[\w-]+", " ", rest)               # Kennungen
    rest = re.sub(r"[>+~*,]", " ", rest)               # Kombinatoren und der Universalselektor
    return {w.lower() for w in re.findall(r"[A-Za-z][\w-]*", rest)}


def erreichbare_tags() -> tuple:
    tags = set()
    herkunft = []
    aussen = set()
    for pfad, _grund in NICHT_IN_DER_SPALTE:
        datei = HIER / pfad
        if not datei.is_file():
            raise SystemExit(f"erzeuge_markdown_klein: {pfad} steht auf der Ausnahmeliste, gibt"
                             f" es aber nicht. Entweder die Zeile streichen oder den Namen"
                             f" richtigstellen -- eine Ausnahme fuer eine Datei, die es nicht"
                             f" gibt, sieht aus wie eine Entscheidung und ist keine.")
        aussen.add(datei.resolve())
    for muster in QUELLEN:
        for datei in sorted(HIER.glob(muster)):
            if not datei.is_file() or datei.resolve() in aussen:
                continue
            text = datei.read_text(encoding="utf-8", errors="replace")
            # Nur klein geschriebene Namen: React-Komponenten fangen gross an.
            gefunden = {m.lower() for m in re.findall(r"<([a-z][a-z0-9]*)[\s/>]", text)}
            tags |= gefunden
            herkunft.append((datei.relative_to(HIER).as_posix(), "Quelltext", sorted(gefunden)))
    for muster, grund in KORPUS:
        dateien = sorted(HIER.glob(muster))
        if not dateien:
            raise SystemExit(f"erzeuge_markdown_klein: {muster} findet keine Datei. Erst"
                             f" `scripts/generate_static_files.py` laufen lassen.")
        for datei in dateien:
            text = datei.read_text(encoding="utf-8", errors="replace")
            gefunden = {m.lower() for m in re.findall(r"<\s*([a-zA-Z][a-zA-Z0-9]*)[\s/>\\]", text)}
            tags |= gefunden
            herkunft.append((datei.relative_to(HIER).as_posix(), grund, sorted(gefunden)))
    tags |= {t for t, _ in IMMER_TAGS}
    return tags, herkunft


def erreichbare_klassen(alle: set) -> set:
    woerter = set()
    for muster, _grund in SUCHORTE:
        for pfad in sorted(HIER.glob(muster)):
            if not pfad.is_file() or pfad == ZIEL:
                continue
            woerter |= set(re.findall(r"[A-Za-z][\w-]*",
                                      pfad.read_text(encoding="utf-8", errors="replace")))
    return alle & woerter


def selektor_bleibt(sel: str, klassen: set, tags: set) -> bool:
    if not all(name in klassen for name in klassen_von(sel)):
        return False
    if "[type=" in sel.replace(" ", "") and "input" not in tags:
        # `[type=checkbox]` nennt kein Element, kann aber nur an einem `input` greifen. Ohne
        # diese Zeile bliebe die Regel als "nennt keinen Namen" stehen.
        return False
    return all(name in tags for name in tags_von(sel))


def filtere(css: str, klassen: set, tags: set, zaehler: dict) -> str:
    aus = []
    for art, kopf, rumpf in zerlege(css):
        if art == "@ohne":
            aus.append(kopf + ";")
            continue
        if art == "@":
            name = kopf.split()[0].lower()
            if name == "@font-face":
                aus.append(f"{kopf}{{{rumpf}}}")      # spaeter aussortiert
                continue
            innen = filtere(rumpf, klassen, tags, zaehler)
            if innen.strip():
                aus.append(f"{kopf}{{{innen}}}")
            continue
        teile = [s.strip() for s in kopf.split(",") if s.strip()]
        behalten = [s for s in teile if selektor_bleibt(s, klassen, tags)]
        zaehler["selektoren"] += len(teile)
        zaehler["selektoren_weg"] += len(teile) - len(behalten)
        if behalten:
            aus.append(f"{','.join(behalten)}{{{rumpf}}}")
        else:
            zaehler["regeln_weg"] += 1
    return "".join(aus)


def ohne_unbenutzte_schriften(css: str, zaehler: dict) -> str:
    """Ein `@font-face`, dessen Familie niemand nennt, ist totes Gewicht -- und zwar schweres.

    `octicons-link` traegt ein vollstaendiges WOFF als data:-Adresse (2 292 Byte base64) und
    wurde nur von `.markdown-body h1 .octicon-link` und Geschwistern gebraucht. Die sind eben
    gefallen, also faellt die Schrift mit. Dass sie bis heute mitreiste, hat keine Probe
    gesehen: `aus_einem_guss.js` Punkt 8 zaehlt Schrift**adressen**, und eine data:-Adresse
    steht in keiner Netzanfrage.
    """
    aus = []
    for art, kopf, rumpf in zerlege(css):
        if art == "@" and kopf.split()[0].lower() == "@font-face":
            m = re.search(r"font-family\s*:\s*([^;}]+)", rumpf)
            familie = (m.group(1).strip().strip("\"'") if m else "")
            # Gesucht wird in dem, was uebrig bleibt: steht die Familie dort in einem
            # `font-family` oder `font`, bleibt die Deklaration.
            rest = "".join(f"{k}{{{r}}}" for a, k, r in zerlege(css)
                           if not (a == "@" and k.split()[0].lower() == "@font-face"))
            if familie and re.search(rf"font(?:-family)?\s*:[^;}}]*\b{re.escape(familie)}\b", rest):
                aus.append(f"{kopf}{{{rumpf}}}")
            else:
                zaehler["schriften_weg"] += 1
                zaehler["schrift_byte"] += len(rumpf)
            continue
        aus.append(f"{kopf};" if art == "@ohne" else f"{kopf}{{{rumpf}}}")
    return "".join(aus)


def pruefe_korpus() -> None:
    """Die eine Luecke der Regel: eine Markdown-Tabelle steht nicht als `<table` im Text.

    `core/utils.py` ruft markdown mit `markdown.extensions.tables` auf. Solange keine Aufgabe und
    keine Meldung eine Tabelle schreibt, sind die Tabellenregeln tot. Hier wird nachgesehen, und
    zwar an beiden Enden: im Inhalt (pages.json, Oberflaechentexte) und in den Meldungstexten
    unter `core/`, die erst zur Laufzeit gerendert werden.
    """
    orte = []
    for muster, _grund in KORPUS:
        orte += sorted(HIER.glob(muster))
    orte += sorted(HIER.glob("core/**/*.py"))
    treffer = []
    for datei in orte:
        text = datei.read_text(encoding="utf-8", errors="replace").replace("\\n", "\n")
        if TRENNZEILE.search(text):
            treffer.append(datei.relative_to(HIER).as_posix())
    if treffer:
        raise SystemExit(
            "erzeuge_markdown_klein: hier steht eine Markdown-Tabelle: "
            + ", ".join(treffer)
            + "\n  Das Blatt traegt seit dem 18.11.2026 keine Tabellenregeln mehr (sie waren tot)."
              "\n  Entweder die Tabelle anders schreiben, oder `.markdown-body table/td/th/tr`"
              "\n  wieder zulassen und die Bilder neu vergleichen."
        )


def in_rem(css: str, zaehler: dict) -> str:
    """Schriftgroessen in px werden rem (22.11.2026, Prüfung gegen Modern Web Guidance).

    github-markdown-css setzt `font-size: 16px` am Textkoerper und px an Ueberschriften und Code.
    Eine Groesse in px uebergeht die Grundgroesse, die jemand im Browser eingestellt hat
    (accessibility/respect-os-text-scale); in rem folgt sie ihr. Bei der Vorgabe 16 px aendert
    sich nichts: 16 px sind 1rem, 15 px 0.9375rem.
    """
    def ersetze(m):
        zaehler["rem"] = zaehler.get("rem", 0) + 1
        wert = float(m.group(1)) / 16
        return f"font-size: {wert:g}rem"
    return re.sub(r"font-size:\s*([0-9.]+)px", ersetze, css)


def erzeuge() -> tuple:
    roh = QUELLE.read_text(encoding="utf-8")
    pruefe_korpus()
    # Der Kopfkommentar der Quelldatei ist unsere eigene Chronik und gehoert nicht in die
    # Auslieferung; der Lizenzhinweis kommt stattdessen als `/*! */` dazu.
    ohne_kommentare = re.sub(r"/\*(?!\!).*?\*/", "", roh, flags=re.S)
    tags, herkunft = erreichbare_tags()
    alle_klassen = klassen_von(ohne_kommentare)
    alle_tags = set()
    for art, kopf, _rumpf in zerlege(ohne_kommentare):
        if art == "regel":
            for teil in kopf.split(","):
                alle_tags |= tags_von(teil)
    klassen = erreichbare_klassen(alle_klassen)
    zaehler = dict(selektoren=0, selektoren_weg=0, regeln_weg=0,
                   schriften_weg=0, schrift_byte=0)
    klein = filtere(ohne_kommentare, klassen, tags, zaehler)
    klein = ohne_unbenutzte_schriften(klein, zaehler)
    klein = in_rem(klein, zaehler)
    kopf = (
        BANNER + "\n"
        "/* ERZEUGT von scripts/erzeuge_markdown_klein.py -- nicht von Hand aendern.\n"
        " *\n"
        " * github-markdown-css 3.0.1, eingedampft auf die Selektoren, die in `.markdown-body`\n"
        " * ueberhaupt greifen koennen. Begruendung, Messung und die Regel stehen in dem Skript.\n"
        " *\n"
        f" * {len(ohne_kommentare)} Byte -> {len(klein)} Byte\n"
        f" * {zaehler['selektoren']} Selektoren, davon {zaehler['selektoren_weg']} entfernt,\n"
        f" *   {zaehler['regeln_weg']} Regeln ganz weg\n"
        f" * {len(alle_tags)} Elementnamen im Blatt, {len(alle_tags & tags)} davon erreichbar\n"
        f" * {len(alle_klassen)} Klassennamen im Blatt, {len(klassen)} davon erreichbar\n"
        f" * {zaehler['schriften_weg']} @font-face entfernt ({zaehler['schrift_byte']} Byte)\n"
        f" * {zaehler.get('rem', 0)} Schriftgroessen von px in rem umgerechnet\n"
        " */\n"
    )
    return kopf + klein + "\n", dict(zaehler, roh=len(ohne_kommentare), klein=len(klein),
                                     tags=len(alle_tags), tags_erreichbar=len(alle_tags & tags),
                                     klassen=len(alle_klassen), klassen_erreichbar=len(klassen),
                                     tot=sorted(alle_tags - tags), herkunft=herkunft)


def pruefe() -> int:
    """Erzeugt noch einmal und vergleicht byteweise -- am Ende des Builds, wenn `dist/` steht.

    Was dieser Vergleich faengt: eine Aufgabe schreibt kuenftig eine Tabelle, eine Ueberschrift,
    eine numerierte Liste oder ein Bild. Dann stehen die zugehoerigen Elemente im Korpus, die
    Neuerzeugung behielte mehr Regeln -- und der Build bricht ab, bevor die Seite anders aussieht.
    """
    if not ZIEL.exists():
        print("erzeuge_markdown_klein: frontend/src/css/markdown_klein.css fehlt.", file=sys.stderr)
        return 1
    text, z = erzeuge()
    alt = ZIEL.read_text(encoding="utf-8")
    if alt != text:
        print("erzeuge_markdown_klein: der Build wird abgebrochen.", file=sys.stderr)
        print(f"  * frontend/src/css/markdown_klein.css ({len(alt)} Byte) passt nicht mehr zu dem,"
              f" was die Seite rendert ({len(text)} Byte waeren es jetzt).", file=sys.stderr)
        print("  `python3 scripts/erzeuge_markdown_klein.py` ausfuehren, neu bauen, dann die"
              " Bilder vergleichen (eidl/e2e/bilder.js + eidl/e2e/vergleiche_bilder.py).",
              file=sys.stderr)
        return 1
    print(f"erzeuge_markdown_klein: {z['klein']} Byte, passt zu dem, was die Seite rendert "
          f"({z['tags_erreichbar']} von {z['tags']} Elementnamen erreichbar).")
    return 0


def main(argv) -> int:
    if not QUELLE.exists():
        print(f"erzeuge_markdown_klein: {QUELLE} gibt es nicht.", file=sys.stderr)
        return 1
    if "--pruefen" in argv:
        return pruefe()
    text, z = erzeuge()
    ZIEL.write_text(text, encoding="utf-8")
    print(f"erzeuge_markdown_klein: {z['roh']} -> {z['klein']} Byte "
          f"({100 * z['klein'] / z['roh']:.1f} %); {z['selektoren']} Selektoren, "
          f"{z['selektoren_weg']} entfernt, {z['regeln_weg']} Regeln ganz weg, "
          f"{z['schriften_weg']} @font-face weg ({z['schrift_byte']} Byte).")
    print(f"  Elementnamen im Blatt: {z['tags']}, erreichbar {z['tags_erreichbar']}; "
          f"nicht erreichbar: {', '.join(z['tot'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
