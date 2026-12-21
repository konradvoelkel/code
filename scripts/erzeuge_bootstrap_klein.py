#!/usr/bin/env python3
"""Erzeugt `frontend/src/css/bootstrap_klein.css` aus dem mitgelieferten Bootstrap 4.4.1.

    python3 scripts/erzeuge_bootstrap_klein.py            # schreibt die Datei
    python3 scripts/erzeuge_bootstrap_klein.py --pruefen  # bricht ab, wenn sie nicht mehr passt

WARUM ES DAS GIBT (18.11.2026, Verschlankung Stufe 1). Gemessen an der Auslieferung des
zwanzigsten Deploys:

  * `bootstrap-4.4.1.min.css` ist **159 515 Byte** und laedt als eigenes `<link>` im Kopf --
    also render-blockierend, ohne Inhaltshash, mit `cache-control: no-cache`, und vom
    Bauwerkzeug nie gesehen.
  * Bootstrap definiert **1 548 Klassennamen**. Davon kommen **77** in der ganzen Auslieferung
    ueberhaupt als Wort vor (Buendel, HTML, eigenes Blatt, `pages.json`), und darunter sind
    noch Zufallstreffer wie `map`, `min`, `org`. **1 471 Namen kann niemand erreichen.**
  * Chromiums Abdeckung ueber einen vollen Durchgang auf der Kursseite: **3,5 %**.

DIE REGEL, nach der hier entschieden wird, ist bewusst die **grosszuegige**: ein Selektor bleibt,
wenn **jeder** Klassenname darin irgendwo in der Auslieferung als Wort vorkommt. Ein Selektor
ganz ohne Klasse (`body`, `h1`, `a:hover`, `*`) bleibt immer -- das ist Bootstraps „Reboot", und
davon haengt die Grundtypografie ab. Die Messung oben ist eine Obergrenze fuer das Benoetigte;
die Abdeckung waere eine Untergrenze. Wer purgt, nimmt die Obergrenze.

Das ersetzt keine Messung am Ergebnis: `eidl/e2e/bilder.js` nimmt alle fuenf Seiten in beiden
Schemata auf, `eidl/e2e/vergleiche_bilder.py` zaehlt die Pixel. Ohne diesen Vergleich ist
„dieselbe Optik" eine Behauptung.
"""
import json
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
# `vendor/` und nicht `public/`: alles unter `public/` kopiert Vite unveraendert in die
# Auslieferung. Genau das soll nicht mehr passieren -- die Datei ist ab jetzt Zutat und
# nicht Ergebnis. Ihre Herkunft bleibt damit nachpruefbar (dieselbe Linie wie bei den
# Symbolpfaden), ohne dass 159 kB mitfahren.
QUELLE = HIER / "frontend" / "vendor" / "bootstrap-4.4.1.min.css"
ZIEL = HIER / "frontend" / "src" / "css" / "bootstrap_klein.css"

# Erzeugte Blaetter werden bei der Wortsuche uebersprungen -- ein Ergebnis darf seine eigene
# Voraussetzung nicht stuetzen. Seit dem 18.11.2026 sind es zwei: bis `markdown_klein.css`
# dazukam, hielt `github-markdown.css` in `frontend/src/css/` Bootstraps `.border`,
# `.bg-white`, `.mb-0`, `.my-2`, `.py-0`, `.py-2` und `.px-3` am Leben -- Namen, die GitHub
# zufaellig genauso nennt und die in unserem HTML an keinem Element stehen.
ERZEUGT = {
    ZIEL,
    HIER / "frontend" / "src" / "css" / "markdown_klein.css",
}

