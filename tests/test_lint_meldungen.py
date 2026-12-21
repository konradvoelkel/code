"""Die sieben Lint-Meldungen, ueber mehrere Faelle je Art -- der Pruefstein fuer pyflakes.

Warum diese Datei neben `test_linting.py` steht: dort gibt es je **einen** Fall pro Meldungsart,
und der Korpus selbst loest nur **eine** der sieben aus (`UnusedVariable`, 162mal in 105
Programmen, gemessen am 16.11.2026). Beides zusammen genuegt nicht, um einen pyflakes-Sprung
abzunehmen -- und genau das stand mit `pyflakes 2.3.1 -> 4.1.0` an
(Abhängigkeitsabbau §K; §D hatte den Sprung mit den Meldungstexten begruendet abgelehnt).

Festgenagelt ist hier die **erste Zeile** jeder Meldung, und das ist Absicht: sie enthaelt die Art
der Meldung *und* die eingesetzten Namen, also alles, was pyflakes bestimmt. Den vollen Wortlaut
nagelt `test_linting.py` fest, je Art einmal; die Uebersetzungen liegen in
`translations/ui_de.json`. Faellt diese Datei um, hat eine pyflakes-Fassung geaendert, *welche*
Meldung bei *welcher* Gelegenheit kommt -- das ist eine Inhaltsaenderung an der Rueckmeldung, die
Studierende lesen, und keine Wartung.

Die Faelle "unbekannt/*" loesen pyflakes-Meldungen aus, die `core/linting.py` nicht kennt; sie
muessen still wegfallen. Waere das anders, bekaemen Studierende ploetzlich unuebersetzte Meldungen.
Die Faelle "still/*" duerfen nichts ergeben.
"""
import ast

import pytest

from core.linting import lint


def kopfzeilen(quelltext):
    """Die erste Zeile jeder Meldung, in der Reihenfolge, in der lint() sie liefert."""
    return [m.strip().splitlines()[0] for m in lint(ast.parse(quelltext))]


FAELLE = {
    'import/einfach': (
        'import random\nx = 1\nprint(x)\n',
        ['**Unused import `random`**'],
    ),
    'import/als': (
        'import numpy as np\nprint(1)\n',
        ['**Unused import `numpy as np`**'],
    ),
    'import/von': (
        'from math import sqrt\nprint(1)\n',
        ['**Unused import `math.sqrt`**'],
    ),
    'import/mehrere': (
        'import os, sys\nprint(1)\n',
        ['**Unused import `os`**', '**Unused import `sys`**'],
    ),
    'variable/einfach': (
        'def f():\n    a = 1\n    return 2\n',
        ['**Unused variable `a`**'],
    ),
    'variable/schleife': (
        'def f():\n    for i in range(3):\n        b = i\n    return 0\n',
        ['**Unused variable `b`**'],
    ),
    'variable/mehrfach': (
        'def f():\n    a = 1\n    b = 2\n    c = 3\n    return c\n',
        ['**Unused variable `a`**', '**Unused variable `b`**'],
    ),
    'variable/tupel': (
        'def f():\n    a, b = 1, 2\n    return a\n',
        ['**Unused variable `b`**'],
    ),
    'isliteral/zeichenkette': (
        "x = 'a'\nprint('aa' is x * 2)\n",
        ['**`is` comparison with literal**'],
    ),
    'isliteral/zahl': (
        'x = 1\nprint(x is 257)\n',
        ['**`is` comparison with literal**'],
    ),
    'isliteral/isnot': (
        "x = 'a'\nprint(x is not 'b')\n",
        ['**`is` comparison with literal**'],
    ),
    'redefined/funktion': (
        'def g():\n    return 1\n\n\ndef g():\n    return 2\n\n\nprint(g())\n',
        ['**Redefined `g` without using it**'],
    ),
    'redefined/klasse': (
        'class K:\n    pass\n\n\nclass K:\n    pass\n\n\nprint(K)\n',
        ['**Redefined `K` without using it**'],
    ),
    'redefined/importdann': (
        'import os\n\n\ndef os():\n    return 1\n\n\nprint(os())\n',
        ['**Redefined `os` without using it**'],
    ),
    'verdeckt/schleife': (
        'import pandas as pd\nfor pd in [1, 2]:\n    print(pd)\n',
        ['**Import `pd` shadowed by loop variable**'],
    ),
    'verdeckt/zweiter': (
        'import json\nfor json in range(2):\n    print(json)\n',
        ['**Import `json` shadowed by loop variable**'],
    ),
    'starnicht/funktion': (
        'def f():\n    from module import *\n',
        ['**Import made using `*` **'],
    ),
    'starnicht/verschachtelt': (
        'def f():\n    def g():\n        from mod2 import *\n    return g\n',
        ['**Import made using `*` **'],
    ),
    'schluessel/zwei': (
        "print({'a': 1, 'b': 2, 'a': 3})\n",
        ['**Dictionary key `a` repeated with different values**', '**Dictionary key `a` repeated with different values**'],
    ),
    'schluessel/drei': (
        "print({'k': 1, 'k': 2, 'k': 3})\n",
        ['**Dictionary key `k` repeated with different values**', '**Dictionary key `k` repeated with different values**', '**Dictionary key `k` repeated with different values**'],
    ),
    'schluessel/zahl': (
        "print({1: 'x', 1: 'y'})\n",
        ['**Dictionary key `1` repeated with different values**', '**Dictionary key `1` repeated with different values**'],
    ),
    'unbekannt/importstar': (
        "from base import *\nprint(BaseThing('hi'))\n",
        ['**Import made using `*` **'],
    ),
    'unbekannt/undefiniert': (
        'print(gibtsnicht)\n',
        [],
    ),
    'unbekannt/fstring': (
        "x = 1\nprint(f'kein Platzhalter')\n",
        ['**Unused variable `x`**'],
    ),
    'unbekannt/assert_tupel': (
        "assert (1, 'immer wahr')\n",
        [],
    ),
    'unbekannt/return_ausserhalb': (
        'def f():\n    yield 1\n    return 2\n',
        [],
    ),
    'still/sauber': (
        'def f(n):\n    return n + 1\n\n\nprint(f(1))\n',
        [],
    ),
    'still/benutzt': (
        'import math\nprint(math.pi)\n',
        [],
    ),
    'still/builtin': (
        'print(assert_equal)\n',
        [],
    ),
}


@pytest.mark.parametrize("name", sorted(FAELLE))
def test_meldungen_bleiben(name):
    quelltext, erwartet = FAELLE[name]
    assert kopfzeilen(quelltext) == erwartet


def test_alle_sieben_arten_sind_abgedeckt():
    """Ohne das waere die Tabelle oben eine Pruefung, die nichts von dem misst, was sie soll."""
    from core.linting import MESSAGES

    gesehen = set()
    for quelltext, erwartet in FAELLE.values():
        for zeile in erwartet:
            for klasse, vorlage in MESSAGES.items():
                muster = vorlage.strip().splitlines()[0]
                # "**Unused variable **" -> Anfang bis zum ersten Platzhalter
                anfang = muster.split("{")[0]
                if anfang and zeile.startswith(anfang):
                    gesehen.add(klasse.__name__)
    fehlend = {k.__name__ for k in MESSAGES} - gesehen
    assert not fehlend, f"keine Faelle fuer: {sorted(fehlend)}"
