#!/usr/bin/env python3
"""Bricht den Build ab, wenn Firebase nicht abgeschaltet ist.

Hintergrund (Sicherheitsaudit 13.11.2026, Befund „Firebase-Rueckfall"): ein Build ohne
REACT_APP_DISABLE_FIREBASE meldet Studierende anonym beim Upstream-Projekt futurecoder.io an und
schreibt ihren Fortschritt dorthin. Die Datenschutzerklaerung sagt das Gegenteil. Eine Zusage, die
an einer Zeile in einer .env-Datei haengt, die niemand prueft, haengt an nichts.

Diese Pruefung sichert vor allem die *Eingabe* des Builds: ob Firebase laeuft, entscheidet sich
zur Laufzeit, und die Laufzeit misst `eidl/e2e/kein_firebase.js` im Browser.

Seit dem 16.11.2026 (Abhängigkeitsabbau, Stufe C, Schritt 4) kommt eine zweite Zusage dazu, und
die *ist* am Bundle zu pruefen: das SDK liegt nicht mehr darin. Bis dahin lag es so oder so darin
(gemessen am 14.11.2026 -- `signInAnonymously`, `initializeApp`, `identitytoolkit` standen auch im
ausgelieferten Bundle, weil die Importe statisch sind und kein Toter-Code-Entferner sie wegnimmt).
Jetzt leitet `vite.config.js` die Namen `firebase/app`, `firebase/auth` und
`react-firebaseui/StyledFirebaseAuth` auf `src/firebase_aus.js` bzw. `src/firebaseui_aus.jsx` um,
solange REACT_APP_DISABLE_FIREBASE gesetzt ist. Das verschiebt ein Risiko: fehlt im Ersatz ein
Name, den der Quelltext benutzt, faellt das beim Buendeln niemandem auf, sondern erst zur
Laufzeit. Deshalb wird beides geprueft -- die Namen vorher, das Bundle hinterher.

    python3 scripts/pruefe_firebase.py                    # nur die Eingabe und die Namen
    python3 scripts/pruefe_firebase.py frontend/eidl    # zusaetzlich das gebaute Bundle

Geprueft wird ausserdem, dass kein Workflow im Repo an dieser Pruefung vorbei baut (15.11.2026):
der Upstream-CI tat genau das.

Seit dem 17.11.2026 (Abhängigkeitsabbau §N) kommt eine dritte Zusage dazu: im ausgelieferten
JavaScript steht keine *Kennung* eines fremden Firebase-Projekts mehr. Die 29 Werte aus
`languages.js` und die Staging-Konfiguration aus `book/store.js` waren ohne SDK untaetig, aber
ausgeliefert -- acht Web-API-Schluessel, sieben Analytics-Kennungen, 16 Nennungen fremder Hosts.
Geprueft wird das am Bundle **und an `main.<hash>.js.map`**: die Quelltextkarte wird mit
ausgeliefert und enthaelt den Originalquelltext samt Kommentaren, eine Kennung in einem Kommentar
waere also weiterhin eine ausgelieferte Kennung.

Die Umgebung wird so aufgeloest, wie Create React App es tut (react-scripts/config/env.js):
Dateien in fester Rangfolge, und eine bereits gesetzte Shell-Variable schlaegt sie alle. Deshalb
genuegt ein Blick in .env.production nicht -- `REACT_APP_DISABLE_FIREBASE= scripts/eidl_build.sh`
schaltet Firebase wieder ein, ohne eine Datei anzufassen.

Rueckgabe 0 wenn alles stimmt, 1 mit Begruendung wenn nicht.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
FRONTEND = HIER / "frontend"
QUELLE = FRONTEND / "src"
WORKFLOWS = HIER / ".github" / "workflows"
BAUPLAN = FRONTEND / "vite.config.js"   # bis zum 17.11.2026: craco.config.js (Stufe B)
ERSATZ = QUELLE / "firebase_aus.js"
ERSATZ_UI = QUELLE / "firebaseui_aus.jsx"
LOGIN = QUELLE / "components" / "HeaderLoginInfo.jsx"

# Die drei Namen, die craco umleiten muss, und das Ersatzmodul, auf das jeder zeigen muss.
UMLEITUNGEN = (
    ("firebase/app", "firebase_aus"),
    ("firebase/auth", "firebase_aus"),
    ("react-firebaseui/StyledFirebaseAuth", "firebaseui_aus"),
)

# `firebase.<name>` und `firebase.<name>.<name>` im Quelltext. Die zweite Form trifft nur, wo kein
# Aufruf dazwischensteht: `firebase.auth.EmailAuthProvider` ja, `firebase.auth().currentUser` nicht.
BENUTZT1 = re.compile(r"\bfirebase\.([A-Za-z_$][\w$]*)")
BENUTZT2 = re.compile(r"\bfirebase\.([A-Za-z_$][\w$]*)\.([A-Za-z_$][\w$]*)")

# Die Zeile, an der die Umleitung haengt. Keine Variante mit && oder || -- wer die Bedingung
# erweitert, soll hier vorbeikommen und nachdenken.
BEDINGUNG = re.compile(r"\s*if\s*\(\s*umgebung\.REACT_APP_DISABLE_FIREBASE\s*\)\s*\{")

# Kennungen fremder Firebase-Projekte (17.11.2026, §N). Jedes Muster ist am Bundle vom 16.11.2026
# gezaehlt -- die Zahl in der Klammer sagt, wie oft es dort stand, bevor die Werte aus
# `languages.js` und `book/store.js` verschwunden sind. Ein Muster, das nie etwas getroffen hat,
# prueft nichts; ein Muster mit einer Zahl davor hat eine Gegenprobe.
KENNUNGEN = (
    (re.compile(r"AIzaSy[0-9A-Za-z_-]{30,}"), "einen Firebase-Web-API-Schluessel", 8),
    (re.compile(r"\bG-[A-Z0-9]{10}\b"), "eine Google-Analytics-Messkennung", 7),
    (re.compile(r"\b\d{9,}:web:[0-9a-f]+"), "eine Firebase-App-Kennung", 8),
    (re.compile(r"[\w-]+\.firebaseapp\.com"), "eine fremde Auth-Domain (firebaseapp.com)", 8),
    (re.compile(r"[\w.-]+\.firebaseio\.com"), "eine fremde Datenbank (firebaseio.com)", 3),
    (re.compile(r"[\w.-]+\.firebasedatabase\.app"), "eine fremde Datenbank (firebasedatabase.app)", 5),
    (re.compile(r"[\w-]+\.firebasestorage\.app"), "einen fremden Speicher (firebasestorage.app)", 1),
    (re.compile(r"[\w-]+\.appspot\.com"), "einen fremden Speicher (appspot.com)", 7),
    # Die Projektnamen selbst, nachgetragen am Abend des 17.11.2026. Sie fehlten in dieser Liste,
    # und die acht Muster darueber konnten sie darum nicht sehen: im Bundle vom 16.11.2026 stand
    # jeder von beiden viermal (als `projectId` und in `databaseURL`), und nach der Loeschung der
    # Konfigurationen blieb einer in einem *Kommentar* stehen, den die Quelltextkarte mitliefert.
    # Allgemein ist daran nur die Lehre, nicht das Muster: eine Firebase-Konfiguration verraet
    # sich immer schon ueber ihre Hosts (darueber), ein nackter Projektname nur in Prosa. Hier
    # stehen daher die zwei Namen, die dieser Fork geerbt hat, und nicht der Versuch, jeden
    # moeglichen Projektnamen zu treffen. `futurecoder.io` (mit Punkt) ist *nicht* gemeint: das
    # ist die oeffentliche Seite des Upstreams, auf die languages.js verlinken darf.
    (re.compile(r"futurecoder-io\b"), "den Namen des Upstream-Projekts", 4),
    (re.compile(r"futurecoder-staging\b"), "den Namen des Upstream-Staging-Projekts", 4),
)

# Die Auslieferung des Upstreams nach Firebase Hosting. Das sind keine untaetigen Daten, sondern
# ein geladener Auslieferungsweg in ein fremdes Projekt -- und der Reihe nach immer schaerfer:
# `.firebaserc` nennt das Vorgabeprojekt, `firebase.json` den Ausgabebaum, und
# `scripts/deploy.sh` nennt `futurecoder-io` selbst, braucht die beiden Dateien also gar nicht.
# Alle vier am 17.11.2026 geloescht (§N); bei einer Zusammenfuehrung mit dem Upstream kommen sie
# zurueck. Ausgeliefert wird mit dem Server-Repo (Ansible) nach code.konradvoelkel.com.
HOSTING_DATEIEN = {
    ".firebaserc": "darin steht `futurecoder-io` als Vorgabeprojekt",
    "firebase.json": "darin steht `\"public\": \"dist\"`, also unser Ausgabebaum als Inhalt",
    "scripts/deploy.sh": ("darin steht `firebase --project futurecoder-io deploy --only hosting` "
                          "und danach `git push origin HEAD --tags`"),
    "scripts/deploy_preview.sh": ("darin steht `firebase --project futurecoder-io "
                                  "hosting:channel:deploy`"),
}

# Welche Paketpfade im Bundle nichts zu suchen haben. `google-closure-library` haengt an
# `firebaseui`, das an `react-firebaseui` haengt -- 67 Module und 1142 kB, der groesste
# Einzelposten im Bundle vom 16.11.2026.
PAKETE = ("@firebase/", "firebase/", "firebaseui/", "react-firebaseui/",
          "google-closure-library/", "material-design-lite/", "dialog-polyfill/")

# Zeichenketten, die im Bundle *mit* Firebase stehen und in keinem ohne -- je eine pro Stueck, das
# dieser Schritt herausgenommen hat. Jede Zahl unten ist am 16.11.2026 an beiden Bundles gezaehlt
# (`main.595eb062.js` mit SDK, `main.040c3922.js` ohne); eine Spur, die nicht in beiden geprueft
# ist, ist geraten. Nicht aufgenommen: `initializeApp` (8 -> 1) und `EmailAuthProvider` (24 -> 1),
# die stehen auch im Ersatzmodul.
#
# Hier stand bis zum 17.11.2026 der Satz, `firebaseapp.com`, `firebaseio.com`, `apiKey` und
# `measurementId` seien als *Daten* in `frontend/src/languages.js` im Bundle und blieben dort
# auch ohne SDK. Das war richtig beschrieben und falsch geschlossen: eine Begruendung, warum eine
# Kennung im Bundle stehen *darf*, ist keine Pruefung, und bei einer Zusage, die von Kennungen
# handelt, ist sie die Luecke. Seit §N sind die Daten weg, und KENNUNGEN oben prueft das.
SPUREN = (
    "identitytoolkit",         # 14 -> 0   Auth-REST-Schnittstelle
    "securetoken",             #  6 -> 0   Token-Erneuerung
    "signInAnonymously",       #  2 -> 0   der Aufruf, um den der ganze Befund ging
    "firebaseLocalStorageDb",  #  2 -> 0   die IndexedDB der Auth-Persistenz
    "@firebase/",              # 14 -> 0   die Komponentennamen des SDK-Kerns
    "FirebaseError",           #  1 -> 0   die Fehlerklasse des SDK
    "firebaseui",              # 1037 -> 0 die Anmeldeflaeche
    "mdl-button",              # 106 -> 0  material-design-lite, hinter firebaseui
    "closure_uid",             #  2 -> 0   google-closure-library, hinter firebaseui
)

# Was in einer Workflow-Datei dieses Repos nichts zu suchen hat. Der Upstream-CI
# (.github/workflows/workflow.yml) hat genau das getan: mit REACT_APP_FIREBASE_STAGING=1 und
# REACT_APP_USE_FIREBASE_EMULATORS=1 gebaut und anschliessend ein Preview nach Firebase Hosting
# deployt -- am 15.11.2026 geloescht.
WORKFLOW_VERDAECHTIG = (
    "REACT_APP_FIREBASE_STAGING",
    "REACT_APP_USE_FIREBASE_EMULATORS",
    "FirebaseExtended/action-hosting-deploy",
    "FIREBASE_TOKEN",
)

# Rangfolge von Create React App bei NODE_ENV=production; die erste Datei, die eine Variable nennt,
# gewinnt unter den Dateien. dotenv ueberschreibt nie eine schon gesetzte Variable, also steht die
# Shell ueber allen.
DATEIEN = (".env.production.local", ".env.local", ".env.production", ".env")


def lies_env_datei(pfad: Path) -> dict[str, str]:
    """Genau so viel dotenv, wie diese Dateien brauchen: KEY=VALUE, # als Kommentar."""
    werte: dict[str, str] = {}
    if not pfad.is_file():
        return werte
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        zeile = zeile.strip()
        if not zeile or zeile.startswith("#") or "=" not in zeile:
            continue
        name, _, wert = zeile.partition("=")
        name = name.strip()
        wert = wert.strip()
        if len(wert) >= 2 and wert[0] == wert[-1] and wert[0] in "\"'":
            wert = wert[1:-1]
        werte.setdefault(name, wert)
    return werte


