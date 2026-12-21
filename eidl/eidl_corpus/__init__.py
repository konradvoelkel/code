"""EiDL-Aufgabenkorpus für die interaktive Übungsplattform.

Jede Aufgabe (``Task``) ist ein kleiner, automatisch prüfbarer Coding-Step im Stil eines
Natural-Number-Game-Levels. Sie trägt

* Metadaten: Welt (Kapitelblock), Quelle (Blatt/Skript/Fragenkatalog), Lernziel, benötigte Ops,
  Ein-/Ausgabe-Signatur für den Grader;
* studierendensichtbaren Text: ``motivation``, ``skript`` und gestufte ``hinweise`` -- optional,
  damit eine Welt überarbeitet sein kann, während die nächste noch den generierten Text trägt;
* ``setup``: deterministische NumPy-Eingaben, die als globale Variablen in den Studierendencode kommen;
* ``ref``: die erwarteten Werte, **unabhängig** in reinem NumPy berechnet (Orakel, läuft auch in Pyodide);
* ``torch``: die Musterlösung in PyTorch, so, wie Studierende sie schreiben würden;
* ``check``: optional eine eigene Prüfung (z. B. für Trainingsaufgaben, wo nur „Loss sinkt“ zählt).

Der Grader führt den Code per ``exec`` aus (wie futurecoder) und vergleicht die Variablen, die ``ref``
liefert, per ``np.allclose`` mit den Werten im Namensraum des Studierendencodes.
"""
from __future__ import annotations

import dataclasses
from typing import Any, Callable

import html
import numpy as np

@dataclasses.dataclass
class Task:
    id: str
    welt: str
    titel: str
    quelle: str
    lernziel: str
    ops: list[str]
    signatur: str
    torch: str
    ref: Callable[[dict], dict] | None = None
    setup: Callable[[np.random.Generator], dict] | None = None
    check: Callable[[dict, dict], None] | None = None
    # Die drei folgenden Felder sind das, was Studierende lesen (die darüber sind Metadaten für
    # Grader und Inventar). Fehlen sie, setzt `core/eidl_steps.py` den Text wie bisher aus
    # Lernziel, Daten und Signatur zusammen -- eine Welt kann also überarbeitet sein und die
    # nächste noch nicht.
    motivation: str = ""     # zwei bis drei Sätze: wozu ist das gut, wo kommt es wieder vor
    aufgabe: str = ""        # ein Satz im Imperativ: was ist zu tun. Das Lernziel sagt, was man danach
                             # weiß, die Motivation, wozu -- aber bis zum 13.11.2026 sagte kein Feld,
                             # was zu tun ist. 54 von 113 Seiten stellten nur eine Tatsache fest.
    gegeben: str = ""        # was vorliegt, wenn `setup` nichts injiziert (Usability-Durchgang 001:
                             # ohne diese Zeile sagt die Aufgabe gar nicht, womit man arbeitet)
    skript: str = ""         # Verweis ins Skript (Kapitel und Abschnitt, keine Seitenzahl)
    hinweise: list[str] | None = None   # gestuft, vom Denkanstoß zur Technik (siehe `hinweiskette`)
    # Seit Strang A, Runde 1 (19.11.2026): die Hinweise FUEHREN BIS ZUR LOESUNG -- # „nach und nach relativ großzügige Tipps". Die alte Regel stand eine Zeile darueber und hiess
    # „nie die Lösung"; sie gilt fuer Aufgaben, deren Kette noch nicht ueberarbeitet ist. Steht hier
    # `True`, dann ist `hinweise` die ganze Kette bis zu einem Geruest mit einer Luecke; danach
    # deckt „Lösung zeigen" die Musterloesung auf, die jeder Schritt ohnehin hat. (Der erste
    # Entwurf haengte sie zusaetzlich als Hinweis an -- doppelt, und in jeder Kapiteldatei ein
    # zweites Mal.) Dazu faellt fuer diese Aufgabe die Zeile „Signatur:" im Text weg:
    # sie war Grader-Werkzeug (Überarbeitungsplan §0.2) und hat zwei Personas in die Irre
    # gefuehrt (0.10 nannte eine Funktion, die die Aufgabe gar nicht verlangt).
    hinweiskette: bool = False
    # Das Format seit dem Pilot vom 26.11.2026 (Maßstab für Aufgabentexte): Frage, Gerüst,
    # Auflösung. Steht `vorlage` da, ist `aufgabe` die Frage (zwei bis vier Saetze, Absaetze durch
    # Leerzeilen), `vorlage` der Code, der beim Betreten der Aufgabe im Editor steht (die Luecken
    # sind `...`), und `aufloesung` das, was erst nach dem Bestehen erscheint. `motivation`,
    # `gegeben` und die Zeile „Definiere:“ fallen dann aus dem Text; der Skriptverweis wandert in
    # die Auflösung.
    vorlage: str = ""
    aufloesung: str = ""
    rtol: float = 1e-4
    atol: float = 1e-5

    def make_data(self) -> dict:
        if self.setup is None:
            return {}
        rng = np.random.default_rng(_stable_seed(self.id))
        return {k: (v.astype(np.float32) if isinstance(v, np.ndarray) and v.dtype == np.float64 else v)
                for k, v in self.setup(rng).items()}