# Wo nach benutzten Namen gesucht wird. Der gebaute Baum ist die ehrlichste Quelle -- dort steht,
# was wirklich ausgeliefert wird, einschliesslich der Klassen in `pages.json` und in den
# uebersetzten Oberflaechentexten. Faellt er weg, tut es der Quelltext auch; dann ist die Liste
# eher groesser, nie kleiner.
SUCHORTE = [
    ("dist/eidl/static/js/*.js", "das Buendel"),
    # Das gebaute Blatt steht NICHT hier: es enthaelt diese erzeugte Datei und wuerde damit
    # jede Klasse am Leben erhalten, die beim ersten Lauf drin war. Was das eigene CSS an
    # Bootstrap-Namen benutzt, steht in `frontend/src/css/*` und wird dort gelesen.
    ("dist/eidl/index.html", "die Seite"),
    # Seit dem Schnitt an `pages.json` (18.11.2026) ist das Buch ein Index plus eine Datei
    # je Seite. Das Muster nennt nur die JSON-Mitbringsel: `python_core.tar` liegt im
    # selben Verzeichnis und ist 4,7 MB Archiv, in dem keine Klassennamen stehen.
    ("dist/eidl/static/media/*.json.*.load_by_url", "die Aufgabentexte und der Buchindex"),
    ("frontend/src/**/*.js", "Quelltext"),
    ("frontend/src/**/*.jsx", "Quelltext"),
    ("frontend/src/**/*.scss", "Quelltext"),
    ("frontend/src/**/*.css", "Quelltext"),
    ("frontend/index.html", "Quelltext"),
    ("translations/ui_de.json", "Oberflaechentexte (sie tragen HTML mit Klassen)"),
]

# Namen, die bleiben muessen, obwohl sie nirgends als ganzes Wort stehen. Jede Zeile nennt einen
# Grund; wer eine ergaenzt, nennt auch einen. Leer zu sein ist hier ein gutes Zeichen -- es
# heisst, dass keine Klasse zur Laufzeit zusammengesetzt wird.
IMMER = [
    ("fade", "Bootstrap setzt sie selbst an Modals/Popovers (bis zum 22.11.2026 ahmte `reactjs-popup` sie nach)"),
    ("show", "dito -- der eingeblendete Zustand"),
    ("collapsing", "Zwischenzustand der Aufklappboxen; steht nur in Bootstraps eigenem JS"),
]


def klassen_von(css: str) -> set:
    return set(re.findall(r"\.(-?[_a-zA-Z][\w-]*)", css))


def woerter_der_auslieferung() -> tuple:
    woerter = set()
    gelesen = []
    for muster, grund in SUCHORTE:
        for pfad in sorted(HIER.glob(muster)):
            if not pfad.is_file() or pfad in ERZEUGT:
                continue   # eine erzeugte Datei darf sich nicht selbst am Leben erhalten:
                           # sonst bleibt jede Klasse drin, die beim ersten Lauf drin war
            text = pfad.read_text(encoding="utf-8", errors="replace")
            woerter |= set(re.findall(r"[A-Za-z][\w-]*", text))
            gelesen.append((pfad.relative_to(HIER).as_posix(), len(text), grund))
    return woerter, gelesen


def zerlege(css: str):
    """Minimaler CSS-Zerleger: liefert (art, kopf, rumpf) je Block der obersten Ebene.

    Gebraucht wird genau so viel, wie Bootstraps minimierte Datei enthaelt: Regeln,
    At-Regeln mit Block (`@media`, `@supports`, `@keyframes`) und At-Regeln ohne
    (`@charset`). Anfuehrungszeichen und Klammern werden mitgezaehlt, weil in
    `url("data:image/svg+xml,...")` beides vorkommt.
    """
    i, n = 0, len(css)
    while i < n:
        while i < n and css[i] in " \t\r\n":
            i += 1
        if i >= n:
            return
        start = i
        tiefe = 0
        anfuehrung = ""
        while i < n:
            z = css[i]
            if anfuehrung:
                if z == "\\":
                    i += 2
                    continue
                if z == anfuehrung:
                    anfuehrung = ""
            elif z in "\"'":
                anfuehrung = z
            elif z == "{":
                tiefe += 1
                if tiefe == 1:
                    kopf_ende = i
            elif z == "}":
                tiefe -= 1
                if tiefe == 0:
                    kopf = css[start:kopf_ende].strip()
                    rumpf = css[kopf_ende + 1:i]
                    yield ("@" if kopf.startswith("@") else "regel", kopf, rumpf)
                    i += 1
                    break
            elif z == ";" and tiefe == 0:
                yield ("@ohne", css[start:i].strip(), "")
                i += 1
                break
            i += 1
        else:
            return