def effektiv(name: str, umgebung: dict[str, str] | None = None) -> tuple[str | None, str]:
    """Der Wert, den `npm run build` sehen wird, und woher er kommt."""
    umgebung = os.environ if umgebung is None else umgebung
    if name in umgebung:
        return umgebung[name], "Shell"
    for datei in DATEIEN:
        werte = lies_env_datei(FRONTEND / datei)
        if name in werte:
            return werte[name], f"frontend/{datei}"
    return None, "nirgends"


def code_zeilen(pfad: Path) -> list[str]:
    """Zeilen ohne Kommentarzeilen. Die Sentry-Pruefung ist genau daran zweimal durchgefallen:
    der gesuchte Name stand im Kommentar und im Text eines console.log, und beides hielt eine
    Zusage aufrecht, nachdem die Umleitung geloescht war (16.11.2026)."""
    return [z for z in pfad.read_text(encoding="utf-8").splitlines()
            if not z.lstrip().startswith("//")]


def namen_im_ersatz() -> set[str]:
    """Welche Namen stellt firebase_aus.js bereit? Die Schluessel des Standardexports plus die
    Eigenschaften, die daneben zugewiesen werden (`auth.EmailAuthProvider = ...`)."""
    text = ERSATZ.read_text(encoding="utf-8")
    namen: set[str] = set()
    block = re.search(r"const firebase = \{(.*?)\n\};", text, re.DOTALL)
    if block:
        for zeile in block.group(1).splitlines():
            treffer = re.match(r"\s*([A-Za-z_$][\w$]*)\s*[,:]", zeile)
            if treffer:
                namen.add(treffer.group(1))
    for erst, zweit in re.findall(r"^([A-Za-z_$][\w$]*)\.([A-Za-z_$][\w$]*)\s*=", text, re.M):
        namen.add(f"{erst}.{zweit}")
    return namen


