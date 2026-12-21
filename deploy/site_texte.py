#!/usr/bin/env python3
"""Rendert Impressum und Datenschutz aus deploy/texte/*.md mit den Angaben aus deploy/site.env und
deploy/site.local.env (Kontakt, Anschrift; ignoriert) nach dist/.

    python deploy/site_texte.py [DIST]

Schreibt dist/impressum/index.html, dist/datenschutz/index.html, dist/robots.txt, dist/sitemap.xml und
die Startseite dist/index.html. Bricht ab, wenn Kontakt oder Anschrift fehlen (das Impressum darf nicht
leer ausgeliefert werden). Bei STAGING=1 sperrt robots.txt alles und jede Seite trägt noindex.

Seit dem 18.11.2026 (SEO-Durchgang) trägt jede Seite zusätzlich: eine Beschreibung, eine kanonische
Adresse, Open-Graph-Angaben samt selbst gehostetem Vorschaubild und — auf der Startseite — ein
`Course`-Schema. Zwei Dinge daran sind kein Geschmack, sondern Vorgabe:

* **Der Anbieter ist eine Person, keine Hochschule.** Das Impressum sagt ausdrücklich, dass dieses
  Angebot privat ist und in keiner Verbindung zur HHU steht. Ein Schema, das „provider: HHU" sagt,
  widerspräche dem Impressum — und Maschinen lesen das Schema.
* **Keine Kontaktadresse im Schema.** Sie steht im Impressum, verschleiert, und gehört nicht in
  maschinenlesbarer Form in jede Seite.
"""
import datetime
import html
import json
import re
import urllib.parse
import pathlib
import subprocess
import sys

import markdown

HERE = pathlib.Path(__file__).resolve().parent
DIST = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "dist")

# Dieses Skript laeuft als `deploy/site_texte.py` und nicht als Modul, also liegt die Wurzel des
# Depots nicht im Suchpfad. Eine Zeile dafuer ist billiger als eine zweite Kopie der Regel, nach
# der ein Aufgabentitel aus dem Korpus gelesen wird (`scripts/korpus_titel.py` sagt, warum).
sys.path.insert(0, str(HERE.parent))
from scripts.korpus_titel import aufgabentitel   # noqa: E402


def lies_env(pfad):
    werte = {}
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if zeile and not zeile.startswith("#") and "=" in zeile:
            k, v = zeile.split("=", 1)
            werte[k.strip()] = v.strip()
    return werte


# Kontakt und Anschrift liegen seit dem 27.11.2026 in der ignorierten `site.local.env` (sie
# gehoeren nicht ins Repository und nicht in seine Geschichte); alles andere in `site.env`.
env = lies_env(HERE / "site.env")
if (HERE / "site.local.env").exists():
    env.update(lies_env(HERE / "site.local.env"))
for pflicht in ("SITE_ORIGIN", "SITE_KONTAKT", "SITE_ANSCHRIFT"):
    if not env.get(pflicht):
        sys.exit(f"site_texte.py: {pflicht} fehlt (Kontakt und Anschrift in deploy/site.local.env, Vorlage "
                 "deploy/site.local.env.example) – ohne Impressumsangaben wird nicht gebaut")
staging = env.get("STAGING", "0") == "1"
anschrift = "".join("  \n" + html.escape(z) for z in env["SITE_ANSCHRIFT"].split("|"))

ROBOTS_META = '<meta name="robots" content="noindex, nofollow">' if staging else ""
# Impressum und Datenschutz gehoeren in keinen Index; sie stehen auch nicht in
# der Sitemap. `nofollow` nicht: ihre Links fuehren zu Seiten, die gefunden werden sollen.
NOINDEX = '<meta name="robots" content="noindex">'
ORIGIN = env["SITE_ORIGIN"].rstrip("/")
VORSCHAUBILD = f"{ORIGIN}/eidl/sozialbild.png"   # liegt in frontend/public/, 1200x630
# Was auf dem Bild steht, fuer `og:image:alt` (23.11.2026, erstes SEO-Audit, Befund 17). Derselbe Satz
# steht in `frontend/index.html`.
BILDTEXT = ("EiDL interaktiv: Programmieraufgaben zur Vorlesung Einführung in Deep Learning, "
            "PyTorch im Browser")

# Die Adressen, die diese Seite hat, und die Fusszeile -- beides aus `frontend/src/navigation.json`
# und nicht von Hand. Dieselbe Datei liest `frontend/src/Fusszeile.js` fuer die Kursseite und das
# Inhaltsverzeichnis; es gibt also keine zweite Liste, die auseinanderlaeuft. Das ist dasselbe
# Muster wie bei `_marke.scss` (Farben) und `site.local.env` (Anschrift): eine Tatsache, eine Datei.
#
# Warum die Datei im Frontend liegt und nicht hier: die React-Seite kann sie nur von dort
# importieren, Python kann von ueberall lesen. Die Richtung ergibt sich also aus der Einschraenkung
# und nicht aus dem Geschmack.
NAVIGATION = json.loads(
    (HERE.parent / "frontend" / "src" / "navigation.json").read_text(encoding="utf-8"))
assert NAVIGATION["seiten"], "frontend/src/navigation.json nennt keine Seiten mehr"

# Was hier nicht steht, steht auch nicht in der Sitemap, und das soll eine Entscheidung sein
# (die Lizenzdatei etwa gehoert nicht hinein) -- die Entscheidung heisst `"sitemap": true`.
SEITEN = {s["pfad"]: (s["titel"], s["beschreibung"])
          for s in NAVIGATION["seiten"] if s["beschreibung"]}
SITEMAP = [s["pfad"] for s in NAVIGATION["seiten"] if s["sitemap"]]


