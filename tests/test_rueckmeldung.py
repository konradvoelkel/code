"""Was eine Studierende beim Scheitern liest -- gemessen wie das Produkt (Grader-Durchgang 002).

Der Grader-Durchgang 002 hat zwei Fehler ueber den ganzen Korpus nachgezaehlt, und beide sind hier zu
Tests geworden, die nicht altern, weil ihr Massstab die Musterloesung und der Referenzwert selbst
sind (Regel 4):

* **Der Lint beschuldigte die Antwortvariable.** `core/linting.py` haengt das Modul in eine
  Funktion, also war jede Zuweisung "unbenutzt", die der Studierendencode nicht wieder liest --
  auch die, die der Grader hinterher aus dem Namensraum holt. Bei 100 von 113 Musterloesungen.
  Jetzt bekommt `lint()` die gesuchten Namen (Regel 3), und die Musterloesung loest NULL
  Meldungen aus.
* **Die Meldung zeigte die Loesung, und zwar zu grob.** `proj: [-0.1631 ...] ≠ erwartet
  [-0.1631 ...]`: gedruckt mit 4 Stellen, geprueft enger. Wer abtippte, fiel durch, und vor dem
  "≠" stand dieselbe Zahl wie dahinter. Jetzt sagt die Meldung, worin der Unterschied besteht
  (Regel 2) -- und erkennt den Abschreibfall, statt ihn zu bestrafen.

Dazu die Gegenrichtungen, ohne die die Tests billig gruen waeren: eine ANDERE unbenutzte
Variable wird weiter gemeldet, und eine falsche Rechnung heisst nie "abgetippt".
"""
import ast
import re

import numpy as np
import pytest

from core import eidl_steps  # noqa: F401  -- legt eidl/ in den Suchpfad
from core.eidl_steps import _gesucht, sichtbare_tasks
from core.linting import lint
from eidl_corpus import assert_close

TASKS = sichtbare_tasks()
MIT_REF = [t for t in TASKS if t.ref is not None]


def _zahlenwerte(task):
    for name, want in task.ref(task.make_data()).items():
        w = np.asarray(want)
        if w.dtype != bool and np.issubdtype(w.dtype, np.number):
            yield name, w


def _meldung(name, got, want, task):
    try:
        assert_close(name, got, want, task.rtol, task.atol)
    except AssertionError as e:
        return str(e)
    return None


def _verraet(meldung, w):
    """Steht ein Erwartungswert in der Meldung? Gesucht in beiden Schreibweisen."""
    if w.size > 1 and np.array2string(w, precision=4) in meldung:
        return "das ganze Feld"
    for x in w.reshape(-1):
        if abs(x) < 1e-3:
            continue   # so kleine Werte koennen nur zufaellig mit einer Schranke zusammenfallen
        for form in (f"{x:.4f}", f"{x:.4f}".replace(".", ",")):
            if re.search(re.escape(form) + r"(?!\d)", meldung):
                return form
    return None


# ---------- Regel 3 und 4: der Lint und die Musterloesung ----------

def test_korpus_ist_da():
    # Ein leerer Korpus liesse jeden Test unten gruen.
    assert len(TASKS) >= 100 and len(MIT_REF) >= 80, (len(TASKS), len(MIT_REF))


@pytest.mark.parametrize("task", TASKS, ids=lambda t: t.id)
def test_musterloesung_loest_keine_lint_meldung_aus(task):
    meldungen = list(lint(ast.parse(task.torch), bekannt_benutzt=set(_gesucht(task))))
    assert meldungen == [], meldungen


def test_eine_andere_unbenutzte_variable_wird_weiter_gemeldet():
    task = next(t for t in TASKS if t.id == "0.7")
    code = task.torch + "\nhilfsgroesse = 42\n"
    # Ohne Wortlaut: der Build laeuft mit deutscher Uebersetzung, ein nackter pytest-Lauf mit der
    # englischen Vorlage. Was zaehlt, ist der Name in der einen Meldung.
    kopf = [m.strip().splitlines()[0] for m in lint(ast.parse(code), bekannt_benutzt=set(_gesucht(task)))]
    assert len(kopf) == 1 and "`hilfsgroesse`" in kopf[0], kopf


def test_ohne_kontext_meldet_der_lint_die_antwort():
    # Die Gegenprobe zu oben: ohne `bekannt_benutzt` kommt der alte Fehler zurueck. Faellt dieser
    # Test um, prueft der Test darueber nichts mehr. Seit dem 27.11.2026 an 4.8: Die neue 0.7 druckt
    # `proj` und `rest`, also liest ihre Musterloesung jeden verlangten Namen, und der Lint hat dort
    # nichts mehr zu melden. 4.8 legt `kein_gradient` und `db` an, ohne sie zu lesen.
    task = next(t for t in TASKS if t.id == "4.8")
    gesucht = _gesucht(task)
    alt = "".join(lint(ast.parse(task.torch)))
    assert any(f"`{g}`" in alt for g in gesucht), alt