def namen_im_quelltext() -> dict[str, set[str]]:
    """Welche `firebase.<name>` benutzt welche Datei? Das Ersatzmodul selbst zaehlt nicht mit."""
    treffer: dict[str, set[str]] = {}
    for datei in sorted(QUELLE.rglob("*.js")) + sorted(QUELLE.rglob("*.jsx")):
        if datei in (ERSATZ, ERSATZ_UI):
            continue
        roh = datei.read_text(encoding="utf-8")
        if "firebase/app" not in roh and "firebase/auth" not in roh:
            continue
        # Nur Code, nicht die Kommentare. Dieselbe Falle wie bei der Sentry-Pruefung, nur in die
        # andere Richtung: hier *verlangte* die Pruefung vier Namen, die ausschliesslich in
        # Kommentaren stehen -- `// firebase.database().useEmulator(...)` in book/store.js und die
        # drei abgeschalteten Anmeldewege (Google, Facebook, Github) in HeaderLoginInfo.jsx. Wer
        # sie auskommentiert, benutzt sie nicht; wer die Kommentarzeichen entfernt, schon, und
        # dann faellt diese Pruefung zu Recht aus.
        text = "\n".join(code_zeilen(datei))
        namen = set(BENUTZT1.findall(text))
        namen |= {f"{a}.{b}" for a, b in BENUTZT2.findall(text)}
        if namen:
            treffer[str(datei.relative_to(HIER))] = namen
    return treffer


