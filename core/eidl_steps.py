"""EiDL-Kapitel für futurecoder: Steps werden aus dem Aufgabenkorpus (`eidl_corpus`) erzeugt.

Studierende schreiben PyTorch, und es rechnet PyTorch: im Browser das WebAssembly-Rad
`torch-2.13.0+pyodide314.0.2.r7` (mmtftr/pyodide-pytorch, festgenagelt in
`scripts/fetch_pyodide_packages.sh`), lokal das CPU-Rad.
Die Aufgabendaten (`setup`) werden vor jedem Lauf in den Namensraum gelegt (Hook im Runner, siehe
`core/checker.py`), bewertet wird mit der unabhängigen NumPy-Referenz (`ref`) bzw. der Aufgabenprüfung (`check`).
"""
import ast
import html
import re
import sys
from pathlib import Path

# Lokal (CPython, Generierung/Tests) liegt der Korpus unter eidl/; im Browser liegt er als
# Top-Level-Paket im python_core-Tar und ist ohnehin importierbar.
_EIDL = Path(__file__).resolve().parent.parent / "eidl"
if _EIDL.is_dir() and str(_EIDL) not in sys.path:
    sys.path.insert(0, str(_EIDL))

import numpy as np  # noqa: E402

import torch  # noqa: E402,F401  (das echte PyTorch)
from eidl_corpus import TASKS, als_tensoren, assert_close, to_np  # noqa: E402
from eidl_corpus.skript_anker import ANKER as _SKRIPT_ANKER, SKRIPT as _SKRIPT  # noqa: E402

from core.text import Page, Step  # noqa: E402


# Namen, die die Umgebung bereitstellt (`setup_namespace`) und die eine Pruefung darum lesen darf,
# ohne dass die Studierende sie anlegt. Bis zum 19.11.2026 stand auf der Seite von 0.3 „Definiere:
# `is_orthogonal`, `torch`." -- die Pruefung liest `ns["torch"]`, um eigene Tensoren zu bauen, und
# `_gesucht` zaehlte das mit. Beide Personas aus Strang A haben daraufhin `torch` „definiert".
_AUS_DER_UMGEBUNG = {"torch", "np"}


def _gesucht(task):
    return [n for n in _gesucht_roh(task) if n not in _AUS_DER_UMGEBUNG]


def _gesucht_roh(task):
    if task.ref is not None:
        return list(task.ref(task.make_data()))
    if task.check is not None:
        import inspect
        try:
            src = inspect.getsource(task.check)
        except (OSError, TypeError):
            return []
        # Namen, die die Prüfung aus dem Namensraum holt: der direkte Zugriff `ns["x"]` und die Hilfen
        # des Korpus, `gefordert(ns, "a", "b")`, `aufrufbar(ns, "name", ...)` und `ruft(ns, "name", ...)`.
        # Ohne sie fehlten `modell`, `netz`, `encode`, `decode` und die Funktionen der Konstruktions-
        # aufgaben in der Zeile „Definiere: …“, obwohl der Grader genau sie aufruft (Entscheidungen 2
        # und 3 aus dem Grader-Durchgang 001, 13.11.2026).
        muster = re.compile(r'ns\["(\w+)"\]|(?:aufrufbar|ruft)\(ns,\s*"(\w+)"|gefordert\(ns,\s*((?:"\w+"\s*(?:,\s*)?)+)\)')
        namen = []
        for m in muster.finditer(src):
            if m.group(1):
                namen.append(m.group(1))
            elif m.group(2):
                namen.append(m.group(2))
            else:
                namen += re.findall(r'"(\w+)"', m.group(3))
        return list(dict.fromkeys(namen))
    return []


def _skript_mit_link(task, text=None):
    """Der Skriptverweis der Aufgabe, der genannte Abschnitt (sonst das Kapitel) als Link.

    Die Zuordnung steht in `eidl_corpus/skript_anker.py`, erzeugt von
    `eidl/erzeuge_skript_anker.py` aus dem gebauten Skript (23.11.2026, erstes SEO-Audit, Befund 21).
    Fehlt eine Aufgabe dort oder steht der Name nicht mehr im Text, bleibt der Verweis Text.
    """
    text = task.skript if text is None else text
    eintrag = _SKRIPT_ANKER.get(task.id)
    if not eintrag or eintrag[0] not in text:
        return text
    name, ziel = eintrag
    return text.replace(name, f"[{name}]({_SKRIPT}{ziel})", 1)


