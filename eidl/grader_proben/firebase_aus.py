"""Die Sicherung, die den Build abbricht, wenn Firebase nicht abgeschaltet ist.

Befund des Audits vom 13.11.2026: `frontend/src/languages.js` gab jeder Sprache ohne eigene
Konfiguration die von futurecoder.io -- auch `de`. Ein Build ohne REACT_APP_DISABLE_FIREBASE hätte
Studierende anonym beim Upstream angemeldet und ihren Fortschritt dorthin geschrieben. Der Rückfall
war dabei kein Randfall: `scripts/eidl_build.sh` setzt `REACT_APP_LANGUAGE=de`, und die
Shell-Variable schlägt in CRA die `.env`-Datei -- die Zeile lief bei *jedem* Build, sie war nur
harmlos, weil Firebase aus war.

Gemessen wird hier die Sicherung selbst, nicht der gute Fall:

  1-2   der echte Arbeitsbaum geht durch, und zwar mit der Begründung im Text
  3-7   die fünf Arten, es kaputtzumachen, brechen ab  ← das ist die Probe
  8-9   die Rangfolge von CRA: Shell schlägt Datei, und eine *leere* Shell-Variable auch
  10-11 die Zeile in languages.js: der Rückfall ist weg, der laute Fehler ist da
  12    der Build ruft die Sicherung wirklich auf (sonst misst 1 bis 11 nichts am Build)
  13-14 kein Workflow im Repo baut an dieser Prüfung vorbei -- und eine gelegte Datei wird gefunden

Punkte 3 bis 9 und 14 sind die Gegenproben. Fallen sie aus, kann diese Sicherung nicht mehr
fehlschlagen, und dann ist sie schlimmer als keine: sie steht im Build-Log und sagt „geprüft".

Punkt 13/14 kam am 15.11.2026 dazu, mit dem Löschen von `.github/`. Der Upstream-CI dort hat mit
REACT_APP_FIREBASE_STAGING=1 gebaut und nach Firebase Hosting deployt, und er rief scripts/build.sh
-- also nie diese Prüfung. Gelaufen ist er hier nie: er triggerte auf `main`, und den Branch gab es
nicht. Seit dem 15.11.2026 heißt unser Branch so, womit die Falle scharf geworden wäre.

    python3 eidl/grader_proben/firebase_aus.py
"""
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(WURZEL / "scripts"))
import pruefe_firebase as pf  # noqa: E402

ok = True


def sagt(gut, text):
    global ok
    if not gut:
        ok = False
    print(f"{'✓' if gut else '✗'} {text}")


def mit(umgebung):
    """Die Befunde für eine gedachte Umgebung; {} heißt: keine Shell-Variable gesetzt."""
    return pf.befunde(umgebung)


# ---------- 1 bis 2: der Arbeitsbaum, wie er ist ----------
heute = mit({})
sagt(heute == [], f"der Arbeitsbaum geht durch (Befunde: {heute})")

wert, woher = pf.effektiv("REACT_APP_DISABLE_FIREBASE", {})
sagt(wert == "1" and woher == "frontend/.env.production",
     f"und zwar wegen frontend/.env.production, nicht aus Versehen (Wert {wert!r} aus {woher})")

# ---------- 3 bis 7: die fünf Arten, es kaputtzumachen ----------
faelle = [
    ({"REACT_APP_DISABLE_FIREBASE": ""}, "leer",
     "Leer ist in JavaScript falsch"),
    ({"REACT_APP_DISABLE_FIREBASE": "0"}, "`0`",
     "erwartet wird `1`"),
    ({"REACT_APP_DISABLE_FIREBASE": "false"}, "`false`",
     "erwartet wird `1`"),
    ({"REACT_APP_DISABLE_FIREBASE": "1", "REACT_APP_FIREBASE_STAGING": "1"}, "Staging dazu",
     "REACT_APP_FIREBASE_STAGING ist gesetzt"),
    ({"REACT_APP_DISABLE_FIREBASE": "1", "REACT_APP_USE_FIREBASE_EMULATORS": "1"}, "Emulatoren dazu",
     "REACT_APP_USE_FIREBASE_EMULATORS ist gesetzt"),
]
for umgebung, name, muster in faelle:
    gefunden = mit(umgebung)
    sagt(any(muster in b for b in gefunden),
         f"{name}: bricht ab ({gefunden[0][:60] if gefunden else 'KEIN BEFUND'}…)")

# ---------- 8 bis 9: die Rangfolge von CRA ----------
# Der Grund, warum ein Blick in .env.production nicht genügt: die Shell schlägt die Datei. Genau so
# würde `REACT_APP_DISABLE_FIREBASE= scripts/eidl_build.sh` Firebase einschalten, ohne dass sich an
# einer einzigen Datei im Repo etwas ändert.
wert, woher = pf.effektiv("REACT_APP_DISABLE_FIREBASE", {"REACT_APP_DISABLE_FIREBASE": ""})
sagt(wert == "" and woher == "Shell",
     f"eine gesetzte, leere Shell-Variable schlägt die Datei (Wert {wert!r} aus {woher})")