def selektor_bleibt(sel: str, erlaubt: set) -> bool:
    k = klassen_von(sel)
    return all(name in erlaubt for name in k)


def filtere(css: str, erlaubt: set, zaehler: dict) -> str:
    aus = []
    for art, kopf, rumpf in zerlege(css):
        if art == "@ohne":
            aus.append(kopf + ";")
            continue
        if art == "@":
            name = kopf.split()[0].lower()
            if name.startswith("@keyframes") or name.endswith("keyframes"):
                aus.append(f"{kopf}{{{rumpf}}}")          # spaeter aussortiert
                continue
            innen = filtere(rumpf, erlaubt, zaehler)
            if innen.strip():
                aus.append(f"{kopf}{{{innen}}}")
            else:
                zaehler["at_leer"] += 1
            continue
        teile = [s.strip() for s in kopf.split(",") if s.strip()]
        behalten = [s for s in teile if selektor_bleibt(s, erlaubt)]
        zaehler["selektoren"] += len(teile)
        zaehler["selektoren_weg"] += len(teile) - len(behalten)
        if behalten:
            aus.append(f"{','.join(behalten)}{{{rumpf}}}")
        else:
            zaehler["regeln_weg"] += 1
    return "".join(aus)


def teile_deklarationen(rumpf: str):
    """`a:1;b:url(x;y)` -> ["a:1", "b:url(x;y)"] -- Semikolons in Klammern und Zeichenketten
    trennen nicht. Bootstraps Schriftlisten tragen Kommas und Anfuehrungszeichen."""
    teile, start, tiefe, anfuehrung = [], 0, 0, ""
    for i, z in enumerate(rumpf):
        if anfuehrung:
            if z == "\\":
                continue
            if z == anfuehrung:
                anfuehrung = ""
        elif z in "\"'":
            anfuehrung = z
        elif z == "(":
            tiefe += 1
        elif z == ")":
            tiefe -= 1
        elif z == ";" and tiefe == 0:
            teile.append(rumpf[start:i])
            start = i + 1
    teile.append(rumpf[start:])
    return [t for t in (x.strip() for x in teile) if t]


def ohne_tote_variablen(css: str, gelesen: set, zaehler: dict) -> str:
    """Eine `--name: wert` Deklaration, die niemand mit `var(--name)` liest, ist totes Gewicht.

    Bootstrap 4 legt in `:root` **28** solcher Namen ab (`--blue`, `--primary`, `--breakpoint-md`
    …) und benutzt selbst keinen davon -- sie sind ein Angebot an den, der Bootstrap einbindet.
    Hier liest sie niemand. Solange die Datei als eigenes `<link>` daneben lag, fielen sie nicht
    auf; im Buendel stehen sie in **unserem** Blatt, und `aus_einem_guss.js` Punkt 4 hat sie
    prompt als sechs fremde Farbtoene gemeldet (#007bff 38 Grad von der Marke, #dc3545 86,
    #28a745 148 …). Die Probe hatte recht: eine Farbe, die niemand entschieden hat, gehoert
    nicht in das Blatt dieser Seite -- auch dann nicht, wenn sie nichts faerbt.
    """
    aus = []
    for art, kopf, rumpf in zerlege(css):
        if art == "@ohne":
            aus.append(kopf + ";")
            continue
        if art == "@":
            innen = ohne_tote_variablen(rumpf, gelesen, zaehler)
            if innen.strip():
                aus.append(f"{kopf}{{{innen}}}")
            continue
        behalten = []
        for dekl in teile_deklarationen(rumpf):
            name = dekl.split(":", 1)[0].strip()
            if name.startswith("--") and name not in gelesen:
                zaehler["variablen_weg"] += 1
                continue
            behalten.append(dekl)
        if behalten:
            aus.append(f"{kopf}{{{';'.join(behalten)}}}")
        else:
            zaehler["regeln_weg"] += 1
    return "".join(aus)


