"""Die Hashes der Lieferkette: ist jedes Paket, das in den Browser kommt, auf ein Archiv genagelt?

Befund des Audits vom 13.11.2026 („Lieferkette: Hashes werden weggeworfen"): der Build hatte nur
`name==fassung` installiert. Seit dem 21.12.2026 haelt uv.lock die Summen, und der Build
installiert mit `uv sync --locked`.

Gemessen wird in drei Lagen:

  - uv.lock selbst: jedes Paket aus einem Index hat Summen, nur die zwei erlaubten Indizes, die
    Git-Abhaengigkeit haengt an einem vollstaendigen Commit
  - der Build ruft `uv sync --locked` auf und installiert nichts daneben
  - echte uv-Laeufe an einem Wegwerf-Projekt: eine falsche Summe bricht ab, ein veraltetes Lock auch

Wie bei pip gilt: die Summen eines Pakets sind eine *Menge* erlaubter Archive. Eine Gegenprobe, die
nur die Summe des Rades verfaelscht, liesse uv das sdist nehmen -- darum werden alle gedreht.

    python3 eidl/grader_proben/lieferkette.py

Braucht `uv` und Netz (die echten Laeufe laden mpmath in einen leeren Cache).
"""
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent.parent
INDIZES = {"https://pypi.org/simple", "https://download.pytorch.org/whl/cpu"}

ok = True


def sagt(gut, text):
    global ok
    if not gut:
        ok = False
    print(f"{'✓' if gut else '✗'} {text}")


def maengel(pakete):
    """Was an einer Paketliste aus uv.lock nicht festgenagelt ist."""
    funde = []
    for p in pakete:
        name, quelle = p["name"], p["source"]
        if "virtual" in quelle:
            continue
        if "git" in quelle:
            if not re.search(r"#[0-9a-f]{40}$", quelle["git"]):
                funde.append(f"{name}: Git-Quelle ohne vollstaendigen Commit")
            continue
        if quelle.get("registry") not in INDIZES:
            funde.append(f"{name}: unerwartete Quelle {quelle}")
        dateien = p.get("wheels", []) + ([p["sdist"]] if "sdist" in p else [])
        if not dateien or any(not d.get("hash", "").startswith("sha256:") for d in dateien):
            funde.append(f"{name}: Archiv ohne sha256-Summe")
    return funde


# ---------- das Lock ----------
pakete = tomllib.loads((WURZEL / "uv.lock").read_text(encoding="utf-8"))["package"]
sagt(len(pakete) >= 40, f"uv.lock nennt {len(pakete)} Pakete")
funde = maengel(pakete)
sagt(not funde, f"jedes Paket ist festgenagelt: {funde[:3] or 'alle'}")
fassungen = {p["name"]: p["version"] for p in pakete}
sagt(fassungen.get("numpy") == "2.4.6",
     f"numpy ist die Fassung aus Pyodide 314.0.8: {fassungen.get('numpy')}")

# Gegenproben an der Pruefung selbst.
for was, paket in [
    ("ein Paket ohne Summe", {"name": "x", "source": {"registry": "https://pypi.org/simple"},
                              "wheels": [{"url": "u"}]}),
    ("eine Git-Quelle auf einem Zweig", {"name": "x", "source": {"git": "https://e.invalid/x.git#main"}}),
    ("ein fremder Index", {"name": "x", "source": {"registry": "https://e.invalid/simple"},
                           "wheels": [{"hash": "sha256:00"}]}),
]:
    sagt(bool(maengel([paket])), f"Gegenprobe: {was} faellt auf")

# ---------- der Build ----------
build = (WURZEL / "scripts/eidl_build.sh").read_text(encoding="utf-8")
befehle = [z.strip() for z in build.splitlines() if not z.lstrip().startswith("#")]
sync = [z for z in befehle if z.startswith("uv sync")]
sagt(len(sync) == 1 and "--locked" in sync[0], f"der Build installiert mit --locked: {sync}")
daneben = [z for z in befehle if re.search(r"\b(uv pip|pip install|poetry)\b", z)]
sagt(not daneben, f"und nichts daneben: {daneben or 'keine weitere Installation'}")
sagt("[ -d node_modules ] || npm ci" not in build and "eidl-package-lock-sha256" in build,
     "npm ci haengt an der Summe von package-lock.json, nicht am Vorhandensein von node_modules")

# ---------- echte uv-Laeufe ----------
PROJEKT = """[project]
name = "probe"
version = "0"
requires-python = "==3.14.*"
dependencies = ["mpmath==1.3.0"]
"""


def uv(ordner, *args):
    """uv im Wegwerf-Projekt, mit leerem Cache: aus einem warmen kaeme das Paket ungeprueft."""
    env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    with tempfile.TemporaryDirectory() as cache:
        fertig = subprocess.run(["uv", *args], cwd=ordner, capture_output=True, text=True,
                                env={**env, "UV_CACHE_DIR": cache})
    return fertig.returncode, fertig.stdout + fertig.stderr


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "pyproject.toml").write_text(PROJEKT, encoding="utf-8")
    code, aus = uv(tmp, "lock")
    sagt(code == 0, f"Wegwerf-Projekt gelockt (Rueckgabe {code})")
    lock = (tmp / "uv.lock").read_text(encoding="utf-8")

    code, aus = uv(tmp, "sync", "--locked")
    sagt(code == 0, f"der gute Fall geht durch (Rueckgabe {code})")

    subprocess.run(["rm", "-rf", str(tmp / ".venv")], check=True)
    (tmp / "uv.lock").write_text(re.sub(r"sha256:[0-9a-f]{64}", "sha256:" + "0" * 64, lock),
                                 encoding="utf-8")
    code, aus = uv(tmp, "sync", "--locked")
    sagt(code != 0 and "ash mismatch" in aus,
         f"alle Summen verfaelscht: uv bricht ab (Rueckgabe {code})")

    (tmp / "uv.lock").write_text(lock, encoding="utf-8")
    (tmp / "pyproject.toml").write_text(PROJEKT.replace("1.3.0", "1.4.1"), encoding="utf-8")
    code, aus = uv(tmp, "sync", "--locked")
    sagt(code != 0, f"pyproject.toml ohne passendes Lock: --locked bricht ab (Rueckgabe {code})")

print("\n" + ("Bestanden." if ok else "NICHT bestanden."))
sys.exit(0 if ok else 1)