# ---------- Regel 1 und 2: die Meldung ----------

@pytest.mark.parametrize("task", MIT_REF, ids=lambda t: t.id)
def test_abgetippt_wird_erkannt_und_nicht_verraten(task):
    for name, w in _zahlenwerte(task):
        abgetippt = np.round(w.astype(np.float64), 4).astype(np.float32)
        meldung = _meldung(name, abgetippt, w, task)
        if meldung is None:
            continue   # auf vier Stellen genau genug: besteht, und das ist auch richtig
        assert "abgetippt" in meldung, meldung
        assert _verraet(meldung, w) is None, (_verraet(meldung, w), meldung)


@pytest.mark.parametrize("task", MIT_REF, ids=lambda t: t.id)
def test_falsche_rechnung_heisst_nie_abgetippt_und_verraet_nichts(task):
    for name, w in _zahlenwerte(task):
        falsch = (w.astype(np.float64) * 1.07 + 0.013).astype(np.float32)
        meldung = _meldung(name, falsch, w, task)
        assert meldung is not None
        assert "abgetippt" not in meldung, meldung
        assert _verraet(meldung, w) is None, (_verraet(meldung, w), meldung)


@pytest.mark.parametrize("task", MIT_REF, ids=lambda t: t.id)
def test_knappe_meldung_widerspricht_sich_nicht(task):
    # Regel 1 in ihrer neuen Form: steht eine Abweichung und eine Schranke da, dann sind es
    # zwei VERSCHIEDENE Zahlen. Gebaut wird der knappste Fall: das 1,05-Fache der Schranke an
    # einer Stelle.
    for name, w in _zahlenwerte(task):
        wf = w.astype(np.float64).reshape(-1).copy()
        schranke = task.atol + task.rtol * abs(wf[0])
        wf[0] += 1.05 * schranke
        meldung = _meldung(name, wf.reshape(w.shape), w, task)
        if meldung is None:
            continue   # float32-Rundung hat den Fall wieder unter die Schranke geschoben
        m = re.search(r"um (\S+), erlaubt sind (\S+?)(?: –|\.)", meldung)
        assert m, meldung
        assert m.group(1) != m.group(2), meldung


def test_einzelne_zahl_auf_eine_stelle_ist_kein_abschreiben():
    # 0,5 statt 0,5003 ist eine Rechnung, die sich verrechnet hat.
    try:
        assert_close("x", 0.5, 0.5003, 1e-4, 1e-5)
    except AssertionError as e:
        assert "abgetippt" not in str(e), str(e)
    else:
        pytest.fail("0,5 haette nicht bestehen duerfen")


@pytest.mark.parametrize("fall,erwartet", [
    ("faktor", "denselben Faktor"),
    ("vorzeichen", "falsche Vorzeichen"),
    ("versatz", "denselben Betrag verschoben"),
    ("transponiert", "transponiert"),
    ("nan", "`nan` oder `inf`"),
])
def test_muster(fall, erwartet):
    w = np.array([[0.3, -1.2, 0.7], [2.1, 0.05, -0.4], [1.0, 0.9, -2.2]], dtype=np.float32)
    g = {"faktor": w * 0.5, "vorzeichen": -w, "versatz": w + 0.25, "transponiert": w.T,
         "nan": np.where(w > 2, np.nan, w)}[fall]
    with pytest.raises(AssertionError) as e:
        assert_close("y", g, w, 1e-4, 1e-5)
    assert erwartet in str(e.value), str(e.value)
    assert _verraet(str(e.value), w) is None, str(e.value)


@pytest.mark.parametrize("wert,gemeldet,kw", [
    (5 / 6, 0.8333, {}),                                   # acc mit atol=1e-6: der alte Widerspruch
    (0.123456789, 0.5, {}),
    (1.234567, 2.0, dict(rtol=0.25, atol=1e-4)),           # wie loss_ende und mse
])
def test_nachgerechnet_zeigt_eine_zahl_die_besteht(wert, gemeldet, kw):
    # Regel 1 fuer die Hilfe der eigenen Pruefungen: die nachgerechnete Kennzahl darf dastehen
    # (sie kommt aus dem Ergebnis der Studierenden), aber dann so genau, dass sie besteht.
    from eidl_corpus import nachgerechnet
    with pytest.raises(AssertionError) as e:
        nachgerechnet(gemeldet, wert, "acc", **kw)
    gezeigt = float(re.search(r"ergibt sich (\S+)\. Die Zahl", str(e.value)).group(1))
    assert nachgerechnet(gezeigt, wert, "acc", **kw) == wert, str(e.value)