def fusszeile(aktuell, stand=None):
    """Dieselbe Zeile auf jeder Seite; der Eintrag der eigenen Seite wird nicht verlinkt.

    Ein Link auf die Seite, auf der man schon steht, kostet eine Vorlesestimme einen
    Tabulatorsprung und bringt niemandem etwas -- `aria-current="page"` sagt stattdessen, wo man
    ist. Die Reihenfolge ist die der Datei und wird hier nicht sortiert: sie ist eine Aussage
    (Start, Verzeichnis, Ueber, dann die Pflichttexte) und keine Zufallsfolge.
    """
    teile = []
    for s in NAVIGATION["seiten"]:
        if not s["fuss"]:
            continue
        name = html.escape(s["fuss"])
        teile.append(f'<span aria-current="page">{name}</span>' if s["pfad"] == aktuell
                     else f'<a href="{s["pfad"]}">{name}</a>')
    if NAVIGATION.get("skript"):
        teile.append(f'<a href="{NAVIGATION["skript"]}">Skript</a>')
    # Eine Liste und kein Fliesstext mit Mittelpunkten dazwischen, und das aus zwei Gruenden:
    # die Kursseite baut dieselbe Zeile als <ul> (`frontend/src/Fusszeile.js`), und ein „·" als
    # Textzeichen liest eine Vorlesestimme mit -- „Start Punkt Ueber Punkt Impressum". Der
    # Trenner kommt aus dem Stylesheet (`.fuss li:not(:last-child)::after`) und steht damit
    # nicht im Zugaenglichkeitsbaum.
    # Der Stand der Seite als Datum (erstes SEO-Audit, Befund 11), unter der Liste wie auf der
    # Kursseite (`Fusszeile.js`).
    datum = (f'<p class="stand">Stand: <time datetime="{stand}">{".".join(reversed(stand.split("-")))}</time></p>'
             if stand else "")
    return ('<nav class="fuss" aria-label="Weitere Seiten"><ul>'
            + "".join(f"<li>{x}</li>" for x in teile) + "</ul>" + datum + "</nav>")
# Die Farben kommen aus derselben Datei wie die der Kursseite -- es gibt genau eine Quelle dafuer,
# und sie liegt im Frontend, weil die Kursseite sie ueber Sass einbindet (`@use "marke"`). Hier wird
# sie woertlich gelesen und in den <style> geschrieben. Frueher standen die vier Farben hier als
# zweite Kopie; am 18.11.2026 ist daraus eine Quelle geworden, zusammen mit der Umstellung der
# Kursseite von Bootstraps Blau auf die Marke. Faellt die Datei weg, bricht der Build hier und
# nicht erst im Browser.
_MARKE_ROH = (HERE.parent / "frontend" / "src" / "css" / "_marke.scss").read_text(encoding="utf-8")
assert "--marke:" in _MARKE_ROH, "frontend/src/css/_marke.scss traegt keine Token mehr"
# Die Begruendungen in jener Datei sind lang und gehoeren dorthin, nicht in den <style> jeder
# Seite: Vite minifiziert sie fuer die Kursseite weg, hier muss es von Hand passieren (sonst
# reisen rund 2 kB Erklaerung mit jeder statischen Seite mit).
#
# Der Ausdruck ist bewusst schlicht und stolpert ueber eine CSS-Zeichenkette, die `/*` enthaelt
# (`content: "/*"`). Geprueft wird das **nach** dem Entfernen, nicht davor: im Kommentar selbst
# stehen Anfuehrungszeichen (`@use "marke"`), im Regelwerk duerfen keine stehen. Bleibt danach ein
# Anfuehrungszeichen uebrig, hat jemand eine Zeichenkette eingefuehrt und muss diesen Filter
# verbessern -- dann bricht der Build hier und nicht still im Browser.
def _ohne_kommentare(css: str) -> str:
    """Entfernt /* … */ aus CSS -- mit einem Automaten, nicht mit einem regulaeren Ausdruck.

    Zwei Anlaeufe davor, beide am 18.11.2026 und beide lehrreich:
      1. „Die Datei darf keine Zeichenketten enthalten" fiel um, sobald ein Schriftstapel mit
         `"Segoe UI"` dazukam. Zeichenketten sind in CSS voellig normal.
      2. „Keine Zeichenkette darf einen Kommentarmarker enthalten" fiel um, weil der Pruefer die
         Anfuehrungszeichen *in den Kommentaren* fuer Zeichenketten hielt (`@use "marke"`).

    Beides sind Formen desselben Fehlers: wer Kommentare und Zeichenketten getrennt betrachtet,
    liegt falsch, weil jede die andere neutralisiert. Also ein Durchlauf, der beide Zustaende
    kennt -- in einem Kommentar beginnt kein Zeichenkette, in einer Zeichenkette kein Kommentar.
    """
    aus = []
    i, n = 0, len(css)
    in_zk = None
    in_komm = False
    while i < n:
        z = css[i]
        if in_komm:
            if css[i:i + 2] == "*/":
                in_komm = False
                i += 2
                continue
        elif in_zk:
            aus.append(z)
            if z == "\\" and i + 1 < n:
                aus.append(css[i + 1])
                i += 2
                continue
            if z == in_zk:
                in_zk = None
        elif css[i:i + 2] == "/*":
            in_komm = True
            i += 2
            continue
        else:
            aus.append(z)
            if z in "\"'":
                in_zk = z
        i += 1
    assert not in_komm, "_marke.scss: unbeendeter Kommentar"
    assert in_zk is None, "_marke.scss: unbeendete Zeichenkette"
    return "".join(aus).strip()


MARKE = _ohne_kommentare(_MARKE_ROH)
assert "--marke:" in MARKE and "--schrift:" in MARKE and "--mass:" in MARKE \
    and "--schrift-anzeige:" in MARKE and "@font-face" in MARKE and "/*" not in MARKE, \
    "Kommentarfilter hat die Token zerlegt"