sagt(any("Shell" in b for b in mit({"REACT_APP_DISABLE_FIREBASE": ""})),
     "und die Meldung sagt auch, dass sie aus der Shell kommt -- sonst sucht man in der falschen Datei")

# ---------- 10 bis 11: die Zeile in languages.js ----------
quelle = (WURZEL / "frontend/src/languages.js").read_text(encoding="utf-8")
sagt("languageConfig.firebaseConfig = languages[0].firebaseConfig" not in quelle,
     "der stille Rückfall auf die Konfiguration von futurecoder.io steht nicht mehr in languages.js")
sagt("throw new Error(" in quelle and "keine firebaseConfig" in quelle,
     "stattdessen scheitert das Modul laut, wenn Firebase an ist und die Konfiguration fehlt")

# Gegenprobe zu 10: die Sicherung merkt es, wenn die Zeile zurückkommt (etwa bei einer
# Zusammenführung mit dem Upstream). Geprüft an einer Kopie im Speicher, nicht am Arbeitsbaum.
echt = pf.FRONTEND
try:
    import tempfile, shutil  # noqa: E401
    with tempfile.TemporaryDirectory() as tmp:
        kopie = Path(tmp) / "frontend"
        (kopie / "src").mkdir(parents=True)
        shutil.copy(echt / ".env.production", kopie / ".env.production")
        (kopie / "src" / "languages.js").write_text(
            "if (!languageConfig.firebaseConfig) {\n"
            "  languageConfig.firebaseConfig = languages[0].firebaseConfig;\n}\n", encoding="utf-8")
        pf.FRONTEND = kopie
        zurueck = mit({})
        sagt(any("erbt wieder stillschweigend" in b for b in zurueck),
             f"käme die Zeile zurück, bräche der Build ab ({len(zurueck)} Befund)")
finally:
    pf.FRONTEND = echt

# ---------- 12: der Build ruft sie auf ----------
build = (WURZEL / "scripts/eidl_build.sh").read_text(encoding="utf-8")
sagt("scripts/pruefe_firebase.py" in build,
     "scripts/eidl_build.sh ruft die Sicherung auf")
vor_npm = build.index("scripts/pruefe_firebase.py") < build.index("npm run build")
sagt(vor_npm, "und zwar vor dem Frontend-Build, nicht danach")

# Und der Aufruf tut es auch wirklich: einmal echt starten, in beiden Richtungen.
gut = subprocess.run([sys.executable, str(WURZEL / "scripts/pruefe_firebase.py")],
                     capture_output=True, text=True, cwd=WURZEL)
sagt(gut.returncode == 0, f"der Aufruf gibt 0 zurück ({gut.stdout.strip()[:70]}…)")
schlecht = subprocess.run([sys.executable, str(WURZEL / "scripts/pruefe_firebase.py")],
                          capture_output=True, text=True, cwd=WURZEL,
                          env={"PATH": "/usr/bin:/bin", "REACT_APP_DISABLE_FIREBASE": ""})
sagt(schlecht.returncode == 1 and "abgebrochen" in schlecht.stderr,
     f"und mit leerer Variable 1 (Rückgabe {schlecht.returncode})")

# ---------- 13 bis 14: kein Bauweg an dieser Pruefung vorbei ----------
echte_workflows = pf.WORKFLOWS
sagt(not echte_workflows.is_dir() or not any(
        wort in d.read_text(encoding="utf-8", errors="replace")
        for d in list(echte_workflows.glob("*.yml")) + list(echte_workflows.glob("*.yaml"))
        for wort in pf.WORKFLOW_VERDAECHTIG),
     f"kein Workflow im Repo schaltet Firebase ein ({'kein .github/workflows' if not echte_workflows.is_dir() else 'geprueft'})")

# Gegenprobe: eine gelegte Workflow-Datei muss gefunden werden. Sonst sagt Punkt 13 nur, dass
# niemand hingesehen hat.
try:
    with tempfile.TemporaryDirectory() as tmp:
        pf.WORKFLOWS = Path(tmp) / "workflows"
        pf.WORKFLOWS.mkdir()
        (pf.WORKFLOWS / "workflow.yml").write_text(
            "jobs:\n  test:\n    env:\n      REACT_APP_FIREBASE_STAGING: '1'\n", encoding="utf-8")
        gefunden = mit({})
        sagt(any("workflow.yml nennt REACT_APP_FIREBASE_STAGING" in b for b in gefunden),
             f"Gegenprobe: ein gelegter Workflow bricht den Build ab ({len(gefunden)} Befund)")
finally:
    pf.WORKFLOWS = echte_workflows

print("\n" + ("Bestanden." if ok else "NICHT bestanden."))
sys.exit(0 if ok else 1)