def _skriptzeile(task):
    """Der Skriptverweis einer Aufgabe im neuen Format, nur Kapitel und Abschnitt -- Hinweise fuer die
    Pflege des Korpus („Dort steht …“) gehoeren nicht vor Studierende. Leer ohne `skript`."""
    if not task.skript:
        return ""
    kurz = re.split(r"(?<=[“)\w])\. |; ", task.skript)[0].strip()
    wo = "Im Skript"
    if kurz.startswith("Data-Science-Skript, "):
        wo, kurz = "Im Data-Science-Skript", kurz[len("Data-Science-Skript, "):]
    return f"*{wo}: {_skript_mit_link(task, kurz)}*"


def _aufloesung(task):
    """Was nach dem Bestehen erscheint (Format seit dem 26.11.2026): die Auflösung. Der Skriptverweis
    stand bis zum 27.11.2026 darunter und kam damit erst nach dem Bestehen ins Dokument -- auch fuer
    Suchmaschinen, die die App rendern. Seitdem steht er unter der Frage (`_text`; drittes
    SEO-Audit)."""
    return task.aufloesung.strip()


def _noch_luecke(wert):
    """Steht da noch die Luecke aus dem Geruest (`...`), auch in einem Tupel wie `(..., 3)`?"""
    if wert is Ellipsis:
        return True
    return isinstance(wert, (tuple, list)) and any(w is Ellipsis for w in wert)


def _luecken(code: str) -> list[int]:
    """Die Zeilen, in denen noch eine Lücke aus dem Gerüst steht: `...` als Wert, als Anweisung oder
    als ganzer Index (`M[...]`, 1.8), nicht neben anderen Indizes wie in `x[..., 0]`.

    Seit dem 27.11.2026 (Kapitel 6). Eine Lücke im Rumpf einer Funktion brach mit einem TypeError
    über 'ellipsis' ab, eine nackte `...`-Zeile anstelle von `loss.backward()` lief ohne Fehler
    durch, und beide Male sprach die Meldung von etwas anderem als von der Lücke."""
    try:
        baum = ast.parse(code)
    except SyntaxError:
        return []
    im_index = {id(k) for s in ast.walk(baum)
                if isinstance(s, ast.Subscript) and isinstance(s.slice, ast.Tuple) for k in s.slice.elts}
    return sorted({k.lineno for k in ast.walk(baum)
                   if isinstance(k, ast.Constant) and k.value is Ellipsis and id(k) not in im_index})


def _titelzeile(task):
    """Die Ueberschrift einer Aufgabe, mit ihrer Nummer davor (seit dem 27.11.2026; vorher stand die
    Nummer nirgends in der Oberflaeche). Die Nummer steht in einem eigenen `<span>`, damit
    `scripts/korpus_titel.py` den Titel ohne sie lesen kann; Hinweise anderer Aufgaben verweisen
    auf sie („die Schleife aus Aufgabe 6.3“)."""
    anker = "aufgabe-" + task.id.replace(".", "-")
    return (f'<h2 class="aufgabe-titel" id="{anker}"><span class="aufgabe-nr">{html.escape(task.id)}</span> '
            f'{html.escape(task.titel)}</h2>')


def _text(task):
    """Der Aufgabentext im Format „Frage, Gerüst, Auflösung“ (Pilot vom 26.11.2026, seit dem
    27.11.2026 fuer alle 115 Aufgaben): Titel, Frage, Skriptverweis. Was gebraucht wird, steht im
    Geruest im Editor; was geprueft wird, sagt der Grader erst, wenn etwas nicht stimmt; die Pointe
    steht in der Auflösung. Der Skriptverweis steht seit dem 27.11.2026 hier und nicht mehr dort
    (`_aufloesung`): wer festhaengt, findet die Stelle im Skript schon vor dem Bestehen.

    Der alte Textpfad (Lernziel, Motivation, „Gegeben:“, „Definiere:“, Signatur, der Hinweis zum
    Optimizer) ist am 27.11.2026 entfernt: keine Aufgabe benutzte ihn mehr.
    Wer ihn sucht, findet ihn in der Geschichte vor diesem Datum. Eine Aufgabe ohne Geruest bricht
    jetzt hier ab statt still im alten Format zu erscheinen; `scripts/pruefe_aufgabentexte.py`
    (Regel 0) sagt es schon beim Bauen.

    Drei Leser haengen an der Form der ersten Zeile (`<h2 class="aufgabe-titel">`):
    `scripts/korpus_titel.py` (Beschreibungen, llms.txt), `scripts/aufgabenbuch.py` (`ohne_kopf`)
    und die Gestaltung in `frontend/src/css/main.scss` (`.aufgabe-titel`)."""
    if not task.vorlage:
        raise ValueError(f"Aufgabe {task.id} hat kein Geruest (`vorlage`); das alte Textformat gibt es "
                         "seit dem 27.11.2026 nicht mehr.")
    zeilen = [_titelzeile(task), "", task.aufgabe.strip()]
    if task.skript:
        zeilen += ["", _skriptzeile(task)]
    return "\n".join(zeilen)