# DIE ADRESSE DER SCHRIFT. In `_marke.scss` steht `url("/schrift/…")`, weil das die Form ist, in
# der Vite eine Datei aus `public/` benennt; Vite setzt beim Bauen `base` davor. Diese Seiten
# sehen kein Vite, also wird es hier getan -- einmal, an einer Stelle, mit Zusicherung.
#
# Warum nicht einfach die fertige Adresse in `_marke.scss`? Weil Vite sie dann nicht als Verweis
# auf `public/` erkennt, sondern gegen `root` aufloest -- gegen das Ausgabeverzeichnis des
# vorigen Builds. Die Begruendung samt Messung steht in `_marke.scss` ueber dem `@font-face`.
_VORHER, _NACHHER = 'url("/schrift/', 'url("/eidl/schrift/'
assert MARKE.count(_VORHER) == 1, \
    f"_marke.scss: {MARKE.count(_VORHER)}x {_VORHER} -- erwartet genau einmal (die Anzeigeschrift)"
MARKE = MARKE.replace(_VORHER, _NACHHER)
# Und die Gegenrichtung: danach darf keine Adresse mehr auf `/schrift/` zeigen, denn unter `/`
# liegt die Datei nicht. Faellt diese Zeile, laedt die Schrift auf den statischen Seiten nicht --
# sichtbar nur daran, dass die Ueberschriften in der Systemschrift stehen bleiben. Gemessen wird
# es trotzdem: `eidl/e2e/aus_einem_guss.js` Punkt 8 verlangt die *geladene* Schrift, nicht den
# Schriftstapel (Gegenprobe `schriftadresse`).
import re as _re
assert not _re.search(r'url\(\s*"?/schrift/', MARKE), "Adresse der Schrift nicht umgesetzt"
assert _NACHHER in MARKE

# Die Zahlen stehen nicht mehr hier: `--mass`, `--rand` und `--luft` kommen seit dem 18.11.2026
# aus `_marke.scss`, damit das Inhaltsverzeichnis dieselbe Zeilenlaenge bekommen kann. Vorher
# standen 42rem hier und Bootstraps Container dort -- gleiche Farbe, gleiche Schrift, und trotzdem
# zwei Seiten, die man sofort auseinanderhaelt.
STIL = MARKE + """
body { font: 1.0625rem/1.55 var(--schrift); margin: 0; background: var(--grund); color: var(--tinte); }
main { max-width: var(--mass); margin: 0 auto; padding: var(--luft) var(--rand) var(--luft-unten); }
a { color: var(--marke); }
h1, h2, h3 { font-family: var(--schrift-anzeige); letter-spacing: -.015em; }
h1 { display: flex; align-items: center; gap: .6rem; }
h1 img { width: 48px; height: 48px; }
.vorschau { background: var(--flaeche); padding: .4rem 1rem; text-align: center; font-size: .9rem; }
.fuss { margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid var(--linie);
        font-size: .95rem; color: var(--leise); }
/* Ohne Mittelpunkte seit dem 27.11.2026: Brach die Zeile um, hing einer am Zeilenende, und CSS
   kann den letzten Eintrag einer Zeile nicht erkennen. Auf dem Telefon zwei Spalten, damit die
   Eintraege untereinander fluchten. Dieselbe Regel steht in `css/main.scss`. */
.fuss ul { list-style: none; display: flex; flex-wrap: wrap; gap: .25rem 1.25rem; margin: 0; padding: 0; }
@media (width < 30em) { .fuss ul { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 1.25rem; } }
/* Listen mit schmalerem Einzug: die Ziffern stehen an der Textkante der Absaetze statt 20 px
   davor eingerueckt (27.11.2026, Fluchtlinien). 1.6em reicht fuer zweistellige Nummern. */
main :is(ol, ul) { padding-left: 1.6em; }
/* Der Blockquote auf /ueber/ war links und rechts 40 px eingerueckt und brach rechts die Spalte.
   Jetzt rechts buendig, links eine Linie statt des Einzugs. */
blockquote { margin: 1rem 0; padding-left: 1rem; border-left: 3px solid var(--linie); }
/* Unterstrichen, und zwar auf beiden Seiten gleich: in der Fusszeile unterscheidet sonst
   nur die Farbe einen Link von der aktuellen Seite, und WCAG 1.4.1 sagt, dass Farbe nicht
   das einzige Mittel sein darf. Die Kursseite setzt `text-decoration: none` auf ihre
   Links; ohne diese Zeile saehe dieselbe Zeile auf zwei Seiten verschieden aus. */
.fuss a { text-decoration: underline; }
/* Zielgroesse mindestens 24 px (WCAG 2.5.8; erstes SEO-Audit, Befund 13). Dieselbe Regel steht in
   `css/main.scss` fuer die Kursseite. */
.fuss a, .fuss [aria-current] { display: inline-block; padding-block: .3rem; }
.fuss [aria-current] { font-weight: 600; color: var(--tinte); }
/* Auf Touch-Geraeten 44 px (27.11.2026; dieselbe Regel in `css/main.scss`).
   Die Kapitelliste der Startseite und der Startlink bekommen Polster statt `inline-block`: das
   Polster eines Inline-Elements vergroessert die Trefferflaeche, ohne die Zeilen zu verschieben,
   und der naechste Link steht mindestens eine Beschreibungszeile tiefer. */
@media (pointer: coarse) {
  .fuss a, .fuss [aria-current] { display: inline-flex; align-items: center; min-block-size: 44px; padding-block: 0; }
  .kapitel a, a.los { padding-block: .7rem; }
}
.fuss .stand { margin: .5rem 0 0; font-size: .9em; }
"""


