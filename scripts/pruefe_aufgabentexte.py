#!/usr/bin/env python3
"""Die zaehlbaren Regeln fuer Aufgabentexte, gemessen an allen Aufgaben (Strang A, Runde 1).

    .venv/bin/python scripts/pruefe_aufgabentexte.py

WARUM ES DAS GIBT (Überarbeitungsplan §1.5; Strang A, Runde 1). Runde 1 hat Welt 0
mit einer simulierten Studierenden durchlaufen (Claude Haiku, drei Runden, sechs Laeufe) und daraus
Regeln gewonnen. Was sich davon zaehlen laesst, steht hier -- damit es an den 103 noch nicht
ueberarbeiteten Aufgaben SOFORT gemessen wird. Dann weiss man vor Runde 2, wie gross sie wird.

Zwei Arten von Regeln:

  * ERZWUNGEN: wo die Regel schon gilt. Das Geruest (`core/eidl_steps.py`) gilt fuer alle
    Aufgaben; die Hinweiskette gilt fuer jede Aufgabe mit `hinweiskette=True`. Faellt eine davon,
    bricht das Skript ab.
  * GEMESSEN: wo die Regel noch nicht gilt. Die Zahl steht im Bericht, ohne Abbruch -- sie ist
    der Umfang der naechsten Runden.

Die goldenen Transkripte unter `tests/golden_files/` sind dafuer KEIN Waechter, obwohl
Überarbeitungsplan §1.7 das annahm: sie enthalten Programme und Antworten, keinen Aufgabentext.
Bis zu dieser Datei hat keine Pruefung einen Aufgabentext gelesen.

Gegenproben (muessen rot sein), ueber EIDL_GEGENPROBE:
  torch_definieren   eine Aufgabe verlangt `torch` in „Definiere:"        -> Regel 1
  wiederholung       ein Hinweis wiederholt wortgleich einen Satz des Texts -> Regel 2
  ohne_geruest       die Kette einer ueberarbeiteten Aufgabe endet ohne Luecke -> Regel 3
  loesung_doppelt    ein Hinweis wiederholt die ganze Musterloesung           -> Regel 3
  signatur_da        eine ueberarbeitete Aufgabe zeigt wieder „Signatur:"  -> Regel 4
  nacktes_nn         ein Text einer ueberarbeiteten Aufgabe schreibt `nn.Flatten()` -> Regel 5
  werkzeug_versteckt die Aufgabe nennt ein Werkzeug der Loesung nicht mehr   -> Regel 6
  geruest_besteht    das Geruest einer Aufgabe im neuen Format ist schon die Loesung -> Regel 8
  werkstattwort      eine Aufgabe im neuen Format spricht von „Prüfstellen“      -> Regel 9
  falscher_begriff   eine Aufgabe im neuen Format sagt „die Sigmoide“            -> Regel 9
  etikett            die Loesung von 4.8 schreibt `kein_gradient = True` hin     -> Regel 10
  ohne_vorlage       eine Aufgabe ohne Geruest (altes Format)                  -> Regel 0

Runde 2 (Welt 1 und 2, 19.11.2026) hat Regel 5 und 6 dazugebracht und
Regel 2 und 3 nachgeschaerft.

Runde 3 und 4 in einem Zug (Welt 3 bis 10, 20.11.2026), nach dem ersten Lauf des
Loesungsagenten: seitdem hat JEDE Aufgabe eine Hinweiskette, Regel 3 bis 6
gelten also ueberall. Dazu Regel 7 (jede Zahl der Musterloesung steht im Text), und Regel 6 zaehlt
Namen nicht mehr, die die Musterloesung selbst vergibt (`c2 = ...; c2(x)`).

Am 27.11.2026 ist der alte Textpfad aus `core/eidl_steps.py` entfernt: alle 115 Aufgaben
stehen im Format „Frage, Gerüst, Auflösung“. Mit ihm sind gegangen, was nur dort griff: Regel 7 samt
ihrer Gegenprobe (sie war fuer das neue Format ausgesetzt, die Gegenprobe darum gruen und
wertlos), der zweite Zweig von Regel 3 und die Messungen „Aufgabe:“ und „ohne Kette“. Neu ist
Regel 0: jede Aufgabe hat Geruest, Auflösung und Hinweiskette.
"""
import ast
import builtins
import contextlib
import io
import os
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HIER))
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    from core.eidl_steps import _AUS_DER_UMGEBUNG, _gesucht, _hints, _text, sichtbare_tasks