def kuerze(wert: str) -> str:
    """Genug, um den Wert zu erkennen, nicht genug, um ihn aus dem Fehlertext abzuschreiben."""
    return wert if len(wert) <= 14 else wert[:12] + "..."


def kennungen_in(text: str) -> list[str]:
    """Welche Kennungsmuster in diesem Text treffen, je Muster ein Satz mit Anzahl und Beispiel."""
    gefunden: list[str] = []
    for muster, was, historisch in KENNUNGEN:
        treffer = muster.findall(text)
        if treffer:
            gefunden.append(f"{was}: {len(treffer)}mal, z.B. `{kuerze(treffer[0])}` "
                            f"(Gegenprobe: dieses Muster stand {historisch}mal im Bundle vom "
                            f"16.11.2026)")
    return gefunden


def befunde_kennungen_quelltext() -> list[str]:
    """Keine Kennung eines fremden Firebase-Projekts im Quelltext des Frontends.

    Gesucht wird in den Code-Zeilen, nicht in den Kommentaren -- `languages.js` *erklaert* in
    einem Kommentar, was dort nicht mehr steht, und das soll es duerfen. Dass ein Kommentar keine
    Kennung enthaelt, prueft die Quelltextkarte im fertigen Bundle: sie wird ausgeliefert und
    enthaelt den Originalquelltext.
    """
    schlimm: list[str] = []
    for datei in sorted(QUELLE.rglob("*.js")) + sorted(QUELLE.rglob("*.jsx")):
        text = "\n".join(code_zeilen(datei))
        for satz in kennungen_in(text):
            schlimm.append(
                f"{datei.relative_to(HIER)} enthaelt {satz}. Das ist die Kennung eines fremden "
                f"Firebase-Projekts; sie wird mit dem Bundle ausgeliefert, auch wenn kein SDK sie "
                f"benutzt (§N, 17.11.2026). Dieser Fork hat kein Firebase-Projekt.")
    return schlimm