def _hinweis_fuer(fehler: str) -> str:
    if "ist None" in fehler or "NoneType" in fehler:
        return fehler + "\n\nTipp: Haben Sie `requires_grad=True` gesetzt und `.backward()` aufgerufen?"
    if "Shape" in fehler:
        return fehler + "\n\nTipp: Prüfen Sie die Achsen (`dim=`), `keepdim=True` und ob die Batch-Achse vorn steht."
    if re.search(r"` (fehlt|fehlen)\b", fehler):
        # „den Namen" und nicht „die Variable": fehlen kann auch eine Funktion (`relu fehlt oder ist
        # nicht aufrufbar`), und mehrere auf einmal (`w und acc fehlen`).
        #
        # Nur ein Name in Backticks direkt vor „fehlt". Bis zum 19.11.2026 genuegte das Wort: die
        # Meldung „Alle Werte weichen um denselben Faktor ab: fehlt eine Normierung …?" bekam den
        # Tipp zur Gross- und Kleinschreibung angehaengt (Strang A, Runde 2, Persona G bei 1.6).
        return fehler + "\n\nTipp: Gesucht wird genau diese Schreibweise, Groß- und Kleinschreibung zählt."
    return fehler


class EiDLStep(Step):
    """Generischer Step: Namensraum vorbereiten, Lösung gegen die NumPy-Referenz prüfen."""
    task = None

    @classmethod
    def setup_namespace(cls, namespace):
        namespace.setdefault("torch", torch)
        namespace.setdefault("np", np)
        # Tensoren statt NumPy: der Studierendencode soll mit den Daten rechnen, nicht sie erst
        # umwandeln (13.11.2026). Der Grader bekommt `make_data()` weiter in NumPy.
        namespace.update(als_tensoren(namespace, cls.task.make_data()))

    @classmethod
    def pre_run(cls, runner):
        cls.setup_namespace(runner.console.locals)

    def erlaubt_unbenutzt(self):
        # Genau die Namen aus der Zeile „Definiere: …" -- der Grader liest sie hinterher aus dem
        # Namensraum, also sind sie benutzt, auch wenn der Studierendencode sie nie wieder liest.
        # Dazu `torch` und `np`: die stellt die Umgebung, ein `import torch` ist also nie ein Versehen.
        return frozenset(_gesucht(self.task)) | {"torch", "np", "numpy"}

    def check(self):
        ergebnis = self._pruefe()
        if ergebnis is not True:
            # Steht noch eine Lücke im Code, ist jede andere Meldung eine Folge davon.
            zeilen = _luecken(getattr(self, "input", "") or "")
            if zeilen:
                wo = (f"Zeile {zeilen[0]}" if len(zeilen) == 1 else
                      "den Zeilen " + " und ".join(", ".join(map(str, zeilen)).rsplit(", ", 1)))
                return dict(passed=False, messages=[f"Im Code steht in {wo} noch `...`: Dort fehlt noch etwas."])
        return ergebnis

    def _pruefe(self):
        task, ns = self.task, self.console.locals
        abbruch = getattr(self.console, "abbruch", None)
        if abbruch:
            # Ist das Programm abgebrochen, ist jede Meldung des Graders eine Folge davon und
            # zeigt in die falsche Richtung („`h` fehlt", „Groß- und Kleinschreibung zählt").
            # Gesehen in Strang A, Runde 2 (19.11.2026), bei 1.3 (zweimal) und 2.1.
            typ, zeile = abbruch
            wo = f"in Zeile {zeile} " if zeile else ""
            return dict(passed=False, messages=[
                f"Ihr Programm ist {wo}mit `{typ}` abgebrochen, bevor etwas geprüft werden konnte. "
                "Was danach kommt, ist nicht gelaufen. Woran es lag, steht in der Fehlermeldung in der "
                "Ausgabe."])
        try:
            if task.check is not None:
                task.check(ns, task.make_data())
            elif task.ref is not None:
                for name, want in task.ref(task.make_data()).items():
                    if name not in ns:
                        raise AssertionError(f"Variable `{name}` fehlt")
                    if _noch_luecke(ns[name]):
                        raise AssertionError(f"Bei `{name}` steht noch `...`: Dort fehlt noch etwas.")
                    assert_close(name, ns[name], want, task.rtol, task.atol)
        except AssertionError as e:
            return dict(passed=False, messages=[_hinweis_fuer(str(e) or "Noch nicht richtig.")])
        except KeyError as e:
            # Eine eigene Pruefung, die `ns["x"]` liest, ohne vorher `gefordert` zu fragen. Bis zum
            # 19.11.2026 kam das als „Das Ergebnis lässt sich nicht prüfen: KeyError: 'result'" auf
            # die Seite -- bei 0.4, 0.9, 6.10 und 8.2, sobald ein verlangter Name fehlte. Der Grader
            # weiss in dem Moment genau, was fehlt; dann soll er es auch sagen.
            name = e.args[0] if e.args else "?"
            return dict(passed=False, messages=[_hinweis_fuer(
                f"`{name}` fehlt: Ihr Code muss diesen Namen anlegen, er wird danach ausgelesen.")])
        except Exception as e:  # noqa: BLE001 – Fehler im Prüfen, z. B. falscher Typ
            return dict(passed=False, messages=[f"Das Ergebnis lässt sich nicht prüfen: `{type(e).__name__}: {e}`"])
        return True


