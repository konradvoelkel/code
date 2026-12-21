"""Verschachtelte Hervorhebungen -- der Pruefstein fuer `markdown`.

Warum diese Datei: §D des Abhaengigkeitsplans hat Spruenge von `markdown` und `pygments` nur „mit
Augenschein" erlaubt, also mit einem Blick auf die Seite statt mit einem gruenen Test. Am
17.11.2026 ist stattdessen gemessen worden -- der ganze Kurs einmal mit `markdown 3.8.1` und
einmal mit `3.11.3` gerendert, 1 046 Textfelder byteweise verglichen --, und dabei kam heraus,
dass 3.8.1 **fett** innerhalb von *kursiv* falsch rendert: die Fettschrift fiel weg und die
Kursivschrift zerfiel in drei `<em>`-Stuecke. Genau diese Form steht im Korpus
(`eidl/eidl_corpus/w2_perzeptron.py`, Feld `skript`), und die Vorlage setzt solche Felder kursiv.

Der Sprung ist also keine Wartung, sondern eine Behebung -- und ab hier eine Zusage: faellt diese
Datei um, rendert die eingesetzte `markdown`-Fassung verschachtelte Hervorhebungen wieder anders,
als die Aufgabentexte es annehmen. Festgenagelt ist das **gerenderte HTML**, nicht die
Fassungsnummer.

Die Unterstrich-Form war schon unter 3.8.1 richtig; sie steht hier mit, weil sonst niemand sieht,
dass der Fehler an der Sternchen-Form hing und ein Ausweichen auf `_..._` die Alternative gewesen
waere.
"""
import pytest

from core.text import get_pages, load_chapters
from core.utils import highlighted_markdown

FAELLE = {
    "fett-in-kursiv": (
        "*vorn **fett** hinten*",
        "<p><em>vorn <strong>fett</strong> hinten</em></p>",
    ),
    "fett-am-ende-von-kursiv": (
        "*nur **fett***",
        "<p><em>nur <strong>fett</strong></em></p>",
    ),
    "fett-in-kursiv-unterstrich": (
        "_vorn **fett** hinten_",
        "<p><em>vorn <strong>fett</strong> hinten</em></p>",
    ),
    "kursiv-in-fett": (
        "**fett *kursiv* fett**",
        "<p><strong>fett <em>kursiv</em> fett</strong></p>",
    ),
    "zweimal-fett-in-kursiv": (
        "*a **b** c **d** e*",
        "<p><em>a <strong>b</strong> c <strong>d</strong> e</em></p>",
    ),
}


@pytest.mark.parametrize("name", sorted(FAELLE))
def test_verschachtelte_hervorhebung(name):
    quelle, erwartet = FAELLE[name]
    assert highlighted_markdown(quelle) == erwartet


def gerenderte_felder():
    """Jedes Feld der ausgelieferten Seiten, das gerendertes HTML ist.

    `load_chapters()` zuerst, weil es die Seiten erst registriert und `get_pages()` gecacht ist --
    ein zu frueher Aufruf friert ein leeres Ergebnis ein (gemessen am 17.11.2026, beim Bauen des
    Vergleichslaufs).
    """
    list(load_chapters())
    for slug, seite in get_pages()["pages"].items():
        for schritt in seite["steps"]:
            yield f"{slug}/{schritt['name']}/text", schritt["text"]
            for i, hinweis in enumerate(schritt.get("hints") or []):
                yield f"{slug}/{schritt['name']}/hints[{i}]", hinweis
            if schritt.get("aufloesung"):
                yield f"{slug}/{schritt['name']}/aufloesung", schritt["aufloesung"]


def test_kein_zerfallenes_kursiv_im_ausgelieferten_text():
    """Die Signatur des Fehlers, ueber den ganzen Korpus statt an einer Stelle.

    `</em><em>` entsteht in diesen Texten nur so: eine Hervorhebung in einer Hervorhebung, die die
    Bibliothek nicht zusammenhaelt. Unter 3.8.1 stand es zweimal in einem Feld, unter 3.11.3
    nirgends.
    """
    treffer = [name for name, wert in gerenderte_felder() if "</em><em>" in wert]
    assert not treffer, f"zerfallene Kursivschrift in: {treffer}"


def test_der_aufgabentext_traegt_den_skriptverweis_kursiv():
    """Der Skriptverweis steht seit dem 27.11.2026 unter der Frage und nicht mehr in der Auflösung
    (`core/eidl_steps.py`, `_aufloesung`): so ist er schon vor dem Bestehen im Dokument. Hier wird
    geprueft, dass er in jedem Aufgabentext von Kapitel 2 kursiv ankommt, keine Hervorhebung
    zerfaellt und die Auflösung ihn nicht ein zweites Mal traegt."""
    felder = dict(gerenderte_felder())
    texte = {k: v for k, v in felder.items() if k.startswith("EiDL_2_Perzeptron/aufgabe") and k.endswith("/text")}
    aufl = {k: v for k, v in felder.items() if k.startswith("EiDL_2_Perzeptron/") and k.endswith("/aufloesung")}
    assert len(texte) >= 10, f"nur {len(texte)} Aufgabentexte in Kapitel 2: {sorted(felder)[:5]}"
    for name, wert in texte.items():
        assert "<em>Im Skript: " in wert or "<em>Im Data-Science-Skript: " in wert, name
        assert "</em><em>" not in wert, name
    for name, wert in aufl.items():
        assert "Im Skript: " not in wert and "Im Data-Science-Skript: " not in wert, name