# BOOTSTRAP TRAEGT FORM BEI, KEINE FARBE. Die Regel stand erst milder da ("kein Ton weiter als
# 12 Grad von den vier entschiedenen"), und die Probe hat sie korrigiert: `aus_einem_guss.js`
# Punkt 4 misst das ausgelieferte Blatt gegen **den Markenton**, nicht gegen die vier. Die drei
# Bedeutungstoene stehen bei uns als Token (`var(--gelungen)`), nie als Zahl -- also ist jedes
# bunte Literal in diesem Blatt fremd, auch Bootstraps `#28a745`, das zufaellig nur drei Grad
# neben `--gelungen` liegt. Wo wir eine Farbe wollen, steht sie in `_marke.scss`.
NEUTRAL = 0.02          # Chroma, unterhalb dessen eine Farbe als grau gilt und bleiben darf
FARBWORT = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\([^)]*\)|\bhsla?\([^)]*\)")


def _oklch(r: float, g: float, b: float) -> tuple:
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = f(r), f(g), f(b)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    import math
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s_
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s_
    return math.hypot(a, bb), math.degrees(math.atan2(bb, a)) % 360


def _werte(text: str):
    for m in FARBWORT.finditer(text):
        w = m.group(0)
        if w.startswith("#"):
            h = w[1:]
            if len(h) in (3, 4):
                h = "".join(z * 2 for z in h[:3])
            if len(h) < 6:
                continue
            yield tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        else:
            zahlen = re.findall(r"-?[\d.]+%?", w)
            if w.startswith("rgb") and len(zahlen) >= 3 and not any("%" in z for z in zahlen[:3]):
                yield tuple(float(z) for z in zahlen[:3])


def fremder_ton(text: str) -> bool:
    """Traegt diese Deklaration ueberhaupt eine bunte Farbe?"""
    for rgb in _werte(text):
        chroma, _ton = _oklch(*rgb)
        if chroma > NEUTRAL:
            return True
    return False


def ohne_fremde_farben(css: str, zaehler: dict) -> str:
    """Bootstrap darf Form beitragen, aber keine Farbe.

    Gemessen am 18.11.2026, nachdem Bootstrap ins Buendel gezogen war: `aus_einem_guss.js`
    Punkt 4 meldete sechs fremde Toene, die seit jeher ausgeliefert wurden und die er nie
    sehen konnte, weil sie in einer eigenen Datei lagen -- `a{color:#007bff}` (38 Grad von der
    Marke), `a:hover{color:#0056b3}`, `code{color:#e83e8c}` (62 Grad), `.mark,mark{...#fcf8e3}`
    (163 Grad), `.form-control:focus{border-color:#80bdff}`, `.btn-primary{...#007bff}`.

    Im Bild aendert ihr Wegfall nichts: jede dieser Stellen ist in `_marke.scss`,
    `main.scss` oder `github-markdown.css` entschieden, und die kommen spaeter. Genau das macht
    sie zu totem Gewicht -- und das Loeschen zur Probe darauf: faerbt sich danach etwas blau,
    war unsere eigene Entscheidung unvollstaendig, und wir wollen es wissen.

    Graue Werte bleiben (Chroma <= 0,02): sie tragen keine Bedeutung, und ueber sie urteilt
    der Bildvergleich.

    Die Regel war zuerst milder und liess Toene durch, die nahe an den vier entschiedenen lagen.
    Punkt 4 hat sie korrigiert: er misst gegen **den Markenton**, weil die drei Bedeutungstoene
    bei uns als Token stehen und nie als Zahl. Bootstraps `#28a745` liegt drei Grad neben
    `--gelungen` und ist trotzdem ein Literal, das niemand hier entschieden hat.
    """
    aus = []
    for art, kopf, rumpf in zerlege(css):
        if art == "@ohne":
            aus.append(kopf + ";")
            continue
        if art == "@":
            innen = ohne_fremde_farben(rumpf, zaehler)
            if innen.strip():
                aus.append(f"{kopf}{{{innen}}}")
            continue
        behalten = []
        for dekl in teile_deklarationen(rumpf):
            if fremder_ton(dekl):
                zaehler["farben_weg"] += 1
                continue
            behalten.append(dekl)
        if behalten:
            aus.append(f"{kopf}{{{';'.join(behalten)}}}")
        else:
            zaehler["regeln_weg"] += 1
    return "".join(aus)