def _stable_seed(s: str) -> int:
    import zlib
    return zlib.crc32(s.encode())


TASKS: list[Task] = []


def T(**kw) -> Task:
    t = Task(**kw)
    assert all(t.id != o.id for o in TASKS), f"doppelte id {t.id}"
    TASKS.append(t)
    return t


# ---------- Hilfen für Vergleiche ----------

def to_np(v: Any) -> Any:
    """Tensor, Zahl, Liste … → NumPy (rekursiv für Tupel/Listen von Tensoren)."""
    if v is None:
        return None
    if hasattr(v, "detach") and hasattr(v, "numpy") and type(v).__module__.startswith("torch"):
        return v.detach().cpu().numpy()
    if hasattr(v, "numpy") and not isinstance(v, np.ndarray):
        return np.asarray(v.numpy())
    if isinstance(v, (list, tuple)) and any(hasattr(x, "numpy") for x in v):
        return np.asarray([to_np(x) for x in v])
    return np.asarray(v)


# ---------- Die Rückmeldung beim Scheitern (Grader-Durchgang 002) ----------
#
# Bis zum 19.11.2026 lautete sie `proj: [-0.1631 0.0338 -0.0257] ≠ erwartet [-0.1631 0.0338
# -0.0257]`. Zwei Fehler in einer Zeile, und beide über den ganzen Korpus nachgezählt:
#
# * **Sie zeigte die Lösung.** Wer sie abtippte, tat genau das, wozu die Zeile einlud.
# * **Und der gezeigte Wert fiel durch die Prüfung, die ihn gezeigt hatte.** Gedruckt wurde mit
#   4 Nachkommastellen, also bis zu 5·10⁻⁵ Rundungsfehler; geprüft mit `1e-5 + 1e-4·|w|`, und das
#   ist für alles mit |w| < 0,4 kleiner. Bei 24 von 90 Aufgaben mit Referenzwerten fiel der
#   gedruckte Wert durch -- und weil beide Seiten gleich gerundet wurden, stand zweimal dieselbe
#   Zahl mit einem „≠" dazwischen.
#
# Jetzt sagt die Meldung, WORIN der Unterschied besteht: Form, wie viele Stellen, wo die größte
# Abweichung steckt und -- nur, wenn es knapp ist -- wie groß sie ist, verglichen mit der Schranke.
# Dazu ein Muster, wenn eines erkennbar ist (abgetippt, ein gemeinsamer Faktor, ein Vorzeichen, ein
# Versatz, transponiert, nur wenige Stellen). Der Erwartungswert steht nirgends darin, und
# `tests/test_rueckmeldung.py` hält das über alle Aufgaben fest.
#
# Warum die Abweichung nur bei KNAPPEN Fällen als Zahl erscheint: wer seinen eigenen Wert kennt
# und die Abweichung liest, kennt den Erwartungswert bis aufs Vorzeichen. Bei einem knappen Fall
# ist das gleichgültig -- dann ist die Rechnung richtig und es geht um Genauigkeit, und genau
# dafür braucht man die Zahl. Bei einem groben Fehler wäre sie die Lösung durch die Hintertür.

KNAPP = 100   # bis zum Hundertfachen der Schranke gilt eine Abweichung als knapp