GEGENPROBE = os.environ.get("EIDL_GEGENPROBE", "")


def prosa(hinweis):
    return "\n".join(z for z in hinweis.splitlines() if not z.startswith("    "))


def saetze(text):
    roh = re.sub(r"[*_`]", "", text)
    return {s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", roh) if len(s.strip()) > 25}


def main():
    tasks = sichtbare_tasks()
    if GEGENPROBE:
        # Die Gegenproben faelschen den Korpus im Speicher, nicht auf der Platte.
        t0 = next(t for t in tasks if t.hinweiskette)
        if GEGENPROBE == "torch_definieren":
            import core.eidl_steps as es
            es._AUS_DER_UMGEBUNG = set()
            globals()["_gesucht"] = es._gesucht
            t0 = next(t for t in tasks if "torch" in es._gesucht_roh(t))
        elif GEGENPROBE == "wiederholung":
            satz = sorted(saetze(t0.aufgabe), key=len)[-1]
            t0.hinweise = [satz] + list(t0.hinweise)
        elif GEGENPROBE == "ohne_geruest":
            t0.hinweise = list(t0.hinweise[:-1])
        elif GEGENPROBE == "loesung_doppelt":
            t0.hinweise = list(t0.hinweise) + ["Lösung:\n\n" + "\n".join("    " + z for z in t0.torch.splitlines())]
        elif GEGENPROBE == "nacktes_nn":
            t0.aufgabe = t0.aufgabe + " Flach macht es `nn.Flatten()`."
        elif GEGENPROBE == "werkzeug_versteckt":
            t0 = next(t for t in tasks if t.id == "1.11")
            # Seit dem neuen Format steht das Werkzeug in der Frage („liefert `argmax`“) und im
            # Geruest; beides muss weg, sonst ist es genannt (gemessen am 27.11.2026: die alte
            # Fassung ersetzte einen Wortlaut, den es nicht mehr gab, und war gruen).
            t0.aufgabe = t0.aufgabe.replace("`argmax`", "eine Methode")
            t0.titel = t0.titel.replace("argmax", "Maximum")
            t0.vorlage = t0.vorlage.replace("argmax", "...")
        elif GEGENPROBE == "geruest_besteht":
            t0 = next(t for t in tasks if t.vorlage)
            t0.vorlage = t0.torch + "\n# ..."
        elif GEGENPROBE == "werkstattwort":
            t0 = next(t for t in tasks if t.vorlage)
            t0.aufgabe = t0.aufgabe + " In `x` stehen fünf Prüfstellen."
        elif GEGENPROBE == "falscher_begriff":
            t0 = next(t for t in tasks if t.vorlage)
            t0.aufloesung = t0.aufloesung + " Das gilt auch für die Sigmoide."
        elif GEGENPROBE == "etikett":
            t0 = next(t for t in tasks if t.id == "4.8")
            t0.torch = t0.torch.replace("kein_gradient = w.grad is None", "kein_gradient = True")
        elif GEGENPROBE == "ohne_vorlage":
            t0 = next(t for t in tasks if t.vorlage)
            t0.vorlage = None
        elif GEGENPROBE == "signatur_da":
            _orig = _text
            globals()["_text"] = lambda t, _o=_orig, _t0=t0: _o(t) + ("\nSignatur: `x`" if t is _t0 else "")
        print(f"pruefe_aufgabentexte: GEGENPROBE {GEGENPROBE} an Aufgabe {t0.id}")

    fehler = []

    # Regel 0 (erzwungen, alle; seit dem 27.11.2026): jede Aufgabe steht im Format „Frage, Gerüst,
    # Auflösung“ und hat eine Hinweiskette. Den Text fuer etwas anderes gibt es nicht mehr
    # (`core/eidl_steps.py`, `_text`), also wird hier abgebrochen, bevor eine Regel ihn anfordert.
    for t in tasks:
        fehlt = [n for n, da in (("vorlage", t.vorlage), ("aufloesung", t.aufloesung),
                                 ("hinweiskette", t.hinweiskette)) if not da]
        if fehlt:
            fehler.append(f"Regel 0, {t.id}: es fehlt {', '.join(fehlt)} -- das alte Textformat gibt es nicht mehr.")
    if fehler:
        print("\npruefe_aufgabentexte: " + "\n  * ".join(["Regel 0 verletzt:"] + fehler), file=sys.stderr)
        if GEGENPROBE:
            print(f"GEGENPROBE \"{GEGENPROBE}\" ist wie verlangt rot.")
            return 0
        return 1
    kette = list(tasks)

    # Regel 1 (erzwungen, alle): „Definiere:" verlangt nichts, was die Umgebung stellt.
    for t in tasks:
        boes = set(_gesucht(t)) & _AUS_DER_UMGEBUNG
        if boes:
            fehler.append(f"Regel 1, {t.id}: „Definiere:“ verlangt {sorted(boes)} -- das stellt die Umgebung.")

    # Regel 2 (erzwungen fuer die Kette, gemessen fuer alle): kein Hinweis wiederholt wortgleich
    # einen Satz des Aufgabentexts. Die Skeptikerin: was nichts aendert, fliegt.
    wiederholt = {}
    for t in tasks:
        # Enthalten, nicht gleich: im Text steht „**Aufgabe:** Schreib …", im Hinweis „Schreib …".
        # Mit Gleichheit von Saetzen war die Gegenprobe `wiederholung` gruen.
        text = " ".join(re.sub(r"[*_`]", "", _text(t)).split())
        # Nur Prosa, nicht der eingerueckte Code des Geruests: ein Geruest MUSS die Zeile enthalten,
        # die der Text vorgibt (1.1: `x = torch.tensor(...)`), sonst ist es kein ganzes Programm.
        # Runde 2 (Welt 1 und 2) hat das gezeigt; vorher hatte kein Text eine Codezeile zum Abschreiben.
        doppelt = [s for h in (t.hinweise or []) for s in saetze(prosa(h)) if " ".join(s.split()) in text]
        if doppelt:
            wiederholt[t.id] = doppelt
            if t.hinweiskette:
                fehler.append(f"Regel 2, {t.id}: Hinweis wiederholt den Text: „{doppelt[0][:70]}…“")

    # Regel 3 (erzwungen, alle): zwei kurze Hinweise, und die ganze Musterloesung steht in keinem --
    # „Lösung zeigen" deckt sie ohnehin auf, und doppelt stand sie im ersten Entwurf. Das Geruest
    # steht seit dem 26.11.2026 im Editor und nicht mehr im letzten Hinweis
    # (Maßstab für Aufgabentexte); Regel 8 unten prueft es selbst.
    for t in kette:
        hs = _hints(t)
        eigene = t.hinweise or []
        if len(eigene) < 2:
            fehler.append(f"Regel 3, {t.id}: nur {len(eigene)} eigene Hinweise, verlangt sind zwei.")
        zeilen = [z.strip() for z in t.torch.strip().splitlines() if z.strip()]
        if any(all(z in h for z in zeilen) for h in hs):
            fehler.append(f"Regel 3, {t.id}: ein Hinweis enthaelt die ganze Musterloesung.")

    # Regel 4 (erzwungen fuer die Kette): keine Signaturzeile im Text.
    for t in kette:
        if "\nSignatur: " in _text(t):
            fehler.append(f"Regel 4, {t.id}: der Text zeigt „Signatur:“ -- bei einer Aufgabe mit Hinweiskette faellt sie weg.")

    # Regel 5 (erzwungen fuer die Kette, gemessen fuer alle): Code im Text laeuft so, wie er dasteht.
    # Gemessen wird die eine Form, die Runde 2 gefunden hat: `nn.Flatten()` ohne `torch.` davor. Im
    # Namensraum der Studierenden gibt es `nn` nicht; beide Personas in Welt 1 bekamen einen
    # NameError.
    nacktes_nn = {}
    for t in tasks:
        treffer = re.findall(r"(?<![\w.])nn\.\w+", _text(t) + "\n" + "\n".join(_hints(t)))
        if treffer:
            nacktes_nn[t.id] = treffer
            if t.hinweiskette:
                fehler.append(f"Regel 5, {t.id}: `{treffer[0]}` -- im Namensraum gibt es nur `torch.nn`.")

    # Regel 6 (erzwungen fuer die Kette): kein Werkzeug erst im Hinweis. Jede Funktion und Methode,
    # die die Musterloesung aufruft, steht im Text dieser oder einer frueheren Aufgabe. Was die
    # Kette zurueckhaelt, ist das, was das Lernziel ausmacht -- die Achse, die Reihenfolge, das
    # Argument --, nicht der Name. Runde 1 hatte es umgekehrt („ist das Werkzeug das Lernziel, steht
    # es in der Kette"); in Welt 1, wo fast jedes Werkzeug Lernziel ist, kam die strenge Persona
    # damit in 10 von 15 Aufgaben erst mit dem dritten Hinweis weiter, ohne Hinweis nur in zwei.
    gesehen = ""
    for t in tasks:
        # Im neuen Format zaehlt das Geruest im Editor mit: was dort steht, ist genannt -- genau das
        # verlangt der Maßstab, Punkt 2 („die Anweisung nennt das Werkzeug“).
        txt = _text(t) + ("\n" + t.vorlage if t.vorlage else "")
        if t.hinweiskette:
            baum = ast.parse(t.torch)
            eigene = {k.name for k in ast.walk(baum) if isinstance(k, ast.FunctionDef)}
            # Auch Namen, die die Musterloesung selbst vergibt (`c2 = torch.nn.Conv2d(...)`, danach
            # `c2(x)`; `verlust = lambda: ...`; Parameter einer eigenen Funktion wie `G` und `D` in
            # 10.6). Welt 5 bis 10 haben gezeigt: sonst verlangt die Regel das Wort `c2` im Text.
            # Das Werkzeug dahinter (`Conv2d`) zaehlt weiter, denn es wird als Attribut gerufen.
            eigene |= {k.id for k in ast.walk(baum) if isinstance(k, ast.Name) and isinstance(k.ctx, ast.Store)}
            eigene |= {a.arg for k in ast.walk(baum) if isinstance(k, (ast.FunctionDef, ast.Lambda))
                       for a in k.args.args}
            gerufen = set()
            for k in ast.walk(baum):
                if isinstance(k, ast.Call):
                    f = k.func
                    if isinstance(f, ast.Attribute):
                        gerufen.add(f.attr)
                    elif isinstance(f, ast.Name) and not hasattr(builtins, f.id):
                        gerufen.add(f.id)
            ungenannt = sorted(n for n in gerufen - eigene
                               if not re.search(r"\b" + re.escape(n) + r"\b", gesehen + txt))
            if ungenannt:
                fehler.append(f"Regel 6, {t.id}: die Musterloesung ruft {ungenannt}, aber kein Text bis hierher "
                              f"nennt es -- das Werkzeug steht in der Aufgabe, die Kette haelt nur das Argument zurueck.")
        gesehen += txt

    # Regel 8 (erzwungen im neuen Format): das Geruest besteht NICHT, die Musterloesung besteht.
    # Ein Geruest, das schon besteht, laesst nichts zu tun; eines, dessen Luecken die Musterloesung
    # nicht fuellt, passt nicht zu ihr. Gerechnet wird wie im Kurs: frischer Namensraum mit `torch`,
    # `np` und den Aufgabendaten als Tensor, danach der Grader.
    from eidl_corpus import als_tensoren, assert_close
    import numpy as np
    import torch

    def besteht(t, code):
        ns = dict(torch=torch, np=np)
        d = t.make_data()
        ns.update(als_tensoren(ns, d))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                exec(compile(code, f"<{t.id}>", "exec"), ns)   # noqa: S102
            if t.check is not None:
                t.check(ns, d)
            else:
                for name, want in t.ref(d).items():
                    if name not in ns or ns[name] is Ellipsis or (
                            isinstance(ns[name], (tuple, list)) and any(w is Ellipsis for w in ns[name])):
                        return False
                    assert_close(name, ns[name], want, t.rtol, t.atol)
        except Exception:  # noqa: BLE001 -- jeder Abbruch heisst: besteht nicht
            return False
        return True

    vorlagen = [t for t in tasks if t.vorlage]
    for t in vorlagen:
        if "..." not in t.vorlage:
            fehler.append(f"Regel 8, {t.id}: das Geruest hat keine Luecke `...`.")
        if besteht(t, t.vorlage):
            fehler.append(f"Regel 8, {t.id}: das Geruest besteht schon, ohne dass jemand etwas tut.")
        if not besteht(t, t.torch):
            fehler.append(f"Regel 8, {t.id}: die Musterloesung besteht nicht.")

    # Regel 9 (erzwungen im neuen Format): keine Woerter aus der Werkstatt im sichtbaren Text
    # (Maßstab Punkt 5, etwa „fünf Prüfstellen“). Gelesen werden Frage, Hinweise,
    # Auflösung und die Kommentare im Geruest. Die Liste faengt nur, was schon einmal durchgerutscht
    # ist oder in diese Richtung geht; das Lesen mit den Augen einer Studentin ersetzt sie nicht.
    WERKSTATT = r"\b(Prüfstelle\w*|Grader\w*|Vorlage\w*|Gerüst\w*|Testteil\w*|Musterlösung\w*|Prüfpunkt\w*)"
    # Und Begriffe, die schon einmal korrigiert wurden (Maßstab Punkt 1): Batch statt Stapel,
    # Sigmoidfunktion statt Sigmoide, Loss statt Verlust (beim ersten
    # Mal ist „Loss (Verlust)“ erlaubt, das steht in 2.3).
    FALSCH = r"\b(Stapel\w*|Sigmoide|Sigmoiden|Verlust\w*)\b"
    for t in vorlagen:
        kommentare = " ".join(z.split("#", 1)[1] for z in t.vorlage.splitlines() if "#" in z)
        sichtbar = " ".join([t.titel, t.aufgabe, " ".join(t.hinweise or []), t.aufloesung, kommentare])
        treffer = re.findall(WERKSTATT, sichtbar)
        if treffer:
            fehler.append(f"Regel 9, {t.id}: Wort aus der Werkstatt im sichtbaren Text: {sorted(set(treffer))}.")
        falsch = re.findall(FALSCH, sichtbar.replace("Loss (Verlust)", "Loss"))
        if falsch:
            fehler.append(f"Regel 9, {t.id}: Begriff, den der Kurs nicht verwendet: {sorted(set(falsch))}.")

    # Regel 10 (erzwungen im neuen Format, gemessen ueberall): Die Antwort ist Code, der etwas tut,
    # kein Etikett (Maßstab Punkt 6: eher
    # Lueckentext oder Multiple Choice als ein Etikett). Gefangen wird, wenn die Musterloesung einem geprueften Namen eine feste
    # Zeichenkette oder ein festes True/False zuweist, wie `mit = "t"` oder `gleich = True`.
    def etiketten(t):
        try:
            baum = ast.parse(t.torch or "")
        except SyntaxError:
            return []
        gesucht = set(_gesucht(t))
        return sorted({z.id for k in ast.walk(baum) if isinstance(k, ast.Assign)
                       and isinstance(k.value, ast.Constant) and isinstance(k.value.value, (str, bool))
                       for z in k.targets if isinstance(z, ast.Name) and z.id in gesucht})

    etikett = {t.id: e for t in tasks if (e := etiketten(t))}
    for t in vorlagen:
        if t.id in etikett:
            fehler.append(f"Regel 10, {t.id}: die Antwort ist ein Etikett, kein Code: {etikett[t.id]} bekommt "
                          f"eine feste Zeichenkette oder ein festes True/False.")

    # ---------- gemessen ----------
    zeilen = {}
    for t in tasks:
        for z in {z.strip() for z in _text(t).splitlines() if len(z.strip()) > 20}:
            zeilen[z] = zeilen.get(z, 0) + 1
    haeufig = max(zeilen.values()) if zeilen else 0

    print(f"pruefe_aufgabentexte: {len(tasks)} Aufgaben, davon {len(kette)} mit Hinweiskette, "
          f"{len(vorlagen)} im Format „Frage, Gerüst, Auflösung“ (Regel 8: Gerüst scheitert, Lösung besteht).")
    print(f"  nacktes `nn.` im Text: {len(nacktes_nn)} Aufgaben (gemessen; erzwungen nur mit Kette)")
    print(f"  Etikett statt Code als Antwort: {len(etikett)} Aufgaben (Regel 10, erzwungen im neuen Format):"
          f" {', '.join(f'{k} {v}' for k, v in etikett.items()) or '-'}")
    print(f"  Hinweis wiederholt den Text: {len(wiederholt)} Aufgaben"
          f" ({sum(1 for k in wiederholt if k in {t.id for t in kette})} davon mit Kette)")
    print(f"  die haeufigste Textzeile steht in {haeufig} Aufgaben (gemessen, nicht erzwungen)")

    if fehler:
        print(f"\npruefe_aufgabentexte: {len(fehler)} Verstoesse:", file=sys.stderr)
        for f in fehler[:20]:
            print("  * " + f, file=sys.stderr)
        if GEGENPROBE:
            print(f"GEGENPROBE \"{GEGENPROBE}\" ist wie verlangt rot.")
            return 0
        return 1
    if GEGENPROBE:
        print(f"GEGENPROBE \"{GEGENPROBE}\" ist GRUEN und damit wertlos.")
        return 1
    print("pruefe_aufgabentexte: alle erzwungenen Regeln halten.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