def ohne_unbenutzte_keyframes(css: str) -> str:
    namen = set(re.findall(r"@(?:-webkit-)?keyframes\s+([\w-]+)", css))
    benutzt = set()
    for name in namen:
        # `animation: name ...` oder `animation-name: name`
        if re.search(rf"animation(?:-name)?\s*:[^;}}]*\b{re.escape(name)}\b", css):
            benutzt.add(name)
    aus = []
    for art, kopf, rumpf in zerlege(css):
        if art == "@" and "keyframes" in kopf.split()[0].lower():
            name = kopf.split()[-1]
            if name not in benutzt:
                continue
        aus.append(f"{kopf};" if art == "@ohne" else f"{kopf}{{{rumpf}}}")
    return "".join(aus)


def erzeuge() -> tuple:
    roh = QUELLE.read_text(encoding="utf-8")
    # DER LIZENZHINWEIS WIRD HERAUSGELOEST UND OBEN WIEDER HINGESETZT, und das ist am 18.11.2026
    # teuer gelernt: er stand in der Quelldatei vor `:root{--blue:#007bff;…}`, und der Zerleger
    # las ihn als Teil von dessen Selektorkopf. Als das Entfernen toter Variablen `:root` leerte,
    # fiel die Regel weg -- **und der MIT-Hinweis mit ihr**. Gemerkt hat es nur die Pruefung in
    # `scripts/erzeuge_lizenzen.py`, die genau danach sucht. Ein Hinweis, der an einem Selektor
    # haengt, haengt am falschen Ort.
    m = re.search(r"/\*!.*?\*/", roh, re.S)
    banner = m.group(0) if m else ""
    if not banner:
        raise SystemExit("erzeuge_bootstrap_klein: in der Quelldatei steht kein /*! */-Hinweis. "
                         "Ohne ihn darf Bootstrap nicht weitergegeben werden (MIT).")
    roh = roh.replace(banner, "", 1)
    woerter, gelesen = woerter_der_auslieferung()
    alle = klassen_von(roh)
    erlaubt = (alle & woerter) | {n for n, _ in IMMER}
    zaehler = dict(selektoren=0, selektoren_weg=0, regeln_weg=0, at_leer=0)
    zaehler["variablen_weg"] = 0
    zaehler["farben_weg"] = 0
    klein = filtere(roh, erlaubt, zaehler)
    # Wer liest `var(--name)`? Im behaltenen CSS selbst, im eigenen Blatt und im Buendel.
    gelesen = set(re.findall(r"var\(\s*(--[\w-]+)", klein))
    for muster, _ in SUCHORTE:
        for pfad in sorted(HIER.glob(muster)):
            if pfad.is_file() and pfad not in ERZEUGT:
                gelesen |= set(re.findall(r"var\(\s*(--[\w-]+)",
                                          pfad.read_text(encoding="utf-8", errors="replace")))
    klein = ohne_tote_variablen(klein, gelesen, zaehler)
    klein = ohne_fremde_farben(klein, zaehler)
    klein = ohne_unbenutzte_keyframes(klein)
    kopf = (
        # Zuerst der Lizenzhinweis, und als `/*! */`, damit ihn keine Minimierung wegwirft.
        banner + "\n"
        "/* ERZEUGT von scripts/erzeuge_bootstrap_klein.py -- nicht von Hand aendern.\n"
        " *\n"
        " * Bootstrap 4.4.1, auf die Selektoren eingedampft, die diese Seite erreichen kann.\n"
        " * Begruendung, Messung und die Regel dafuer stehen in dem Skript.\n"
        " *\n"
        f" * {len(roh)} Byte -> {len(klein)} Byte\n"
        f" * {len(alle)} Klassennamen definiert, {len(erlaubt)} erreichbar\n"
        f" * {zaehler['selektoren']} Selektoren, davon {zaehler['selektoren_weg']} entfernt\n"
        f" * {zaehler['variablen_weg']} nie gelesene `--variablen` entfernt\n"
        f" * {zaehler['farben_weg']} Deklarationen mit nicht entschiedenem Farbton entfernt\n"
        " *\n"
        " * Lizenz: MIT, Copyright (c) 2011-2019 Twitter, Inc. / The Bootstrap Authors.\n"
        " * Der Volltext steht in dist/LIZENZEN.txt.\n"
        " */\n"
    )
    return kopf + klein + "\n", dict(zaehler, roh=len(roh), klein=len(klein),
                                     klassen=len(alle), erlaubt=len(erlaubt),
                                     gelesen=len(gelesen))