def befunde_hosting() -> list[str]:
    """Die Hosting-Konfiguration des Upstreams darf nicht im Repo liegen."""
    schlimm: list[str] = []
    for name, warum in HOSTING_DATEIEN.items():
        if (HIER / name).exists():
            schlimm.append(
                f"{name} liegt wieder im Repo ({warum}). Das ist die Auslieferung des "
                f"Upstreams nach Firebase Hosting: sie wuerde unsere Seite in dessen Projekt "
                f"schieben. Am 17.11.2026 geloescht (§N); bei einer Zusammenfuehrung mit dem "
                f"Upstream kommt die Datei zurueck. Ausgeliefert wird mit dem Server-Repo "
                f"(Ansible) nach code.konradvoelkel.com, nicht mit firebase.")
    return schlimm


def befunde_umleitung() -> list[str]:
    """Die Umleitung auf das Ersatzmodul: steht sie da, ist sie an die Variable gebunden, und
    deckt das Ersatzmodul jeden Namen ab, den der Quelltext benutzt?"""
    schlimm: list[str] = []
    for pfad in (ERSATZ, ERSATZ_UI):
        if not pfad.is_file():
            schlimm.append(f"{pfad.relative_to(HIER)} fehlt, aber vite.config.js leitet darauf um.")
    if schlimm:
        return schlimm

    code = code_zeilen(BAUPLAN)
    for name, ziel in UMLEITUNGEN:
        # Vite schreibt die Umleitung als `{find: /^name$/, replacement: ... ziel}` -- eine Zeile
        # je Eintrag (seit 18.11.2026, Stufe B; vorher war es `"name": ... ziel` in craco).
        muster = re.compile(r"\s*\{\s*find:\s*/\^" + re.escape(name).replace("/", r"\\/")
                            + r"\$/.*" + ziel)
        if not any(muster.match(z) for z in code):
            schlimm.append(
                f"vite.config.js enthaelt keinen Alias-Eintrag, der `{name}` auf {ziel} umleitet; "
                f"dann liegt das echte Paket wieder im Bundle.")
    # Die Bedingung selbst, nicht irgendein Vorkommen des Namens. Diese Gegenprobe ist zuerst
    # durchgefallen (16.11.2026): `if (process.env.REACT_APP_DISABLE_FIREBASE)` durch `if (true)`
    # zu ersetzen hielt die Zusage aufrecht, weil der Name daneben im Text eines console.log
    # steht. Dieselbe Falle wie bei der Sentry-Pruefung, nur ein drittes Mal -- deshalb jetzt an
    # das `if` gebunden, und an die Reihenfolge: die Bedingung muss *vor* den Alias-Zeilen stehen.
    bedingung = [i for i, z in enumerate(code) if BEDINGUNG.match(z)]
    aliaszeile = next((i for i, z in enumerate(code)
                       if re.match(r"\s*\{\s*find:\s*/\^firebase\\/app\$/", z)), None)
    if not bedingung or (aliaszeile is not None and min(bedingung) > aliaszeile):
        schlimm.append(
            "vite.config.js bindet die Umleitung nicht mehr an eine Zeile der Form "
            "`if (umgebung.REACT_APP_DISABLE_FIREBASE) {` davor; dann gilt sie auch fuer einen "
            "Build *mit* Firebase, und die Anmeldung waere kaputt statt aus. Ein Vorkommen des "
            "Namens irgendwo in der Datei genuegt nicht -- er steht auch im Text eines console.log. "
            "`umgebung` und nicht `process.env`, weil Vite `.env.production` nicht in die Umgebung "
            "legt, sondern mit `loadEnv` liest (Shell schlaegt Datei, wie bei CRA).")

    vorhanden = namen_im_ersatz()
    benutzt = namen_im_quelltext()
    if not benutzt:
        schlimm.append(
            "kein einziges `firebase.<name>` im Quelltext gefunden -- diese Pruefung prueft dann "
            "nichts mehr, der Ausdruck dafuer ist kaputt.")
    for datei, namen in sorted(benutzt.items()):
        for name in sorted(namen - vorhanden):
            schlimm.append(
                f"{datei} benutzt `firebase.{name}`, aber {ERSATZ.relative_to(HIER)} stellt das "
                f"nicht bereit -- das waere zur Laufzeit ein TypeError, und zwar in einem Zweig, "
                f"den jemand fuer unerreichbar hielt.")

    # Der Riegel, auf dem die ganze Umleitung steht: `HeaderLoginInfo` rendert die Anmeldeflaeche
    # nur, wenn `disableLogin` falsch ist. Das Ersatzmodul wirft, wenn es doch gerendert wird --
    # ohne diesen Riegel ist die Seite also kaputt statt firebasefrei.
    if LOGIN.is_file():
        text = LOGIN.read_text(encoding="utf-8")
        if not re.search(r"if \(disableLogin\) \{\s*\n\s*return null;", text):
            schlimm.append(
                f"{LOGIN.relative_to(HIER)} bricht nicht mehr mit `if (disableLogin) return null;` "
                f"ab. Darauf steht die Umleitung: der Ersatz fuer StyledFirebaseAuth wirft, wenn "
                f"er gerendert wird.")
    return schlimm