def seite(titel, inhalt_html, pfad, schema=None):
    banner = '<div class="vorschau">Vorschau – noch nicht öffentlich angekündigt</div>' if staging else ""
    fuss = fusszeile(pfad, STAND.get(pfad))
    beschreibung = html.escape(SEITEN[pfad][1])
    # Der Titel im Kopf ist nicht der Eintrag in der Fusszeile: die Startseite heisst dort
    # „Start", im Suchergebnis soll sie sagen, was sie ist (erstes SEO-Audit, Befund 7).
    voller_titel = f"{KOPFTITEL.get(pfad, titel)} – EiDL interaktiv"
    jsonld = (f'\n<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>'
              if schema else "")
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{html.escape(voller_titel)}</title>{ROBOTS_META or (NOINDEX if pfad not in SITEMAP else "")}
<meta name="description" content="{beschreibung}">
<link rel="canonical" href="{ORIGIN}{pfad}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="EiDL interaktiv">
<meta property="og:locale" content="de_DE">
<meta property="og:title" content="{html.escape(voller_titel)}">
<meta property="og:description" content="{beschreibung}">
<meta property="og:url" content="{ORIGIN}{pfad}">
<meta property="og:image" content="{VORSCHAUBILD}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{BILDTEXT}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image:alt" content="{BILDTEXT}">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/svg+xml" href="/eidl/eidl-code-logo.svg">
<link rel="apple-touch-icon" href="/eidl/192x192.png">
<link rel="preload" href="/eidl/schrift/space-grotesk-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{STIL}</style>{jsonld}</head>
<body>{banner}<main>{inhalt_html}{fuss}</main></body></html>
"""


# Jede Datei geht durch diese Hand, und sie prueft eine Sache: **keine Steuerzeichen**.
#
# Der Grund ist zweimal derselbe Fehler am 18.11.2026. Beide Male stand in einer gewoehnlichen
# Python-Zeichenkette eine Folge, die wie ein CSS-Escape aussieht und eine Oktalzahl ist; beide
# Male landete ein NUL-Byte auf **jeder** statischen Seite, und `file` nannte sie danach "data"
# statt HTML. Gemerkt hat es beide Male das Auge -- das erste Mal am Bildschirm ("b7" im Text),
# das zweite Mal daran, dass `grep` die Seite als Binaerdatei behandelte und schwieg.
#
# Niemand prueft das sonst: der Browser verzeiht es, die Proben lesen gerendertes DOM, und
# `pruefe_baum.py` zaehlt Dateinamen. Ein Riegel an der Stelle, an der geschrieben wird, faengt
# dagegen jede Herkunft -- Markdown, Token, Kommentar, Schema -- und nicht nur die zwei bekannten.
#
# Erlaubt sind Tabulator, Zeilenvorschub und Wagenruecklauf. Alles andere unter 0x20 bricht ab.
def schreibe(ziel, text: str) -> None:
    schlecht = sorted({ord(z) for z in text if ord(z) < 0x20 and z not in "\t\n\r"})
    if schlecht:
        stelle = next(i for i, z in enumerate(text) if ord(z) in schlecht)
        raise AssertionError(
            f"{ziel}: Steuerzeichen {['0x%02x' % c for c in schlecht]} im Text. "
            f"Umgebung: {text[max(0, stelle - 70):stelle + 20]!r}. "
            "Haeufigste Ursache: eine Folge wie ein CSS-Escape in einer Python-Zeichenkette, "
            "die Python als Oktalzahl liest."
        )
    ziel.write_text(text, encoding="utf-8")


# Die Seite fuer jeden 404 (23.11.2026, erstes SEO-Audit, Befund 3). Caddy liefert sie unter
# `handle_errors` aus, also unter JEDER Adresse, die es nicht gibt: darum nur absolute Links,
# kein Canonical, und immer noindex -- auch nach der Freigabe ist eine Fehlerseite kein Ziel
# fuer eine Suchmaschine. Vorher war der 404 leer, null Byte ohne Content-Type.
def fehlerseite():
    return f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Seite nicht gefunden – EiDL interaktiv</title><meta name="robots" content="noindex">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/svg+xml" href="/eidl/eidl-code-logo.svg">
<style>{STIL}</style></head>
<body><main>
<h1>Diese Seite gibt es nicht</h1>
<p>Unter dieser Adresse liegt nichts – vielleicht ein Tippfehler oder ein alter Link.</p>
<ul>
<li><a href="/eidl/">Zu den Übungen</a></li>
<li><a href="/eidl/#toc">Inhaltsverzeichnis</a> mit allen Kapiteln</li>
<li><a href="/">Startseite</a></li>
</ul>
{fusszeile(None)}</main></body></html>
"""


def rendere(name, schema=None):
    md = (HERE / "texte" / f"{name}.md").read_text(encoding="utf-8")
    md = md.replace("__ANSCHRIFT__", anschrift).replace("__KONTAKT__", html.escape(env["SITE_KONTAKT"]))
    md = md.replace("__ORIGIN__", ORIGIN)
    assert "__" not in md, f"Platzhalter in {name}.md nicht ersetzt"
    titel = md.splitlines()[0].lstrip("# ").strip()
    ziel = DIST / name / "index.html"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    schreibe(ziel, seite(titel, markdown.markdown(md), f"/{name}/", schema=schema))


# „/ueber/" hiess „Über EiDL interaktiv – EiDL interaktiv" (erstes SEO-Audit, Befund 18).
KOPFTITEL = {"/": "PyTorch-Übungen im Browser", "/ueber/": "Über die Übungen"}