# ---------- Die eigenen Pruefungen (Grader-Durchgang 002, Nachtrag 19.11.2026) ----------
#
# 24 Aufgaben pruefen mit einer eigenen `check`-Funktion, und deren Meldungen hatte niemand gelesen.
# Gelesen wurden sie, indem jede Pruefung verdorbene Musterloesungen bekam (leer, Konstanten
# verschoben, Operator vertauscht, Vorzeichen gedreht): 117 Laeufe, 58 verschiedene Meldungen. Was
# dabei herauskam und hier festgehalten ist: rohe `KeyError` statt einer Meldung (0.4, 0.9, 6.10,
# 8.2), eine Pruefung ganz ohne Meldung (0.9, `p`), „`w, acc` fehlt im Namensraum" (Einzahl bei
# zwei Namen, und ein Wort, das die Persona nicht kannte), und `wie_erwartet` mit vier Stellen bei
# 10⁻⁴ -- also vor und nach „erwartet" moeglicherweise dieselbe Zahl.
#
# Zwei Verderbnisse je Aufgabe, nicht vier: die beiden decken alle vier Mangelarten ab, und der
# ganze Lauf kostet so rund eine halbe Minute statt zwei.
import ast as _ast  # noqa: E402
import contextlib as _ctx  # noqa: E402
import io as _io  # noqa: E402

MIT_CHECK = [t for t in TASKS if t.check is not None]


class _Konstanten(_ast.NodeTransformer):
    def visit_Constant(self, n):
        if isinstance(n.value, bool) or not isinstance(n.value, (int, float)):
            return n
        neu = n.value * 1.5 + 0.3 if isinstance(n.value, float) else n.value + 1
        return _ast.copy_location(_ast.Constant(neu), n)


def _lauf(task, code):
    from core.checker import check_entry, FullRunner
    from core.eidl_steps import step_name
    from core.text import load_chapters, pages
    list(load_chapters())
    sn = step_name(task)
    page = next(p for p in pages.values() if sn in p.step_names)
    step = page.get_step(sn)
    runner = FullRunner(filename="/my_program.py")
    step.pre_run(runner)
    with _ctx.redirect_stdout(_io.StringIO()), _ctx.redirect_stderr(_io.StringIO()):
        r = check_entry(dict(input=code, source="editor", page_slug=page.slug, step_name=sn),
                        lambda *a: None, runner)
    return r.get("passed"), " ".join(re.sub(r"<[^>]+>", "", m) for s in r.get("message_sections", [])
                                     for m in s.get("messages", []))


def test_es_gibt_24_eigene_pruefungen():
    assert len(MIT_CHECK) >= 20, len(MIT_CHECK)


@pytest.mark.parametrize("task", MIT_CHECK, ids=lambda t: t.id)
def test_eigene_pruefung_meldet_sich_verstaendlich(task):
    verdorben = {
        "leer": "pass\n",
        "konstanten": _ast.unparse(_ast.fix_missing_locations(_Konstanten().visit(_ast.parse(task.torch)))),
    }
    for art, code in verdorben.items():
        bestanden, meldung = _lauf(task, code)
        if bestanden:
            continue   # nicht jede Verschiebung aendert das Ergebnis; Bestehen ist hier kein Mangel
        assert meldung.strip() and meldung.strip() != "Noch nicht richtig.", (art, "keine Meldung")
        assert "KeyError" not in meldung, (art, meldung)
        assert "Namensraum" not in meldung, (art, meldung)
        # Mehrere Namen, Einzahl: „`w` und `acc` fehlt" war der alte Fehler.
        assert not re.search(r"`\w+` und `\w+` fehlt\b", meldung), (art, meldung)
        # Regel 1: steht ein Ist und ein Soll da, sind es zwei verschiedene Zahlen.
        for ist, soll in re.findall(r"kommt (\S+) heraus, erwartet ([^\s.]+(?:[.,]\d+)?)", meldung):
            assert ist != soll, (art, meldung)


# ---------- Strang A, Runde 2 (19.11.2026): zwei Meldungen, die in die falsche Richtung zeigten ----------
# (1) Nach einem Absturz meldete der Grader „Variable `h` fehlt" und „Groß- und Kleinschreibung
#     zählt" -- dreimal unabhaengig, bei 1.3 und 2.1. Der Name fehlte, weil das Programm vorher
#     abbrach. (2) Den Tipp zur Schreibweise bekam auch „Alle Werte weichen um denselben Faktor ab:
#     fehlt eine Normierung …?", weil das Wort „fehlt" darin steht.

def _aufgabe(aid):
    return next(t for t in TASKS if t.id == aid)