def _hints(task):
    # Gestufte Hinweise zuerst (Denkanstoß vor Technik).
    #
    # Mit `hinweiskette` (Strang A, 19.11.2026) fuehrt die Kette bis an die Loesung heran: die
    # eigenen Hinweise enden bei einem Geruest mit einer Luecke. Die Loesung selbst haengt hier
    # NICHT dran -- jeder Schritt hat sie schon, „Lösung zeigen" deckt die Musterloesung nach den
    # Hinweisen Stueck fuer Stueck auf. Der erste Entwurf haengte sie trotzdem als fuenfte Stufe an
    # und wiederholte damit dieselbe Datei ein zweites Mal in jeder Kapiteldatei (sinnlos: die
    # Musterloesung laesst sich am Ende ohnehin aufdecken).
    #
    # Bis zum 27.11.2026 bekam eine Aufgabe ohne Kette hier einen generierten Hinweis
    # („Benötigte Operationen: …“). Seit alle eine Kette haben, ist das weg (siehe `_text`).
    return list(task.hinweise or [])


def step_name(task):
    """Der Name, unter dem die Aufgabe im Frontend ankommt -- die Brücke von der Korpus-id zu pages.json.

    Die Moderation (`?mod=1`) findet die Felder einer Aufgabe über genau diesen Namen; deshalb steht die
    Regel hier einmal und nicht zweimal.
    """
    return "aufgabe_" + task.id.replace(".", "_")


def sichtbare_tasks(welt=None):
    """Die Aufgaben, aus denen wirklich Steps werden: die einer Welt, oder alle."""
    return [t for t in TASKS if welt is None or t.welt == welt]


def make_page(module_name, welt, titel, final_text):
    """Erzeugt eine Page-Klasse mit allen Aufgaben einer Welt im Modul `module_name`."""
    attrs = {"__module__": module_name, "title": titel, "final_text": final_text}
    for task in sichtbare_tasks(welt):
        name = step_name(task)
        gesucht = _gesucht(task)
        anforderung = ("Definiere " + ", ".join(f"`{g}`" for g in gesucht) + ".") if gesucht else \
            "Löse die Aufgabe wie im Text beschrieben."
        if task.vorlage:
            anforderung = "Ersetzen Sie im Editor jedes `...` und führen Sie den Code aus."
        attrs[name] = type(name, (EiDLStep,), dict(
            __module__=module_name, __doc__=_text(task), task=task, program=task.torch, hints=_hints(task),
            requirements=anforderung, auto_translate_program=False,
            vorlage=task.vorlage, aufloesung=_aufloesung(task) if task.vorlage else ""))
    slug = "EiDL_" + re.sub(r"\W+", "_", welt).strip("_")
    return type(slug, (Page,), attrs)


_ = to_np
