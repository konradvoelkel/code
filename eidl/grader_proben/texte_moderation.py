"""Moderation Stufe 1: die Überlagerung und der Weg zurück in den Quelltext.

Gemessen wird der echte Weg, nicht eine Nachbildung:

    ?mod=1 (Browser)  ->  JSON `eidl-texte/1`
      a) als eidl/texte.json  ->  eidl_corpus.ueberlagere()  ->  core/eidl_steps._text()  ->  pages.json
      b) eidl/patch_korpus.py ->  eidl/eidl_corpus/w*.py (Quelltext)

Punkte 1 bis 4 messen die Überlagerung, 5 bis 9 den Patch, und zwar an einer *Kopie* des Korpus in
einem Temporärverzeichnis -- `patch_korpus.py` arbeitet relativ zu seinem eigenen Ort, eine Kopie ist
also ein vollständiger Testfall, ohne am Arbeitsbaum zu drehen.

Die Punkte 4 und 9 sind die Gegenproben, die die Probe ehrlich halten:

4. Ohne Überlagerung steht der alte Satz auf der Seite. Fällt dieser Punkt aus, misst Punkt 3 nichts.
9. Ein Patch mit falschem `alt` wird abgelehnt. Fällt dieser Punkt aus, überschreibt die Moderation
   stillschweigend neuere Texte.

    PYTHONPATH=.:eidl .venv/bin/python eidl/grader_proben/texte_moderation.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("FUTURECODER_LANGUAGE", "de")
os.environ["EIDL_TEXTE"] = ""   # der Arbeitsbaum soll nichts überlagern, während die Probe läuft
sys.path.insert(0, "eidl")

WURZEL = Path(__file__).resolve().parent.parent.parent
ok = True


def sagt(gut, text):
    global ok
    if not gut:
        ok = False
    print(f"{'✓' if gut else '✗'} {text}")


def schreib_json(pfad, aenderungen, format="eidl-texte/1"):
    Path(pfad).write_text(json.dumps(dict(format=format, erzeugt="Probe", aenderungen=aenderungen),
                                     ensure_ascii=False), encoding="utf-8")


def frisch_importiert(wo, programm, texte=None):
    """Korpus in einem eigenen Prozess importieren -- Module lassen sich nicht zurücksetzen."""
    umgebung = dict(os.environ, PYTHONPATH=str(wo), EIDL_TEXTE=("" if texte is None else str(texte)))
    fertig = subprocess.run([sys.executable, "-c", programm], capture_output=True, text=True,
                            env=umgebung, cwd=WURZEL)
    return fertig


# ---------- 1 bis 4: Überlagerung ----------

from eidl_corpus import TASKS, TEXTFELDER, lies_aenderungen, ueberlagere  # noqa: E402

nach_id = {t.id: t for t in TASKS}
AUFGABE_01 = nach_id["0.1"].aufgabe   # vor der Ueberlagerung, so steht es im Quelltext
sagt(set(TEXTFELDER) == {"titel", "lernziel", "motivation", "aufgabe", "gegeben", "skript", "hinweise"},
     f"überlagerbar sind genau die Prosafelder: {', '.join(TEXTFELDER)}")

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    NEU = "Schreib `hadamard(v, w)` und wende sie an. Dieser Satz kommt aus der Überlagerung."
    datei = tmp / "texte.json"
    schreib_json(datei, [dict(id="0.1", feld="aufgabe", alt=nach_id["0.1"].aufgabe, neu=NEU)])
    sagt(ueberlagere(datei) == 1, "eine Änderung aus der JSON-Datei angewendet")
    sagt(nach_id["0.1"].aufgabe == NEU, "das Feld im Korpus trägt den neuen Satz")

    # 2: Unbekanntes bricht ab, statt stillschweigend durchzufallen
    for schlecht, warum in [
        ([dict(id="99.9", feld="aufgabe", neu="x")], "unbekannte Aufgaben-id"),
        ([dict(id="0.1", feld="signatur", neu="x")], "ein Feld, das die Bewertung verschieben würde"),
        ([dict(id="0.1", feld="hinweise", neu="kein Array")], "ein Listenfeld mit falschem Typ"),
        ([dict(id="0.1", feld="aufgabe", alt="was anderes", neu="x")], "eine veraltete Grundlage"),
    ]:
        schreib_json(datei, schlecht)
        try:
            lies_aenderungen(datei)
            sagt(False, f"{warum} wird abgelehnt")
        except ValueError:
            sagt(True, f"{warum} wird abgelehnt")

    schreib_json(datei, [dict(id="0.1", feld="aufgabe", neu=NEU)], format="irgendwas/7")
    try:
        lies_aenderungen(datei)
        sagt(False, "ein fremdes Dateiformat wird abgelehnt")
    except ValueError:
        sagt(True, "ein fremdes Dateiformat wird abgelehnt")

    # 3: der Satz steht wirklich im Seitentext -- über core/eidl_steps.py, nicht nachgebildet
    programm = ("import json,sys;"
                "from core.eidl_steps import _text;"
                "from eidl_corpus import TASKS;"
                "print(json.dumps([t.aufgabe and _text(t) for t in TASKS if t.id=='0.1'][0]))")
    schreib_json(datei, [dict(id="0.1", feld="aufgabe", neu=NEU)])
    mit = frisch_importiert("eidl", programm, texte=datei)
    sagt(mit.returncode == 0 and NEU in json.loads(mit.stdout.splitlines()[-1]),
         "der überlagerte Satz steht im Seitentext (core/eidl_steps.py::_text)")
    sagt("1 Textänderung(en)" in mit.stderr,
         "die Überlagerung meldet sich im Bau-Protokoll")

    # 4: Gegenprobe -- ohne Überlagerung steht der alte Satz da
    ohne = frisch_importiert("eidl", programm, texte=None)
    sagt(ohne.returncode == 0 and NEU not in json.loads(ohne.stdout.splitlines()[-1]),
         "ohne Überlagerung steht der alte Satz da -- Punkt 3 misst also etwas")

# ---------- 5 bis 9: patch_korpus.py auf einer Kopie ----------

with tempfile.TemporaryDirectory() as tmp:
    kopie = Path(tmp) / "eidl"
    kopie.mkdir()
    shutil.copy(WURZEL / "eidl" / "patch_korpus.py", kopie)
    shutil.copytree(WURZEL / "eidl" / "eidl_corpus", kopie / "eidl_corpus",
                    ignore=shutil.ignore_patterns("__pycache__"))
    vorher = (kopie / "eidl_corpus" / "w0_vektoren.py").read_text(encoding="utf-8")

    AUFGABE = "Schreib `hadamard(v, w)` und wende sie auf `v` und `w` an; das Ergebnis heißt `result`."
    GEGEBEN = "Zwei Vektoren `v` und `w` der Länge 5, beide schon als Tensor."
    LANG = ("Komponentenweise multiplizieren klingt banal und ist doch der Baustein für alles Weitere, denn "
            "das Skalarprodukt ist nur die Summe dieses Produkts, und jede Maske, jede Gewichtung und jedes "
            "Gate im LSTM ist ein Hadamard-Produkt — eine Zeile, die lang genug ist, dass der Umbruch sie "
            "über mehrere Quellzeilen verteilen muss, und genau das soll hier gemessen werden.")
    HINWEISE = list(nach_id["0.1"].hinweise) + ["Probe: `hadamard(v, v)` darf nirgends negativ sein."]
    datei = Path(tmp) / "export.json"
    schreib_json(datei, [
        dict(id="0.1", feld="aufgabe", alt=AUFGABE_01, neu=AUFGABE),
        dict(id="0.1", feld="gegeben", alt="", neu=GEGEBEN),          # Feld steht noch nicht im Aufruf
        dict(id="0.1", feld="hinweise", alt=nach_id["0.1"].hinweise, neu=HINWEISE),
        dict(id="0.2", feld="motivation", alt=nach_id["0.2"].motivation, neu=LANG),
    ])

    probe = subprocess.run([sys.executable, str(kopie / "patch_korpus.py"), "--probe", str(datei)],
                           capture_output=True, text=True, cwd=WURZEL)
    sagt(probe.returncode == 0 and "nichts geschrieben" in probe.stdout,
         "--probe zeigt den Diff und schreibt nichts")
    sagt((kopie / "eidl_corpus" / "w0_vektoren.py").read_text(encoding="utf-8") == vorher,
         "die Quelldatei ist nach --probe unverändert")

    echt = subprocess.run([sys.executable, str(kopie / "patch_korpus.py"), str(datei)],
                          capture_output=True, text=True, cwd=WURZEL)
    sagt(echt.returncode == 0 and "nachgemessen" in echt.stdout,
         f"der Patch läuft durch und misst nach (Rückgabe {echt.returncode})")

    # 7: der Korpus der Kopie trägt die neuen Texte -- frisch importiert, nicht aus dem Patch geglaubt
    programm = ("import json;"
                "from eidl_corpus import TASKS;"
                "d={t.id:t for t in TASKS};"
                "print(json.dumps(dict(aufgabe=d['0.1'].aufgabe, gegeben=d['0.1'].gegeben,"
                "hinweise=list(d['0.1'].hinweise), motivation=d['0.2'].motivation)))")
    nach = frisch_importiert(kopie, programm)
    werte = json.loads(nach.stdout.splitlines()[-1]) if nach.returncode == 0 else {}
    sagt(werte.get("aufgabe") == AUFGABE, "ein geändertes Feld steht Zeichen für Zeichen im Quelltext")
    sagt(werte.get("gegeben") == GEGEBEN, "ein Feld, das es im Aufruf noch nicht gab, ist eingefügt")
    sagt(werte.get("hinweise") == HINWEISE, "das Listenfeld trägt den zusätzlichen Hinweis")
    sagt(werte.get("motivation") == LANG,
         "der lange Absatz übersteht den Umbruch über mehrere Quellzeilen unverändert")

    # 8: ein zweiter Lauf derselben Datei ändert nichts mehr
    zweimal = subprocess.run([sys.executable, str(kopie / "patch_korpus.py"), str(datei)],
                             capture_output=True, text=True, cwd=WURZEL)
    sagt(zweimal.returncode == 0 and "stehen so schon im Korpus" in zweimal.stdout,
         "ein zweiter Lauf erkennt, dass nichts mehr zu tun ist")

    # 9: Gegenprobe -- ein Patch gegen eine veraltete Grundlage wird abgelehnt
    veraltet = Path(tmp) / "veraltet.json"
    schreib_json(veraltet, [dict(id="0.1", feld="aufgabe", alt="ein Satz, der da nie stand",
                                 neu="und dieser hier auch nicht")])
    abgelehnt = subprocess.run([sys.executable, str(kopie / "patch_korpus.py"), str(veraltet)],
                               capture_output=True, text=True, cwd=WURZEL)
    sagt(abgelehnt.returncode != 0 and "inzwischen etwas anderes" in abgelehnt.stderr,
         "ein Patch gegen eine veraltete Grundlage wird abgelehnt (Rückgabe "
         f"{abgelehnt.returncode})")
    nach2 = frisch_importiert(kopie, programm)
    sagt(nach2.returncode == 0 and json.loads(nach2.stdout.splitlines()[-1]).get("aufgabe") == AUFGABE,
         "nach der Ablehnung steht der Text von vorher noch da")

print("\n" + ("Bestanden." if ok else "NICHT bestanden."))
sys.exit(0 if ok else 1)