def befunde_bundle(ausgabebaum: Path) -> list[str]:
    """Das fertige Bundle: kein Modul und keine Spur des SDK, und der Ersatz ist drin."""
    schlimm: list[str] = []
    js = sorted((ausgabebaum / "static" / "js").glob("main.*.js"))
    if not js:
        return [f"kein main.*.js in {ausgabebaum}/static/js -- nichts zu pruefen."]
    for datei in js:
        text = datei.read_text(encoding="utf-8", errors="replace")
        # Spuren im Code, nicht nur im Pfad. Der Pfad allein genuegt nicht: bei Sentry trugen 16
        # von 73 Modulen keinen Paketnamen im Pfad (16.11.2026). Jede Zeichenkette unten steht im
        # Bundle *mit* Firebase und in keinem ohne -- am selben Tag an beiden Bundles gemessen.
        # Die fremden Kennungen stehen nicht hier: sie sind keine Spur des SDK, sondern Daten,
        # und `befunde_kennungen_ausgabe` sucht sie in *jeder* ausgelieferten Textdatei. Bis zum
        # Abend des 17.11.2026 standen sie hier -- und damit nur in `main.*.js` und der Karte
        # daneben, waehrend `service-worker.js` ungelesen mitfuhr.
        for spur in SPUREN:
            if spur in text:
                schlimm.append(
                    f"{datei.name} enthaelt `{spur}` -- das steht im Firebase-SDK oder in "
                    f"firebaseui, nicht in unserem Ersatz. Liegt es wieder im Bundle?")
        karte = datei.with_suffix(".js.map")
        if not karte.is_file():
            schlimm.append(f"{karte.name} fehlt -- ohne Source Map ist nicht nachzusehen, welche "
                           f"Module im Bundle liegen.")
            continue
        karte_text = karte.read_text(encoding="utf-8")
        quellen = json.loads(karte_text).get("sources", [])
        if not any("firebase_aus" in q for q in quellen):
            schlimm.append(
                f"{datei.name} enthaelt das Ersatzmodul firebase_aus.js nicht -- dann hat die "
                f"Umleitung nicht gegriffen (oder niemand importiert mehr firebase/app, dann "
                f"gehoert diese Pruefung ueberarbeitet).")
        for teil in PAKETE:
            drin = [q for q in quellen if f"node_modules/{teil}" in q]
            if drin:
                schlimm.append(f"{datei.name} enthaelt {len(drin)} Module aus {teil} "
                               f"(z.B. {drin[0]}).")
    return schlimm