def pruefe() -> int:
    """Erzeugt noch einmal und vergleicht byteweise.

    Der Lauf gehoert ans ENDE des Builds, wenn `dist/` steht: elf der erreichbaren Namen
    (`popover`, `tooltip`, `arrow`, `fade`, `show`, `col`, `m-1`, `lead`, `mark`, `hide`, `w3`)
    kommen aus dem gebauten Buendel und aus keiner Quelldatei -- ein Lauf vor dem Bauen saehe
    sie nicht und wuerde zu wenig behalten.

    Was dieser Vergleich faengt, ist der Fall, der wehtut: jemand benutzt eine Bootstrap-Klasse,
    die hier weggefallen ist. Dann steht sie im neuen Buendel, die Neuerzeugung behielte mehr --
    und der Vergleich schlaegt fehl, bevor die Seite anders aussieht.
    """
    if not ZIEL.exists():
        print("erzeuge_bootstrap_klein: frontend/src/css/bootstrap_klein.css fehlt.",
              file=sys.stderr)
        return 1
    text, z = erzeuge()
    alt = ZIEL.read_text(encoding="utf-8")
    if alt != text:
        print("erzeuge_bootstrap_klein: der Build wird abgebrochen.", file=sys.stderr)
        print(f"  * frontend/src/css/bootstrap_klein.css ({len(alt)} Byte) passt nicht mehr zu "
              f"dem, was das gebaute Buendel benutzt ({len(text)} Byte waeren es jetzt).",
              file=sys.stderr)
        neu_namen = sorted(klassen_von(text) - klassen_von(alt))
        if neu_namen:
            print(f"    neu benutzte Klassen: {', '.join(neu_namen[:30])}", file=sys.stderr)
        print("  `python3 scripts/erzeuge_bootstrap_klein.py` ausfuehren, neu bauen, dann die "
              "Bilder vergleichen (eidl/e2e/bilder.js + eidl/e2e/vergleiche_bilder.py).",
              file=sys.stderr)
        return 1
    print(f"erzeuge_bootstrap_klein: {z['klein']} Byte, passt zum gebauten Buendel "
          f"({z['erlaubt']} erreichbare Klassen von {z['klassen']}).")
    return 0


def main(argv) -> int:
    if not QUELLE.exists():
        print(f"erzeuge_bootstrap_klein: {QUELLE} gibt es nicht.", file=sys.stderr)
        return 1
    if "--pruefen" in argv:
        return pruefe()
    text, z = erzeuge()
    ZIEL.write_text(text, encoding="utf-8")
    print(f"erzeuge_bootstrap_klein: {z['roh']} -> {z['klein']} Byte "
          f"({100 * z['klein'] / z['roh']:.1f} %); {z['klassen']} Klassennamen definiert, "
          f"{z['erlaubt']} erreichbar; {z['selektoren']} Selektoren, "
          f"{z['selektoren_weg']} entfernt, {z['regeln_weg']} Regeln ganz weg, "
          f"{z['variablen_weg']} tote Variablen weg, {z['farben_weg']} fremde Farben weg.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