def _zahl(x: float, stellen: int) -> str:
    """`2,8·10⁻⁵` statt `2.8e-05`: eine Zahl in einem Satz, nicht in Code. `stellen` = geltende."""
    if x == 0:
        return "0"
    kurz = f"{x:.{stellen}g}"
    if "e" not in kurz and abs(x) >= 1e-3:
        return kurz.replace(".", ",")
    mantisse, exponent = f"{x:.{max(stellen - 1, 0)}e}".split("e")
    if "." in mantisse:
        mantisse = mantisse.rstrip("0").rstrip(".")
    hoch = str(int(exponent)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return f"{mantisse.replace('.', ',')}·10{hoch}"


def _zwei_zahlen(a: float, b: float, ab: int = 1) -> tuple[str, str]:
    """Abweichung und Schranke so genau, dass sie sich UNTERSCHEIDEN.

    Sonst stünde wieder dieselbe Zahl zweimal da -- „um 2,6·10⁻⁵, erlaubt sind 2,6·10⁻⁵" ist der
    alte Widerspruch in neuer Kleidung (Regel 1 aus dem Grader-Durchgang 002).
    """
    # `ab`: mit wie vielen geltenden Stellen es losgeht. Fuer Abweichung gegen Schranke genuegt eine
    # (es geht um die Groessenordnung); zwei FUNKTIONSWERTE brauchen mehr -- „-1·10¹" fuer -14 war
    # der erste Entwurf von `wie_erwartet`, und der ist eine falsche Zahl, keine gerundete.
    # Was kleiner ist als 5·10⁻⁷, ist hier 0: „2·10⁻²⁸" ist Rechenrauschen und keine Auskunft.
    a, b = (0.0 if abs(a) < 5e-7 else a), (0.0 if abs(b) < 5e-7 else b)
    for stellen in range(ab, 8):
        sa, sb = _zahl(a, stellen), _zahl(b, stellen)
        if sa != sb:
            return sa, sb
    return _zahl(a, 8), _zahl(b, 8)


def _stelle(index: tuple) -> str:
    return f"`{index[0]}`" if len(index) == 1 else "`(" + ", ".join(str(i) for i in index) + ")`"


def _abgetippt(g: np.ndarray, w: np.ndarray) -> str | None:
    """Gleicht der Wert dem erwarteten, auf k Stellen gerundet? Dann ist er abgetippt.

    Gesucht wird nach Nachkommastellen und nach geltenden Stellen. Eine Rechnung trifft eine
    gerundete Zahl nicht an JEDER Stelle zufällig -- bei EINER Zahl aber schon eher: wer 0,5
    herausbekommt, wo 0,5003 verlangt ist, hat sich verrechnet und nichts abgetippt. Darum gilt
    bei einer einzelnen Zahl erst ab drei Nachkommastellen bzw. vier geltenden Stellen als
    abgetippt, was so aussieht. Eine falsche Beschuldigung ist schlimmer als keine; genau das
    war der Fehler des Lints (Regel 3).
    """
    # Und: die k-te Stelle muss etwas SAGEN. 0,5003 auf drei Stellen ist 0,500 -- dieselbe Zahl
    # wie auf eine Stelle, und wer 0,5 hat, hat damit nicht drei Stellen abgetippt. Gezaehlt wird
    # ein k nur, wenn die Rundung auf k Stellen anders ausfaellt als auf k-1.
    toleranz = 1e-6 + 1e-6 * np.abs(w)
    einzeln = w.size == 1
    if not np.all(np.isfinite(w)):
        return None
    # Gerechnet und nicht ueber `float(f"{x:.{k}e}")` je Eintrag: `np.vectorize` darum meldete
    # unter numpy 2.4 ein „invalid value" fuer ein ganz gewoehnliches Bildfeld (Aufgabe 1.3,
    # 32 x 784 Werte), und in Pyodide waeren es 25 000 Zeichenketten je Stufe.
    with np.errstate(divide="ignore", invalid="ignore"):
        stelle = np.where(w != 0, np.floor(np.log10(np.abs(np.where(w != 0, w, 1.0)))), 0.0)
    def geltend(k):
        faktor = 10.0 ** (k - 1 - stelle)
        return np.round(w * faktor) / faktor
    for k in range(3 if einzeln else 1, 7):
        gerundet = np.round(w, k)
        if np.all(np.abs(g - gerundet) <= toleranz) and not np.array_equal(gerundet, np.round(w, k - 1)):
            return f"{k} Nachkommastellen"
    for k in range(4 if einzeln else 2, 7):
        gerundet = geltend(k)
        if np.all(np.abs(g - gerundet) <= toleranz) and not np.array_equal(gerundet, geltend(k - 1)):
            return f"{k} geltende Stellen"
    return None


def _muster(g: np.ndarray, w: np.ndarray, ueber: np.ndarray) -> list[str]:
    """Was die Abweichung verrät, ohne den Erwartungswert zu verraten."""
    saetze = []
    gerundet = _abgetippt(g, w)
    if gerundet:
        saetze.append(
            f"Die Werte gleichen dem Ergebnis, auf {gerundet} gerundet – das sieht nach "
            "**abgetippten Zahlen** aus, nicht nach einer Rechnung. Geprüft wird genauer, als "
            "irgendeine gedruckte Zahl zeigt: Rechnen Sie das Ergebnis im Code aus, statt Zahlen einzusetzen.")
        return saetze
    if g.size >= 2:
        traeger = np.abs(w) > 1e-8
        if traeger.sum() >= 2:
            r = g[traeger] / w[traeger]
            m = float(np.mean(r))
            if np.all(np.abs(r - m) <= 1e-3 * max(abs(m), 1e-12)) and abs(m - 1) > 1e-3:
                if abs(m + 1) <= 1e-3:
                    saetze.append("Alle Werte haben das **falsche Vorzeichen**, der Betrag stimmt.")
                elif abs(m) > 1e-12:
                    saetze.append(f"Alle Werte weichen um **denselben Faktor** ab (etwa {_zahl(m, 3)}): "
                                  "fehlt eine Normierung, ein Mittelwert statt einer Summe, ein Vorfaktor?")
                return saetze
        d = g - w
        if np.all(np.abs(d - d.flat[0]) <= 1e-6 + 1e-4 * np.abs(w)) and abs(float(d.flat[0])) > 1e-6:
            saetze.append("Alle Werte sind um **denselben Betrag verschoben**: fehlt ein Bias, "
                          "oder ist einer zu viel?")
            return saetze
    if g.ndim == 2 and g.shape[0] == g.shape[1] and g.shape[0] > 1 \
            and np.allclose(g, w.T, rtol=1e-4, atol=1e-5):
        saetze.append("Das Ergebnis ist **transponiert**: Zeilen und Spalten sind vertauscht.")
        return saetze
    n, k = g.size, int(ueber.sum())
    if n >= 4 and k <= max(1, n // 10):
        saetze.append("Nur wenige Stellen weichen ab: eine Achse, ein Index oder ein Randfall?")
    return saetze


def assert_close(name: str, got: Any, want: Any, rtol: float, atol: float) -> None:
    g, w = to_np(got), np.asarray(want)
    if g is None:
        raise AssertionError(f"`{name}` ist None")
    if g.shape != w.shape:
        # Die Form zu nennen verrät nichts, was nicht schon in der Aufgabe steht – und eine
        # falsche Form ist die häufigste echte Ursache.
        raise AssertionError(f"`{name}`: Shape {g.shape}, erwartet {w.shape}")
    form = f"die richtige Form `{g.shape}`" if g.shape else "die richtige Form (eine Zahl)"
    if w.dtype == bool or g.dtype == bool:
        falsch = g.astype(bool) != w.astype(bool)
        if not falsch.any():
            return
        erste = np.unravel_index(int(np.argmax(falsch)), falsch.shape) if falsch.shape else ()
        raise AssertionError(
            f"`{name}` hat {form}, aber {int(falsch.sum())} von {falsch.size} Einträgen sind falsch"
            + (f", der erste an Stelle {_stelle(erste)}." if erste else "."))
    gf, wf = g.astype(np.float64), w.astype(np.float64)
    if not np.all(np.isfinite(gf)):
        kaputt = int((~np.isfinite(gf)).sum())
        raise AssertionError(
            f"`{name}` enthält `nan` oder `inf` an {kaputt} von {gf.size} Stellen. Das kommt fast immer "
            "von einer Division durch null, einem `log` von null oder einer Rechnung, die überläuft.")
    abweichung = np.abs(gf - wf)
    schranke = atol + rtol * np.abs(wf)
    ueber = abweichung > schranke
    if not ueber.any():
        return
    # Die Stelle, die am weitesten über IHRER Schranke liegt – nicht die mit der größten
    # absoluten Abweichung, denn die Schranke wächst mit dem Wert.
    i = int(np.argmax(abweichung / schranke))
    wo = np.unravel_index(i, gf.shape) if gf.shape else ()
    a, s = float(abweichung.flat[i]), float(schranke.flat[i])
    knapp = a <= KNAPP * s
    if gf.size == 1:
        if knapp:
            za, zs = _zwei_zahlen(a, s)
            text = f"`{name}` ist knapp daneben: um {za}, erlaubt sind {zs}."
        else:
            text = f"`{name}` stimmt noch nicht: die Abweichung ist mehr als {KNAPP}-mal so groß wie erlaubt."
    else:
        text = f"`{name}` hat {form}, weicht aber an {int(ueber.sum())} von {gf.size} Stellen ab."
        if knapp:
            za, zs = _zwei_zahlen(a, s)
            text += f" Am stärksten an Stelle {_stelle(wo)} um {za}, erlaubt sind {zs} – das ist knapp."
        else:
            text += (f" Am stärksten an Stelle {_stelle(wo)}, und dort mehr als {KNAPP}-mal so stark "
                     "wie erlaubt.")
    saetze = _muster(gf, wf, ueber)
    raise AssertionError(" ".join([text] + saetze))


# ---------- Hilfen für Prüfungen, die nachrechnen ----------
# Grader-Durchgang 001 (13.11.2026): zwölf Prüfungen glaubten einer gemeldeten
# Kennzahl, also bestand `acc = 1.0`. Eine Prüfung soll die Zahl aus dem nachrechnen, was der Code
# hinterlassen hat -- im Zweifel, indem der Grader das Modell selbst mit eigenen Eingaben aufruft.

def tensor_wie(ns: dict, a: Any):
    """Tensor aus dem `torch` des Studierendencodes, damit der Grader eigene Eingaben schicken kann."""
    if "torch" not in ns:
        raise AssertionError("Im Namensraum steht kein `torch`.")
    return ns["torch"].tensor(np.asarray(a, dtype=np.float32))


def als_tensoren(ns: dict, daten: dict) -> dict:
    """Die Aufgabendaten so, wie sie im Namensraum der Studierenden liegen: als `torch`-Tensor.
    `make_data()` bleibt NumPy, damit rechnet der Grader.

    Vorher lag dort das NumPy-Array, und 47 der 48 Aufgaben mit Daten begannen mit
    `torch.tensor(...)`. Der Vorspann war die Regel, nicht die Ausnahme (13.11.2026, Usability).
    Nicht-Arrays (Skalare, Tupel) bleiben, wie sie sind.
    """
    if "torch" not in ns:
        return dict(daten)
    mach = ns["torch"].tensor
    return {k: (mach(_wie_torch(v)) if isinstance(v, np.ndarray) else v) for k, v in daten.items()}


def _wie_torch(v: np.ndarray) -> np.ndarray:
    """Die dtypes, die `torch.tensor` aus Python-Zahlen machen wuerde: Kommazahlen float32,
    ganze Zahlen int64.

    Seit dem echten PyTorch im Browser (20.11.2026) zaehlt das doppelt. NumPy legt Kommazahlen als
    float64 an, und `torch.tensor` uebernimmt das -- `nn.Linear` (float32) scheitert dann an `X`.
    Und unter WebAssembly (wasm32) sind NumPys ganze Zahlen int32: `one_hot`, `CrossEntropyLoss`
    und `nn.Embedding` verlangen aber int64 und brachen in Pyodide mit `RuntimeError` ab
    (1.12, 3.9, 7.7, 8.6), waehrend dieselben Loesungen auf dem Rechner bestanden.
    """
    if v.dtype.kind == "f":
        return v.astype(np.float32)
    if v.dtype.kind in "iu":
        return v.astype(np.int64)
    return v


def nachgerechnet(gemeldet: Any, wert: float, name: str, rtol: float = 0.0, atol: float = 1e-6) -> float:
    """Die gemeldete Kennzahl muss zu der passen, die der Grader selbst ausrechnet."""
    g = float(to_np(gemeldet))
    grenze = atol + rtol * abs(wert)
    if abs(g - wert) > grenze:
        # So viele Stellen, dass die GEZEIGTE Zahl die eigene Pruefung besteht (Regel 1 aus
        # Grader-Durchgang 002). Bis zum 19.11.2026 stand hier `:.4f` bei `atol=1e-6`: wer bei `acc`
        # die gezeigten 0.8333 uebernahm, fiel durch dieselbe Pruefung, die sie gezeigt hatte.
        # Die Zahl selbst darf dastehen -- sie ist aus dem Ergebnis des Studierendencodes
        # nachgerechnet, nicht aus der Musterloesung.
        stellen = next((k for k in range(4, 17) if abs(float(f"{wert:.{k}g}") - wert) <= grenze / 2), 17)
        raise AssertionError(
            f"`{name}` ist {g:.{stellen}g}. Aus dem, was Ihr Code hinterlassen hat, ergibt sich "
            f"{wert:.{stellen}g}. Die Zahl muss zu Ihrem eigenen Ergebnis passen.")
    return wert


def linear_vorhersage(w: Any, X: Any, n: int) -> np.ndarray:
    """Vorhersage eines linearen Klassifikators mit Bias-Trick: 1, wo x·w > 0 ist."""
    wv = to_np(w)
    if wv is None:
        raise AssertionError("`w` ist None.")
    wv = wv.astype(np.float64).reshape(-1)
    if wv.shape != (n,):
        raise AssertionError(
            f"`w` hat {wv.shape[0]} Einträge, erwartet werden {n}. Vorn an die Datenmatrix gehört eine Spalte "
            f"aus Einsen, dann hat w einen Eintrag mehr als X Spalten.")
    Xb = np.hstack([np.ones((len(X), 1)), np.asarray(X, dtype=np.float64)])
    return (Xb @ wv > 0).astype(np.float64)


def gefordert(ns: dict, *namen: str) -> None:
    """Prüft, dass der Grader findet, was er zum Nachrechnen braucht -- Meldung statt KeyError.

    Bis zum 19.11.2026 hiess es hier „`w, acc` fehlt im Namensraum. Der Grader rechnet die Kennzahl
    nach" -- Einzahl bei zwei Namen, ein Wort („Namensraum"), das die Persona aus Strang A nicht
    kannte, und „Kennzahl" auch dort, wo der fehlende Name `paare` oder `z_shape` heisst.
    """
    fehlend = [n for n in namen if n not in ns]
    if fehlend:
        liste = " und ".join(", ".join(f"`{n}`" for n in fehlend).rsplit(", ", 1))
        verb = "fehlt" if len(fehlend) == 1 else "fehlen"
        raise AssertionError(
            f"{liste} {verb}: Ihr Code muss {'diesen Namen' if len(fehlend) == 1 else 'diese Namen'} anlegen. "
            f"Damit wird nachgerechnet, darum genügt es nicht, ein Ergebnis hinzuschreiben.")


def aufrufbar(ns: dict, name: str, wofuer: str):
    """Holt ein Objekt, das der Grader selbst aufrufen will, mit einer Meldung statt eines KeyError."""
    if name not in ns or not callable(ns[name]):
        raise AssertionError(
            f"`{name}` fehlt oder ist keine Funktion. Die Prüfung {wofuer}; ein hingeschriebenes Ergebnis "
            f"genügt darum nicht.")
    return ns[name]


# ---------- Hilfen für Prüfungen, die die Funktion der Studierenden selbst aufrufen ----------
# Entscheidung 3 aus GRADER_001 (13.11.2026): das Muster von 0.3. Der Grader wählt die Eingaben, also
# gibt es keine feste Antwort, die man hinschreiben könnte -- und die Aufgabe wird dort geprüft, wo ihr
# Lernziel sitzt (5.4 rechts der Stützstellen, 5.7 rechts aller Knicke, 5.6 an der Kante selbst).


def fehlertext(e: BaseException) -> str:
    """Text einer Exception aus Studierendencode, sicher fuer die Rueckmeldung auf der Seite.

    Der Weg einer Grader-Meldung: hier -> core/eidl_steps.py -> core/checker.py
    (`highlighted_markdown`) -> App.js `dangerouslySetInnerHTML`. Markdown reicht rohes HTML
    unveraendert durch, also muss der Text hier escaped werden. Sonst setzt ein selbst geworfener
    Fehler HTML in die Seite: `<script>` und `onerror=` faengt die CSP ab, aber
    `<meta http-equiv=refresh>` leitet den Tab auf eine fremde Adresse um, und dagegen hat sie
    kein Mittel (Audit 13.11.2026, im Browser gemessen).

    Zugleich ein schlichter Darstellungsfehler: eine Meldung mit `<` verschluckt der Browser
    heute als unbekanntes Element, der Studierende sieht sie gar nicht.

    Text *in* Backticks ist schon sicher, den escaped Markdown selbst (gemessen). Diese Funktion
    ist fuer den Text ausserhalb.
    """
    return html.escape(f"{type(e).__name__}: {e}")


def ruft(ns: dict, name: str, wofuer: str, *eingaben) -> np.ndarray:
    """Ruft `name` mit Eingaben des Graders auf und gibt NumPy zurück."""
    fn = aufrufbar(ns, name, wofuer)
    args = [tensor_wie(ns, a) for a in eingaben]
    try:
        y = fn(*args)
    except AssertionError:
        raise
    except Exception as e:  # noqa: BLE001 -- der Fehler gehört als Rückmeldung auf die Seite
        raise AssertionError(f"`{name}(...)` bricht bei der Prüfung mit eigenen Eingaben ab: "
                             f"{fehlertext(e)}") from None
    arr = to_np(y)
    if arr is None:
        raise AssertionError(f"`{name}(...)` gibt None zurück.")
    return np.asarray(arr).astype(np.float64)


def _als_wert(x: Any) -> str:
    """Eine Eingabe in PYTHON-Schreibweise: sie steht in einem Aufruf, `produkt(1.5, -1)`. Mit
    deutschem Dezimalkomma hiesse das `produkt(1,5, -1)` -- drei Argumente."""
    x = np.asarray(x, dtype=np.float64).reshape(-1)
    return f"{float(x[0]):.6g}" if x.size == 1 else "(" + ", ".join(f"{float(v):.6g}" for v in x) + ")"


def _eingabe_bei(eingabe: Any, i: int, n: int) -> str | None:
    """Die Eingabe des Graders an Stelle `i`, wenn sie sich der Ausgabe zuordnen laesst."""
    teile = eingabe if isinstance(eingabe, tuple) else (eingabe,)
    if eingabe is None or any(np.asarray(e).shape[:1] != (n,) for e in teile):
        return None
    return ", ".join(_als_wert(np.asarray(e)[i]) for e in teile)


def wie_erwartet(got: np.ndarray, want: Any, name: str, wo: str, atol: float = 1e-4,
                 eingabe: Any = None) -> None:
    """Vergleicht, was die Funktion geliefert hat, mit dem, was der Grader selbst ausgerechnet hat.

    Den Erwartungswert zu nennen ist HIER richtig, anders als in `assert_close`: die Eingabe waehlt der
    Grader, die Studierende schreibt eine Funktion, also gibt es keine Antwort zum Abtippen. Was die
    Meldung bis zum 19.11.2026 nicht tat (Grader-Durchgang 002, Nachtrag): sie sagte „an Stelle 0"
    und nicht, WELCHE Eingabe dort lag -- mit der kann man nachrechnen, mit einer Stellennummer
    nicht. Und sie druckte mit vier Stellen bei einer Schranke von 10⁻⁴, also konnte vor und nach
    „erwartet" dieselbe Zahl stehen (Regel 1).
    """
    want = np.asarray(want, dtype=np.float64)
    if got.shape != want.shape:
        raise AssertionError(
            f"`{name}` gibt Shape {got.shape}, erwartet {want.shape}. Geprüft wird mit eigenen Eingaben, "
            f"und die Ausgabe muss zu ihnen passen.")
    i = int(np.argmax(np.abs(got - want)))
    if abs(got.flat[i] - want.flat[i]) > atol:
        g, w = _zwei_zahlen(float(got.flat[i]), float(want.flat[i]), ab=3)
        ein = _eingabe_bei(eingabe, i, got.size)
        bei = f"bei `{name}({ein})`" if ein is not None else f"an Stelle {i}"
        raise AssertionError(f"`{name}` {wo}: {bei} kommt {g} heraus, erwartet {w}.")


def linear_wie(ns: dict, ein: int, aus: int, seed: int = 7):
    """Lineare Schicht aus dem `torch` des Studierendencodes -- der Grader baut die Netze selbst."""
    if "torch" not in ns:
        raise AssertionError("Im Namensraum steht kein `torch`.")
    ns["torch"].manual_seed(seed)
    return ns["torch"].nn.Linear(ein, aus)


def grad_summe(p: Any) -> float:
    """Betragssumme des Gradienten, 0, wenn keiner da ist: nach `detach()` bleibt `.grad` auf
    `None` stehen (s. 4.8)."""
    g = getattr(p, "grad", None)
    return 0.0 if g is None else float(np.abs(to_np(g)).sum())


# Module mit den Aufgaben registrieren sich beim Import über T(...)
from . import (w0_vektoren, w1_tensoren, w2_perzeptron, w3_logreg_loss, w4_autograd,  # noqa: E402,F401
               w5_netze_von_hand, w6_training, w7_faltung, w8_representation, w9_sequenzen, w10_gan_destillation)


# ---------- Texte überlagern (Moderation, Stufe 1) ----------
# Studierendensichtbare Prosa soll sich ohne Eingriff in den Quelltext ändern lassen: `?mod=1` auf
# der Seite exportiert eine JSON-Datei, die hier über den Korpus gelegt wird (schneller Durchgang,
# nichts committet) oder von `eidl/patch_korpus.py` dauerhaft in die Quellen geschrieben wird.
# Nur Prosa -- `signatur`, `ops`, `setup`, `ref`, `check` bleiben außen vor, damit eine Textänderung
# nie die Bewertung verschiebt.
TEXTFELDER: tuple[str, ...] = ("titel", "lernziel", "motivation", "aufgabe", "gegeben", "skript", "hinweise")
LISTENFELDER: frozenset[str] = frozenset({"hinweise"})
TEXTE_FORMAT = "eidl-texte/1"


def _pruefe_wert(kennung: str, feld: str, wert: Any) -> Any:
    if feld in LISTENFELDER:
        if not isinstance(wert, list) or not all(isinstance(x, str) for x in wert):
            raise ValueError(f"{kennung}/{feld}: erwartet eine Liste von Zeichenketten, bekommen {type(wert).__name__}")
        return [x for x in wert if x.strip()]
    if not isinstance(wert, str):
        raise ValueError(f"{kennung}/{feld}: erwartet eine Zeichenkette, bekommen {type(wert).__name__}")
    return wert


def lies_aenderungen(pfad, abgleich: bool = True) -> list[dict]:
    """Liest eine Änderungsdatei und prüft sie, ohne etwas anzuwenden.

    Fehlt eine Aufgabe oder ist ein Feld keines der Textfelder, bricht das hier ab. Eine stillschweigend
    übergangene Änderung wäre der schlimmere Fall: man baut aus und sieht den alten Text.

    `abgleich` prüft zusätzlich das mitgelieferte `alt` gegen den Korpus: steht dort inzwischen etwas
    Drittes, wäre die Änderung aus einer veralteten Fassung heraus bearbeitet. Steht dort schon `neu`,
    ist sie einfach angewendet -- das ist keine Abweichung, sondern ein zweiter Lauf.
    """
    import json
    from pathlib import Path
    daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    if daten.get("format") != TEXTE_FORMAT:
        raise ValueError(f"{pfad}: Format {daten.get('format')!r}, erwartet {TEXTE_FORMAT!r}")
    nach_id = {t.id: t for t in TASKS}
    aenderungen = []
    for i, a in enumerate(daten.get("aenderungen", [])):
        kennung = f"{pfad} #{i}"
        kid, feld = a.get("id"), a.get("feld")
        if kid not in nach_id:
            raise ValueError(f"{kennung}: Aufgabe {kid!r} gibt es im Korpus nicht")
        if feld not in TEXTFELDER:
            raise ValueError(f"{kennung}: Feld {feld!r} ist nicht überlagerbar (erlaubt: {', '.join(TEXTFELDER)})")
        neu = _pruefe_wert(f"{kid}/{feld}", feld, a.get("neu"))
        alt = a.get("alt")
        if alt is not None and abgleich:
            jetzt = getattr(nach_id[kid], feld) or ([] if feld in LISTENFELDER else "")
            if jetzt not in (_pruefe_wert(f"{kid}/{feld}", feld, alt), neu):
                raise ValueError(
                    f"{kennung}: {kid}/{feld} steht im Korpus inzwischen etwas anderes als das, was "
                    f"bearbeitet wurde. Die Änderung würde eine neuere Fassung überschreiben.")
        aenderungen.append(dict(id=kid, feld=feld, alt=alt, neu=neu))
    return aenderungen


def ueberlagere(pfad) -> int:
    """Legt die Änderungen einer JSON-Datei über die Felder im Speicher. Gibt deren Zahl zurück."""
    aenderungen = lies_aenderungen(pfad)
    nach_id = {t.id: t for t in TASKS}
    for a in aenderungen:
        setattr(nach_id[a["id"]], a["feld"], a["neu"])
    return len(aenderungen)


def _ueberlagerung_beim_import() -> None:
    """`EIDL_TEXTE=pfad` oder, ohne die Variable, `eidl/texte.json` -- wenn vorhanden.

    Im Browser liegt der Korpus als Top-Level-Paket im python_core-Tar; dort gibt es keine texte.json,
    und die Texte sind längst in pages.json gebacken. Dieser Pfad greift also nur lokal, beim Bauen.
    """
    import os
    import sys
    from pathlib import Path
    gesetzt = os.environ.get("EIDL_TEXTE")
    if gesetzt == "":
        return
    pfad = Path(gesetzt) if gesetzt else Path(__file__).resolve().parent.parent / "texte.json"
    if not pfad.is_file():
        if gesetzt:
            raise FileNotFoundError(f"EIDL_TEXTE={pfad} gibt es nicht")
        return
    n = ueberlagere(pfad)
    # Sichtbar im Bau-Protokoll: eine Überlagerung, die niemand bemerkt, liefert man versehentlich aus.
    print(f"eidl_corpus: {n} Textänderung(en) aus {pfad} überlagert", file=sys.stderr)


_ueberlagerung_beim_import()