# Welche Dateien im Ausgabebaum Text sind. Der Rest (Tar, WASM, Wheels, zip, Bilder) wird nicht
# gelesen -- das Tar prueft pruefe_tar_*.py, und die Kennungen stehen in Text.
TEXTENDUNGEN = (".js", ".mjs", ".cjs", ".map", ".json", ".html", ".css", ".txt", ".webmanifest")


def befunde_kennungen_ausgabe(ausgabebaum: Path) -> list[str]:
    """Keine fremde Kennung in *irgendeiner* ausgelieferten Textdatei.

    Das ist der Nachtrag vom Abend des 17.11.2026, und er ist der eigentliche Befund des Tages:
    `befunde_bundle` liest `main.*.js` und die Karte daneben, also genau die zwei Dateien, in
    denen der Vormittag gesucht hatte. `service-worker.js` liegt im selben Ausgabebaum, wird
    mitausgeliefert -- und nannte den Vorschau-Host des Upstream-Hostings in einer Codezeile.
    Keine Pruefung hat das gesehen, weil keine Pruefung diese Datei gelesen hat. Eine Zusage ueber
    "das Bundle" ist keine Zusage ueber die Auslieferung; also wird hier der ganze Baum gelesen.

    Mitgelesen werden ausdruecklich die Quelltextkarten: sie werden ausgeliefert und enthalten den
    Originalquelltext samt Kommentaren. Eine Kennung in einem Kommentar ist eine ausgelieferte
    Kennung -- diese Falle hat zuerst der Kommentar in languages.js beim Schreiben aufgestellt
    (abgewendet) und dann der in book/store.js (am selben Abend gefunden, nach dem Deploy).
    """
    schlimm: list[str] = []
    for datei in sorted(ausgabebaum.rglob("*")):
        if not datei.is_file() or datei.suffix not in TEXTENDUNGEN:
            continue
        text = datei.read_text(encoding="utf-8", errors="replace")
        for satz in kennungen_in(text):
            schlimm.append(
                f"{datei.relative_to(ausgabebaum)} enthaelt {satz}. Diese Datei wird "
                f"ausgeliefert (§N, 17.11.2026).")
    return schlimm


def befunde(umgebung: dict[str, str] | None = None) -> list[str]:
    """Leere Liste heisst: der Build darf laufen."""
    schlimm: list[str] = []

    wert, woher = effektiv("REACT_APP_DISABLE_FIREBASE", umgebung)
    if wert is None:
        schlimm.append(
            "REACT_APP_DISABLE_FIREBASE ist nicht gesetzt. Der Build wuerde Firebase einschalten: "
            "anonyme Anmeldung und Fortschritt bei futurecoder.io. Erwartet wird `=1` in "
            "frontend/.env.production.")
    elif wert == "":
        schlimm.append(
            f"REACT_APP_DISABLE_FIREBASE ist leer (aus: {woher}). Leer ist in JavaScript falsch, "
            "`!!\"\"` ist false -- das schaltet Firebase EIN. Eine gesetzte, leere Shell-Variable "
            "schlaegt dabei die .env-Datei, in der `=1` steht.")
    elif wert != "1":
        schlimm.append(
            f"REACT_APP_DISABLE_FIREBASE ist `{wert}` (aus: {woher}), erwartet wird `1`. Der Code "
            "prueft `!!process.env....`, also schaltet auch `0` oder `false` Firebase AUS -- eine "
            "Zeile, die das Gegenteil von dem bedeutet, was dasteht. Nur `1` ist eindeutig.")

    for name in ("REACT_APP_FIREBASE_STAGING", "REACT_APP_USE_FIREBASE_EMULATORS"):
        wert, woher = effektiv(name, umgebung)
        if wert:
            schlimm.append(
                f"{name} ist gesetzt (`{wert}`, aus: {woher}). Das gehoert in keinen "
                "Auslieferungsbuild.")

    # Rueckfallzeile: sie hat den Befund ueberhaupt erst gefaehrlich gemacht und kommt bei einer
    # Zusammenfuehrung mit dem Upstream von selbst zurueck.
    quelle = FRONTEND / "src" / "languages.js"
    if quelle.is_file():
        text = quelle.read_text(encoding="utf-8")
        if "languageConfig.firebaseConfig = languages[0].firebaseConfig" in text:
            schlimm.append(
                "frontend/src/languages.js erbt wieder stillschweigend die firebaseConfig des "
                "ersten Eintrags (futurecoder.io). Diese Zeile ist am 14.11.2026 ersetzt worden; "
                "sie kommt bei einer Zusammenfuehrung mit dem Upstream zurueck.")

    # Ein zweiter Bauweg im Repo, der an dieser Pruefung vorbeifuehrt. Der Upstream-CI hat mit
    # eingeschaltetem Firebase-Staging gebaut und danach deployt; er rief dafuer scripts/build.sh,
    # nicht scripts/eidl_build.sh, und damit nie diese Pruefung. Gelaufen ist er hier nie -- er
    # triggerte auf `main`, und diesen Branch gab es bis zum 15.11.2026 nicht. Die Datei ist
    # geloescht; sie kommt bei einer Zusammenfuehrung mit dem Upstream zurueck, und dann gibt es
    # `main`. Gemeldet wird deshalb jede Workflow-Datei, nicht nur die alte.
    if WORKFLOWS.is_dir():
        for datei in sorted(list(WORKFLOWS.glob("*.yml")) + list(WORKFLOWS.glob("*.yaml"))):
            text = datei.read_text(encoding="utf-8", errors="replace")
            treffer = [wort for wort in WORKFLOW_VERDAECHTIG if wort in text]
            if treffer:
                schlimm.append(
                    f".github/workflows/{datei.name} nennt {', '.join(treffer)}. Das ist der "
                    "Upstream-CI: er baut mit eingeschaltetem Firebase-Staging und deployt nach "
                    "Firebase Hosting, und er ruft scripts/build.sh -- also nie diese Pruefung. "
                    "Am 15.11.2026 geloescht; bei einer Zusammenfuehrung mit dem Upstream kommt "
                    "er zurueck.")

    schlimm += befunde_kennungen_quelltext()
    schlimm += befunde_hosting()

    # Die Umleitung auf die Ersatzmodule gehoert zum abgeschalteten Zustand. Ist Firebase an, darf
    # sie *nicht* greifen -- dann wird das echte SDK gebaut, und es gibt hier nichts zu pruefen.
    wert, _ = effektiv("REACT_APP_DISABLE_FIREBASE", umgebung)
    if wert:
        schlimm += befunde_umleitung()

    return schlimm