# Der Stand jeder Seite als Datum (23.11.2026, erstes SEO-Audit, Befund 11): sichtbar in der
# Fusszeile, als `<lastmod>` in der Sitemap und als `dateModified` im Schema. Es ist das Datum
# des letzten Commits auf die Quelle der Seite und nicht die Deploy-Zeit -- die steht in jeder
# `last-modified`-Zeile gleich und sagt nichts ueber den Inhalt. Die Kapitel bringen ihr Datum im
# Buchindex mit (`scripts/generate_static_files.py`, `stand`). Ohne git gibt es kein Datum.
def git_datum(*pfade):
    # Ungespeicherte Aenderungen zaehlen als heute (27.11.2026): gebaut wird vor dem Commit, und
    # sonst stand nach jeder Aenderung das Datum davor auf der Seite.
    try:
        offen = subprocess.run(["git", "-C", str(HERE.parent), "status", "--porcelain", "--",
                                *map(str, pfade)], capture_output=True, text=True, check=True).stdout.strip()
        if offen:
            return datetime.date.today().isoformat()
        return subprocess.run(["git", "-C", str(HERE.parent), "log", "-1", "--format=%cs", "--",
                               *map(str, pfade)], capture_output=True, text=True, check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


_INDEX_FRUEH = json.loads(
    (HERE.parent / "frontend/src/book/buch_index.json.load_by_url").read_text(encoding="utf-8"))
STAND_KAPITEL = {slug: seite_.get("stand") for slug, seite_ in _INDEX_FRUEH["pages"].items()}
_kurs_stand = max((d for d in STAND_KAPITEL.values() if d), default=None)
STAND = {f"/{name}/": git_datum(HERE / "texte" / f"{name}.md")
         for name in ("impressum", "datenschutz", "ueber")}
STAND["/eidl/"] = _kurs_stand
STAND["/"] = max((d for d in (_kurs_stand, git_datum(pathlib.Path(__file__).resolve())) if d), default=None)

rendere("impressum")
rendere("datenschutz")
# Die Ueber-Seite traegt die Person, auf die Kurs, Kapitel und Website zeigen (27.11.2026, zweites
# SEO-Audit, S3): `/ueber/#autor` war bis dahin nur als eingebetteter `provider` beschrieben, und
# auf der Seite selbst gab es kein Element mit dieser Kennung. Jetzt traegt der Name des Autors im
# Abschnitt „Lizenzen" `id="autor"` (`texte/ueber.md`).
_kurs_json = json.loads((HERE / "kurs.json").read_text(encoding="utf-8"))
_anbieter = _kurs_json["anbieter"]
rendere("ueber", schema={
    "@context": "https://schema.org",
    "@type": "AboutPage",
    "@id": f"{ORIGIN}/ueber/",
    "url": f"{ORIGIN}/ueber/",
    "name": "Über die Übungen",
    "inLanguage": "de",
    "isPartOf": {"@type": "WebSite", "@id": f"{ORIGIN}/#website", "name": "EiDL interaktiv",
                 "url": f"{ORIGIN}/"},
    "mainEntity": {"@type": "Person", "@id": f"{ORIGIN}/ueber/#autor", "name": _anbieter,
                   "url": f"{ORIGIN}/ueber/", "sameAs": _kurs_json["anbieter_sameAs"]},
})
schreibe(DIST / "404.html", fehlerseite())

# Das Schema des Kurses. Die Werte stehen in `deploy/kurs.json` und nicht hier: die
# Huelle `/eidl/` traegt seit dem 19.11.2026 dasselbe Schema, und `frontend/vite.config.js` baut es
# aus derselben Datei (SEO-Durchgang, Befund 2 -- das Schema lag auf der Startseite, waehrend die
# Adresse, die der Kurs *ist*, keines trug). Zwei Knoten mit demselben `@id` sind fuer ein Schema
# EIN Ding, von zwei Seiten genannt; zwei Kopien dieser Werte in zwei Sprachen waeren dagegen eine
# Luege in Wartestellung (Playbook §3.11).
#
# `url` ist `/eidl/` und nicht `/`: dort liegt der Kurs. Die Startseite nennt ihn, sie ist er
# nicht. `hasCourseInstance` traegt nur, was wirklich gilt (online, auf Deutsch, frei); einen
# Arbeitsaufwand erfinden wir nicht, auch wenn Google ihn fuer das Rich Result gern haette.
# `hasPart` -- die zwoelf Kapitel -- steht nur in der Huelle: dort sind die Adressen zu Hause.
KURS = json.loads((HERE / "kurs.json").read_text(encoding="utf-8"))
SCHEMA_KURS = {
    "@context": "https://schema.org",
    "@type": "Course",
    "@id": f"{ORIGIN}/eidl/#kurs",
    "name": KURS["name"],
    "description": KURS["beschreibung"],
    "url": f"{ORIGIN}/eidl/",
    "inLanguage": "de",
    "isAccessibleForFree": True,
    "teaches": KURS["lehrt"],
    "license": KURS["lizenz"],
    # Mit `@id` und Adresse (erstes SEO-Audit, Befund 14): dieselbe Person nennen die Kapitel als
    # `creator` und die Website als `publisher`. Die Adresse ist die Ueber-Seite, dort steht sie.
    "provider": {"@type": "Person", "@id": f"{ORIGIN}/ueber/#autor", "name": KURS["anbieter"],
                 "url": f"{ORIGIN}/ueber/", "sameAs": KURS["anbieter_sameAs"]},
    # Urheber wie an jedem Kapitel (27.11.2026, zweites SEO-Audit).
    "creator": {"@id": f"{ORIGIN}/ueber/#autor"},
    **({"dateModified": STAND["/eidl/"]} if STAND["/eidl/"] else {}),
    "hasCourseInstance": {
        "@type": "CourseInstance",
        "courseMode": "online",
        "inLanguage": "de",
        "isAccessibleForFree": True,
    },
}

# Die Sitemap steht immer im Baum, auch in der Vorschau -- sie ist eine Aussage ueber die Adressen
# und nicht ueber die Freigabe. In `robots.txt` genannt wird sie dagegen erst, wenn die Seite
# oeffentlich ist: solange alles gesperrt ist, waere der Verweis ein Widerspruch in derselben Datei.
# Die zwölf Buchkapitel kommen dazu, und zwar ABGELEITET und nicht in `navigation.json`
# aufgezählt (SEO-Durchgang 19.11.2026, Befund 1). `navigation.json` ist die Liste der Adressen,
# die jemand entschieden hat; die Kapitel ändern sich mit dem Korpus, und eine Liste von zwölf
# Namen an zweiter Stelle wäre eine Lüge in Wartestellung.
#
# Warum überhaupt: `/eidl/#EiDL_1_Tensoren` ist für eine Suchmaschine **dieselbe** Adresse wie
# `/eidl/` -- ein Fragment ist kein Teil der Adresse. Seit dem Vorrendern (Verschlankung Stufe 3,
# Punkt 4, 19.11.2026) hat jedes Kapitel einen eigenen PFAD, `/eidl/kapitel/<slug>/`, mit einer
# statischen Seite darunter, die den ganzen Text trägt. Vorher war es `/eidl/?page=<slug>` --
# einer Abfrage kann ein statischer Server keine eigene Datei geben. Gefunden werden die Pfade
# auf zwei Wegen: über diese Sitemap und über die Links, die die Hülle und jede Kapitelseite für
# Leser ohne JavaScript tragen (`frontend/vorrendern.mjs`).
#
# Die Form steht hier in `kapitel_adresse` und in `frontend/src/kapiteladresse.js` (Browser und
# Bauen); `eidl/e2e/vorgerendert.js` hält beide aneinander.
#
# Die erste Seite des Buchs steht nicht dabei: sie ist unter `/eidl/` zu haben, und das steht
# schon in `navigation.json`. Zwei Adressen für denselben Inhalt wären genau der Fehler, der
# hier behoben wird.
buch_index = json.loads(
    (HERE.parent / "frontend/src/book/buch_index.json.load_by_url").read_text(encoding="utf-8"))
kapitel = [s for s in buch_index["pageSlugsList"][1:]]


def kapitel_adresse(slug):
    """Die erste Seite ist unter `/eidl/` zu haben; zwei Adressen fuer denselben Inhalt waeren
    genau der Fehler, den der SEO-Durchgang an der Sitemap behoben hat. Jede andere hat ihren
    Pfad (`frontend/src/kapiteladresse.js`)."""
    return f"{ORIGIN}/eidl/" if slug == buch_index["pageSlugsList"][0] \
        else f"{ORIGIN}/eidl/kapitel/{urllib.parse.quote(slug)}/"

if not kapitel:
    raise SystemExit("site_texte.py: der Buchindex nennt keine Kapitel -- erst "
                     "`scripts/generate_static_files.py` laufen lassen.")
# `<lastmod>` seit dem 23.11.2026 (erstes SEO-Audit, Befund 11), aus `STAND` oben.
def _lastmod(datum):
    return f"<lastmod>{datum}</lastmod>" if datum else ""


adressen = "".join(f"  <url><loc>{ORIGIN}{pfad}</loc>{_lastmod(STAND.get(pfad))}</url>\n" for pfad in SITEMAP)
adressen += "".join(
    f"  <url><loc>{html.escape(kapitel_adresse(slug), quote=True)}</loc>{_lastmod(STAND_KAPITEL.get(slug))}</url>\n"
    for slug in kapitel)
schreibe(DIST / "sitemap.xml",
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    f"{adressen}</urlset>\n")

# Die IndexNow-Kennung als Datei unter ihrem eigenen Namen (erstes SEO-Audit, Befund 22). Sie ist
# oeffentlich gedacht; gemeldet wird erst mit `deploy/indexnow.py --senden` nach der Freigabe.
if env.get("INDEXNOW_KEY"):
    assert re.fullmatch(r"[0-9a-f]{32}", env["INDEXNOW_KEY"]), "INDEXNOW_KEY: 32 Hexziffern erwartet"
    schreibe(DIST / f"{env['INDEXNOW_KEY']}.txt", env["INDEXNOW_KEY"] + "\n")

schreibe(DIST / "robots.txt",
    "User-agent: *\nDisallow: /\n" if staging
    # Content-Signal (27.11.2026): alle duerfen, auch zum Training.
    # Die Zeile sagt es Crawlern, die sie lesen (contentsignals.org). Nur nach der
    # Freigabe: in der Vorschau sperrt `Disallow: /` ohnehin alles.
    else f"User-agent: *\nContent-Signal: search=yes, ai-input=yes, ai-train=yes\nAllow: /\n\n"
         f"Sitemap: {ORIGIN}/sitemap.xml\n")

# ---------------------------------------------------------------------------------------------
# llms.txt (SEO-Durchgang 19.11.2026, Befund 4): die Karte dieses Angebots in Markdown, ohne
# JavaScript lesbar. Aufbau nach llmstxt.org: H1 mit dem Namen (das einzige Pflichtstueck), ein
# `>`-Satz als Zusammenfassung, Prosa, dann H2-Abschnitte mit `[Name](Adresse)`-Listen.
#
# WARUM SIE HIER WIRKLICH ETWAS AENDERT, und das ist nicht die Mode: wer kein JavaScript
# ausfuehrt -- und das sind die meisten KI-Crawler -- sieht von den zwoelf Kapiteln **nichts**.
# Die Huelle `/eidl/` traegt 937 Zeichen, und die Aufgabentexte kommen erst nach dem Rendern,
# davon zwoelf von dreizehn Schritten zudem mit `display: none` (der sichtbare Schritt ist der,
# an dem man gerade ist). Diese Datei ist der statische Weg zu derselben Aussage: zwoelf
# Kapitel, alle Aufgaben, jede mit Namen. Seit dem Vorrendern (Stufe 3, Punkt 4, ebenfalls
# 19.11.2026) stehen die Aufgabentexte selbst auf statischen Kapitelseiten; diese Datei ist
# seither die Karte dorthin und nicht mehr der einzige Weg zum Inhalt.
#
# Sie wird IMMER geschrieben, auch in der Vorschau, genau wie die Sitemap: sie ist eine Aussage
# ueber den Inhalt und keine ueber die Freigabe. Wer hereindarf, sagt `robots.txt`, und solange
# dort `Disallow: /` steht, ist diese Datei eine Karte hinter einer verschlossenen Tuer. Dass
# die Tuer zu ist, steht in der Vorschau auch in der Datei: sie soll nicht mehr behaupten als
# die Seiten daneben.
#
# Was hier NICHT entsteht, und zwar mit Absicht: `/.well-known/ai-catalog.json`. Die ARD-Datei
# listet agentenfaehige Ressourcen auf -- MCP-Serverkarten, Agent Cards, Agent Skills. Dieses
# Angebot hat keine. Eine leere Datei an einer bekannten Adresse ist kein Befund weniger,
# sondern eine Behauptung, die bei der ersten Pruefung platzt.
# Die Titel der Aufgaben kommen aus den Seitendateien des Buchs und nicht aus `step_names` im
# Index: dort stehen die INTERNEN Namen (`aufgabe_0_1`, `final_text`). Die lesbaren Titel stehen
# im Aufgabentext, und `scripts/korpus_titel.py` liest sie -- dieselbe Funktion, aus der auch die
# Beschreibung je Kapitel entsteht.
TITEL = {}
SCHLUSS = {}   # die handgeschriebene Zeile je Kapitel (`final_text`), fuer die Startseite
# Nummer und Anker je Aufgabe, in derselben Reihenfolge wie TITEL (drittes SEO-Audit, 27.11.2026):
# llms.txt verlinkt jede Aufgabe auf `#aufgabe-X-Y` der Kapitelseite. Beides steht im `<h2>`, das
# `core/eidl_steps.py` schreibt; Kapitel „Vektoren“ traegt die Nummern 0.x.
NUMMERN = {}
for slug in buch_index["pageSlugsList"]:
    datei = HERE.parent / "frontend/src/book/seiten" / f"{slug}.json.load_by_url"
    seite_ = json.loads(datei.read_text(encoding="utf-8"))
    TITEL[slug] = aufgabentitel(seite_)
    NUMMERN[slug] = [_re.search(r'<h2 class="aufgabe-titel" id="(aufgabe-[0-9-]+)"><span class="aufgabe-nr">'
                                r'([0-9.]+)</span>', s["text"]).group(2, 1)
                     for s in seite_["steps"] if s["name"].startswith("aufgabe")]
    if len(NUMMERN[slug]) != len(TITEL[slug]):
        raise SystemExit(f"site_texte.py: {slug} hat {len(TITEL[slug])} Titel, aber {len(NUMMERN[slug])}"
                         " Nummern -- die Form des `<h2>` in `core/eidl_steps.py` hat sich geaendert.")
    SCHLUSS[slug] = next((" ".join(_re.sub(r"<[^>]+>", " ", s["text"]).split())
                          for s in seite_["steps"] if s["name"] == "final_text"), "")
aufgaben = sum(len(v) for v in TITEL.values())
if aufgaben < 100:
    raise SystemExit(f"site_texte.py: nur {aufgaben} Aufgabentitel im Korpus gefunden -- die Form "
                     "`<h2 class=\"aufgabe-titel\">` in `core/eidl_steps.py` hat sich geaendert, und "
                     "llms.txt waere eine Liste aus Nichts.")

# Die Startseite (23.11.2026, erstes SEO-Audit, Befund 7). Bis dahin 28 Woerter: Logo, ein Satz, ein
# Link -- keine Kapitel, keine Zahl, kein „kostenlos". Wer ueber eine Suche kommt, landet aber
# genau hier und muss entscheiden, ob es das Richtige ist. Jetzt sagt sie, was es gibt, wie eine
# Aufgabe ablaeuft und welche Kapitel es gibt; die Zahlen und die Zeile je Kapitel kommen aus dem
# Korpus und nicht von Hand. Hierher und nicht weiter oben, weil sie `TITEL` braucht. Sie siezt wie
# der Kurs (umgestellt am 27.11.2026): die Zeilen je Kapitel stammen aus ihm.
_kapitelliste = "".join(
    f'<li><a href="{html.escape(kapitel_adresse(slug), quote=True)}">'
    f'{html.escape(buch_index["pages"][slug]["title"])}</a> ({len(TITEL[slug])} Aufgaben)'
    + (f": {html.escape(SCHLUSS[slug])}" if SCHLUSS[slug] else "") + "</li>"
    for slug in kapitel)
schreibe(DIST / "index.html", seite("Start", f"""
<h1><img src="/eidl/eidl-code-logo.svg" alt="">EiDL interaktiv: PyTorch-Übungen zu Deep Learning</h1>
<p>PyTorch-Übungen zur Vorlesung <em>Einführung in Deep Learning</em>, direkt im Browser: ohne Installation
und ohne Konto. Ihr Code und Ihr Fortschritt bleiben auf Ihrem Gerät.</p>
<p>{aufgaben} Aufgaben in {len(kapitel)} Kapiteln · kostenlos · Aufgaben unter CC BY-SA 4.0</p>
<p><a class="los" href="/eidl/"><strong>Mit der Einführung starten →</strong></a></p>
<h2>So läuft eine Aufgabe ab</h2>
<ol>
<li>Jede Aufgabe stellt eine Frage. Im Editor steht schon Code dazu, und die Eingabedaten liegen meist als Tensoren bereit.</li>
<li>Sie ergänzen, wo noch <code>...</code> steht, und führen den Code aus.</li>
<li>Eine automatische Prüfung sagt, was noch nicht stimmt. Kommen Sie nicht weiter, gibt es Hinweise und zuletzt die Lösung.</li>
<li>Nach dem Bestehen erscheint die Auflösung, mit einem Verweis ins Skript.</li>
</ol>
<h2>Kapitel</h2>
<ol class="kapitel" start="0">{_kapitelliste}</ol>
<p>Sobald Sie zum ersten Mal in den Editor klicken, lädt die Seite einmal rund 40 MB: Python und PyTorch als WebAssembly. Danach
kommt alles aus dem Zwischenspeicher des Browsers.</p>
<p>Woher die Aufgaben kommen, womit hier gerechnet wird und was Lehrende wissen sollten, steht unter
<a href="/ueber/">Über</a>.</p>
""", "/", schema={
    # Die Startseite traegt den Kurs und die Website als Ganzes (erstes SEO-Audit, Befund 14).
    "@context": "https://schema.org",
    "@graph": [
        {"@type": "WebSite", "@id": f"{ORIGIN}/#website", "url": f"{ORIGIN}/", "name": KURS["name"],
         "inLanguage": "de", "publisher": {"@id": f"{ORIGIN}/ueber/#autor"}},
        {k: v for k, v in SCHEMA_KURS.items() if k != "@context"},
    ],
}))


# Die Laufzeit, aus dem, was wirklich ausgeliefert wird: `scripts/eidl_build.sh` hat Pyodide und das
# torch-Wheel schon nach dist/ gelegt, bevor diese Datei laeuft. Fehlt etwas (Aufruf von Hand gegen
# ein unvollstaendiges dist/), faellt die Zeile weg, statt eine Fassung zu behaupten.
_pyo = DIST / "eidl/pyodide"
try:
    _lock = json.loads((_pyo / "pyodide-lock.json").read_text(encoding="utf-8"))["info"]
    _pyodide = json.loads((_pyo / "package.json").read_text(encoding="utf-8"))["version"]
    _torch = next(_pyo.glob("torch-*.whl")).name.split("-")[1].split("+")[0]
    LAUFZEIT = f"Python {_lock['python']} in Pyodide {_pyodide}, PyTorch {_torch}"
except (OSError, KeyError, StopIteration):
    LAUFZEIT = None
    print("site_texte.py: WARNUNG -- keine Pyodide-Fassung in dist/, llms.txt ohne Laufzeitzeile")

# Drittes SEO-Audit (27.11.2026, GEO): bis dahin ohne Autor, ohne Aufgabenformat, ohne Laufzeit,
# die Aufgaben ohne Nummer und Anker, und „Willkommen“ stand als zwoelftes Kapitel in der Liste.
_willkommen = buch_index["pageSlugsList"][0]
_ueber = f"{ORIGIN}/ueber/"
zeilen = [f"# {KURS['name']}", "", f"> {KURS['beschreibung']}", "",
          f"Die Aufgaben gehören zur Vorlesung „Einführung in Deep Learning“ und stammen von",
          f"{KURS['anbieter']} ([Über]({_ueber})). Der Python-Code läuft vollständig im Browser:",
          "kein Konto, keine Installation, kein Server, der Code oder Lösungen sieht.",
          f"{aufgaben} Aufgaben in {len(kapitel)} Kapiteln, kostenlos. "
          f"Lizenz der Aufgaben: CC BY-SA 4.0 ({KURS['lizenz']})", ""]
if staging:
    zeilen += ["Vorschau: dieses Angebot ist noch nicht öffentlich angekündigt, und `robots.txt`",
               "sperrt es für alle. Diese Datei sagt, was darin steht – nicht, dass es frei ist.",
               ""]
zeilen += ["## So ist eine Aufgabe aufgebaut", "",
           "- Eine Frage, im Editor ein Gerüst aus Code; wo `...` steht, fehlt etwas.",
           "- Eine automatische Prüfung rechnet das Ergebnis nach und sagt, was noch nicht stimmt.",
           "- Hinweise der Reihe nach, zuletzt die Lösung.",
           "- Nach dem Bestehen eine Auflösung mit einem Verweis ins Vorlesungsskript.",
           "",
           "## Laufzeit", ""]
if LAUFZEIT:
    zeilen.append(f"- {LAUFZEIT} (WebAssembly, ein Prozessorkern, ohne `torch.cuda` und `torch.compile`).")
zeilen += ["- Beim ersten Klick in den Editor lädt die Seite einmal rund 40 MB, danach kommt alles aus dem",
           "  Zwischenspeicher des Browsers. Fortschritt und Code bleiben auf dem Gerät.",
           "",
           "## Einstieg", "",
           f"- [{buch_index['pages'][_willkommen]['title']}]({kapitel_adresse(_willkommen)}): "
           f"{buch_index['pages'][_willkommen]['beschreibung']}",
           "", "## Kapitel", ""]
for slug in kapitel:
    s_ = buch_index["pages"][slug]
    nr = NUMMERN[slug][0][0].split(".")[0] + " " if NUMMERN[slug] else ""
    zeilen.append(f"- [{nr}{s_['title']}]({kapitel_adresse(slug)}): {s_['beschreibung']}")
zeilen += ["", "## Aufgaben je Kapitel", "",
           "Die Aufgabentexte stehen vollständig auf den Kapitelseiten, auch ohne JavaScript",
           "lesbar; in der Anwendung werden sie Schritt für Schritt freigegeben. Jeder Link führt",
           "zum Text der Aufgabe auf ihrer Kapitelseite.", ""]
for slug in kapitel:
    if not TITEL[slug]:
        continue
    nr = NUMMERN[slug][0][0].split(".")[0]
    zeilen += [f"### {nr} {buch_index['pages'][slug]['title']}", ""]
    zeilen += [f"- [{n} {titel}]({kapitel_adresse(slug)}#{anker})"
               for titel, (n, anker) in zip(TITEL[slug], NUMMERN[slug])]
    zeilen.append("")
zeilen += ["## Optional", ""]
for s_ in NAVIGATION["seiten"]:
    if s_["pfad"].startswith("/eidl/") or s_["pfad"] == "/":
        continue   # die Übungen stehen oben, und die Startseite ist diese Datei selbst
    if s_["pfad"].endswith("/") and not s_["sitemap"]:
        continue   # Impressum und Datenschutz: in keinem Index, also auch nicht hier
    zeilen.append(f"- [{s_['titel']}]({ORIGIN}{s_['pfad']})"
                  + (f": {s_['beschreibung']}" if s_["beschreibung"] else ""))
if NAVIGATION.get("skript"):
    zeilen.append(f"- [{NAVIGATION['skript_titel']}]({NAVIGATION['skript']}): die Vorlesung,"
                  " zu der diese Aufgaben gehören (fremde Seite)")
schreibe(DIST / "llms.txt", "\n".join(zeilen) + "\n")
ohne_skript = "" if NAVIGATION.get("skript") else \
    " -- OHNE Skript-Link (navigation.json: \"skript\": null)"
print(f"site_texte.py: Impressum, Datenschutz, Ueber, Startseite, robots.txt, sitemap.xml"
      f" ({len(SITEMAP)} + {len(kapitel)} Adressen), llms.txt"
      f" ({len(kapitel)} Kapitel, {aufgaben} Aufgaben), Fusszeile mit"
      f" {sum(1 for s in NAVIGATION['seiten'] if s['fuss'])} Eintraegen"
      f" nach {DIST} (STAGING={int(staging)}){ohne_skript}")