def test_absturz_wird_als_absturz_gemeldet():
    code = "def heaviside(x):\n    if x > 0:\n        return 1.0\n    return 0.0\n\nh = heaviside(x)\n"
    bestanden, meldung = _lauf(_aufgabe("2.1"), code)
    assert not bestanden
    assert "Zeile 2" in meldung and "RuntimeError" in meldung and "abgebrochen" in meldung, meldung
    assert "fehlt" not in meldung and "Schreibweise" not in meldung, meldung


def test_ohne_absturz_bleibt_die_meldung_ueber_den_namen():
    # Gegenprobe zu oben: wer `h` wirklich nicht anlegt, liest weiter, dass `h` fehlt.
    bestanden, meldung = _lauf(_aufgabe("2.1"), "g = torch.where(x > 0, 1.0, 0.0)\nprint(g)\n")
    assert not bestanden
    assert "h fehlt" in meldung and "Groß- und Kleinschreibung" in meldung and "abgebrochen" not in meldung, meldung


def test_ein_absturz_im_vorigen_lauf_klebt_nicht_am_naechsten():
    # Der Runner merkt sich den Abbruch am Namensraum; ein neuer Lauf muss ihn vergessen.
    from core.checker import check_entry, FullRunner
    from core.eidl_steps import step_name
    from core.text import load_chapters, pages
    list(load_chapters())
    task = _aufgabe("2.1")
    sn = step_name(task)
    page = next(p for p in pages.values() if sn in p.step_names)
    runner = FullRunner(filename="/my_program.py")
    page.get_step(sn).pre_run(runner)
    eintrag = lambda code: dict(input=code, source="editor", page_slug=page.slug, step_name=sn)  # noqa: E731
    with _ctx.redirect_stdout(_io.StringIO()), _ctx.redirect_stderr(_io.StringIO()):
        assert not check_entry(eintrag("1 / 0\n"), lambda *a: None, runner)["passed"]
        assert check_entry(eintrag(task.torch), lambda *a: None, runner)["passed"]


def test_der_tipp_zur_schreibweise_nur_bei_einem_fehlenden_namen():
    bestanden, meldung = _lauf(_aufgabe("2.1"), "h = torch.where(x > 0, 2.0, 0.0)\n")
    assert not bestanden and "denselben Faktor" in meldung, meldung
    assert "Groß- und Kleinschreibung" not in meldung, meldung
    bestanden, meldung = _lauf(_aufgabe("2.1"), "H = torch.where(x > 0, 1.0, 0.0)\n")
    assert not bestanden and "Groß- und Kleinschreibung" in meldung, meldung


# ---------- Strang A, Runde 2b (19.11.2026): Nachbildung und Lint ----------

def test_broadcast_fehler_in_der_zeile_die_rechnet_mit_pytorchs_meldung():
    # Vorher kam er eine Zeile spaeter, beim `@`, als „IndexError: shape mismatch" (Persona K, 1.13).
    code = "normiert = X / X.norm(dim=1)\nS = normiert @ normiert.T\n"
    bestanden, meldung = _lauf(_aufgabe("1.13"), code)
    assert not bestanden and "Zeile 1" in meldung and "RuntimeError" in meldung, meldung


def test_import_torch_ist_kein_unbenutzter_import_ein_anderer_schon():
    from core.text import load_chapters, pages
    from core.eidl_steps import step_name
    list(load_chapters())
    task = _aufgabe("1.11")
    sn = step_name(task)
    step = next(p for p in pages.values() if sn in p.step_names).get_step(sn)
    erlaubt = step.erlaubt_unbenutzt(step)
    baum = ast.parse("import torch\nimport numpy as np\nimport math\nklasse = logits.argmax(dim=1)\n")
    meldungen = list(lint(baum, bekannt_benutzt=erlaubt))
    assert len(meldungen) == 1 and "math" in meldungen[0], meldungen


@pytest.mark.parametrize("aid, code, fehler", [
    # Beide liefen in der Nachbildung durch und scheitern in PyTorch (Abgleich aller Persona-Versuche
    # gegen beide Backends, Strang A, Runde 2): wer hier besteht, soll es auch zu Hause.
    ("1.10", "M = torch.zeros(3, 3)\nM[0, 0] = 7.0\nM[1] = (1.0, 2.0, 3.0)\n", "TypeError"),
    ("2.1", "def heaviside(x):\n    return torch.stack([1.0 if v > 0 else 0.0 for v in x])\n\nh = heaviside(x)\n",
     "TypeError"),
])
def test_nachbildung_ist_nicht_grosszuegiger_als_pytorch(aid, code, fehler):
    bestanden, meldung = _lauf(_aufgabe(aid), code)
    assert not bestanden and fehler in meldung and "abgebrochen" in meldung, meldung