def main(argv: list[str]) -> int:
    leise = "--leise" in argv
    pfade = [a for a in argv if not a.startswith("-")]
    ausgabebaum = (HIER / pfade[0]).resolve() if pfade else None

    schlimm = befunde()
    if ausgabebaum is not None:
        schlimm += befunde_bundle(ausgabebaum)
        schlimm += befunde_kennungen_ausgabe(ausgabebaum)
    if schlimm:
        print("pruefe_firebase: der Build wird abgebrochen.", file=sys.stderr)
        for satz in schlimm:
            print(f"  * {satz}", file=sys.stderr)
        return 1
    if not leise:
        wert, woher = effektiv("REACT_APP_DISABLE_FIREBASE")
        dateien = (sorted(list(WORKFLOWS.glob("*.yml")) + list(WORKFLOWS.glob("*.yaml")))
                   if WORKFLOWS.is_dir() else [])
        workflows = ("kein .github/workflows" if not dateien else
                     f"{len(dateien)} Workflow-Dateien, keine davon baut daran vorbei")
        benutzt = namen_im_quelltext()
        anzahl = len({n for namen in benutzt.values() for n in namen})
        if ausgabebaum is None:
            bundle = ""
        else:
            gelesen = [d for d in ausgabebaum.rglob("*")
                       if d.is_file() and d.suffix in TEXTENDUNGEN]
            bundle = (
                f", im Bundle kein Modul aus {len(PAKETE)} gesperrten Paketen und keine der "
                f"{len(SPUREN)} SDK-Spuren, und keines der {len(KENNUNGEN)} Kennungsmuster in "
                f"irgendeiner der {len(gelesen)} ausgelieferten Textdateien -- Quelltextkarten "
                f"und service-worker.js eingeschlossen")
        print(f"pruefe_firebase: Firebase ist aus (REACT_APP_DISABLE_FIREBASE={wert} aus {woher}), "
              f"kein Staging, keine Emulatoren, kein stiller Rueckfall in languages.js, "
              f"keine fremde Projektkennung im Quelltext, keine der "
              f"{len(HOSTING_DATEIEN)} Firebase-Hosting-Dateien des Upstreams, "
              f"{workflows}; {anzahl} benutzte firebase-Namen in {len(benutzt)} Dateien, alle von "
              f"firebase_aus.js bereitgestellt{bundle}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
