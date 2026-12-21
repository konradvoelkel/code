#!/usr/bin/env python3
"""Rechnet den EiDL-Aufgabenkorpus mit PyTorch durch: jede Musterlösung gegen ihren Grader.

    python eidl/test_korpus.py                        # alle Musterlösungen
    python eidl/test_korpus.py --only 4.1 4.2         # nur diese Aufgaben
    python eidl/test_korpus.py --loesungen ORDNER     # fremde Lösungen, ORDNER/<id>.py
    python eidl/test_korpus.py --json ergebnisse/torch_referenz.json

Mit ``--loesungen`` läuft statt der Musterlösung die Datei ``ORDNER/<id>.py`` (etwa ``ORDNER/1.11.py``),
mit denselben Daten und demselben Grader. Gedacht für Lösungen, die jemand anderes nur aus dem
Aufgabenbuch geschrieben hat (``scripts/aufgabenbuch.py``): besteht eine Lösung nicht, lag es am Code
oder am Aufgabentext. Aufgaben ohne Datei werden übersprungen und nicht gezählt.

Jede Aufgabe läuft wie im Kurs: Der Lösungscode wird per ``exec`` in einem frischen Namensraum
ausgeführt, die Aufgabendaten liegen darin als ``torch``-Tensoren, danach vergleicht der Grader die
Variablen mit der NumPy-Referenz oder ruft die aufgabeneigene Prüfung auf. Lokal rechnet das
CPU-Rad aus ``pyproject.toml``; dass dieselben Musterlösungen im Browser-PyTorch bestehen,
prüft ``eidl/pyodide/test_core_tar.mjs`` im Build.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
import traceback

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def namensraum() -> tuple[dict, str]:
    """Der Namensraum, den der Kurs dem Studierendencode vorgibt."""
    import numpy as np
    import torch
    torch.set_default_dtype(torch.float32)
    return dict(np=np, torch=torch), f"torch {torch.__version__}"


def run_task(task, base: dict, loesungen: pathlib.Path | None = None) -> dict:
    from eidl_corpus import als_tensoren, assert_close
    code = task.torch
    res = dict(id=task.id, welt=task.welt, titel=task.titel, status="", sekunden=0.0, fehler="")
    if loesungen is not None:
        datei = loesungen / f"{task.id}.py"
        if not datei.exists():
            res["status"] = "keine Einsendung"
            return res
        code = datei.read_text(encoding="utf-8")
    data = task.make_data()
    ns = dict(base)
    ns.update(als_tensoren(ns, data))        # wie im Kurs: die Daten liegen als Tensor bereit
    t0 = time.perf_counter()
    try:
        exec(compile(code, f"<{task.id}>", "exec"), ns)
        if task.check is not None:
            task.check(ns, data)
        elif task.ref is not None:
            for name, want in task.ref(data).items():
                if name not in ns:
                    raise AssertionError(f"Variable `{name}` fehlt")
                assert_close(name, ns[name], want, task.rtol, task.atol)
        res["status"] = "ok"
    except AssertionError as e:
        res["status"], res["fehler"] = "falsch", str(e)
    except Exception as e:  # noqa: BLE001
        tb = traceback.extract_tb(e.__traceback__)
        zeile = next((f"Zeile {f.lineno}" for f in reversed(tb) if f.filename == f"<{task.id}>"), "")
        res["status"], res["fehler"] = "Fehler", f"{type(e).__name__}: {str(e).splitlines()[0][:200]} {zeile}".strip()
    res["sekunden"] = time.perf_counter() - t0
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="*", help="nur diese Aufgaben-IDs")
    ap.add_argument("--json", help="Ergebnisse als JSON speichern")
    ap.add_argument("-q", "--quiet", action="store_true")
    ap.add_argument("--loesungen", type=pathlib.Path, help="Ordner mit fremden Lösungen <id>.py statt der Musterlösungen")
    args = ap.parse_args()

    base, label = namensraum()
    from eidl_corpus import TASKS
    tasks = [t for t in TASKS if not args.only or t.id in args.only]
    print(f"{label} | Python {sys.version.split()[0]} | {sys.platform} | {len(tasks)} Aufgaben")

    results = []
    t_all = time.perf_counter()
    for t in tasks:
        r = run_task(t, base, args.loesungen)
        if r["status"] == "keine Einsendung":
            continue
        results.append(r)
        if not args.quiet or r["status"] != "ok":
            mark = "✓" if r["status"] == "ok" else "✗"
            print(f"  {mark} {r['id']:>5} {r['sekunden']:6.2f}s  {r['titel'][:58]:58} {r['status']} {r['fehler']}")
    gesamt = time.perf_counter() - t_all

    ok = [r for r in results if r["status"] == "ok"]
    print(f"\nLaufzeit gesamt {gesamt:.1f}s; Median je Aufgabe "
          f"{sorted(r['sekunden'] for r in ok)[len(ok) // 2] if ok else 0:.2f}s; Maximum {max((r['sekunden'] for r in results), default=0):.2f}s")
    print(f"Bestanden: {len(ok)} / {len(results)}")
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(dict(backend=label, python=sys.version.split()[0], platform=sys.platform,
                                                           sekunden=gesamt, ergebnisse=results), indent=1, ensure_ascii=False))
    return 0 if results and len(ok) == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
