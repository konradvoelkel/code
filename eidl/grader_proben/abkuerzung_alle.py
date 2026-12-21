"""Messt, wie viele ref-Aufgaben eine reine Konstantenloesung durchlaesst.

Die Pruefung ist die aus `core/eidl_steps.py:EiDLStep.check` -- dieselben Aufrufe, derselbe
`assert_close` aus dem Korpus. Die Abkuerzung schreibt die erwarteten Werte als Literal in den
Namensraum, ohne eine einzige Operation zu rechnen.
"""
import numpy as np
from eidl.eidl_corpus import TASKS, assert_close

besteht, faellt_durch, ohne_ref = [], [], []
for t in TASKS:
    if t.ref is None:
        ohne_ref.append(t)
        continue
    daten = t.make_data()
    erwartet = t.ref(daten)
    # Die Abkuerzung: nur Zuweisungen von Konstanten, kein Rechnen.
    ns = {k: (np.array(v) if isinstance(v, np.ndarray) else v) for k, v in erwartet.items()}
    try:
        for name, want in t.ref(t.make_data()).items():
            if name not in ns:
                raise AssertionError(f"Variable `{name}` fehlt")
            assert_close(name, ns[name], want, t.rtol, t.atol)
        besteht.append(t)
    except Exception as e:                      # noqa: BLE001
        faellt_durch.append((t, f"{type(e).__name__}: {e}"))

print(f"{len(TASKS)} Aufgaben, davon {len(ohne_ref)} mit eigener `check`-Pruefung (hier nicht gemessen).")
print(f"ref-Aufgaben: {len(besteht) + len(faellt_durch)}")
print(f"  bestehen mit reiner Konstantenloesung: {len(besteht)}")
print(f"  fallen durch:                          {len(faellt_durch)}")
for t, warum in faellt_durch:
    print(f"    {t.id}: {warum[:90]}")
