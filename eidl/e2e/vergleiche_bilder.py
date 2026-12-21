#!/usr/bin/env python3
"""Zwei Ordner mit Aufnahmen aus `bilder.js` Pixel fuer Pixel vergleichen.

    python3 eidl/e2e/vergleiche_bilder.py VORHER NACHHER [SCHWELLE]

Warum es das gibt (18.11.2026): Die Verschlankung nimmt CSS und JS weg, und die Zusage dabei ist
„ohne wesentliche Aenderung an Optik und Verhalten". Die elf Proben messen Farben, Schriften,
Flaechen, Adressen und Kopfzeilen -- keine von ihnen sieht, ob eine geloeschte Regel ein Bauteil
um drei Pixel verschiebt. Das sieht nur ein Bild.

Gezaehlt wird je Bild der Anteil der Pixel, die sich um mehr als SCHWELLE (Vorgabe 8 von 255 je
Kanal) unterscheiden. Die Schwelle ist nicht Nachsicht, sondern Antialiasing: dieselbe Seite
zweimal aufgenommen unterscheidet sich an Textkanten um wenige Stufen. Unterschiedliche
Bildgroessen sind immer ein Befund -- dann hat sich das Layout verschoben, und zwar deutlich.
"""
import sys
import os
import numpy as np
from PIL import Image

vorher, nachher = sys.argv[1], sys.argv[2]
schwelle = int(sys.argv[3]) if len(sys.argv) > 3 else 8

namen = sorted(f for f in os.listdir(vorher) if f.endswith(".png"))
fehlt = [f for f in namen if not os.path.exists(os.path.join(nachher, f))]
zuviel = sorted(f for f in os.listdir(nachher) if f.endswith(".png") and f not in namen)

befunde = 0
print(f"{'Bild':28} {'Groesse':>14}  {'abweichende Pixel':>20}")
for f in namen:
    a = Image.open(os.path.join(vorher, f)).convert("RGB")
    b = Image.open(os.path.join(nachher, f)).convert("RGB")
    if a.size != b.size:
        print(f"{f:28} {str(a.size):>14}  -> {b.size}  GROESSE GEAENDERT")
        befunde += 1
        continue
    x = np.asarray(a, dtype=np.int16)
    y = np.asarray(b, dtype=np.int16)
    anders = (np.abs(x - y).max(axis=2) > schwelle)
    n = int(anders.sum())
    anteil = 100.0 * n / anders.size
    marke = "  <-- ANDERS" if anteil > 0.05 else ""
    print(f"{f:28} {str(a.size):>14}  {n:9} ({anteil:5.3f} %){marke}")
    if anteil > 0.05:
        befunde += 1
        zeilen = np.where(anders.any(axis=1))[0]
        spalten = np.where(anders.any(axis=0))[0]
        print(f"{'':28} betroffener Bereich: y {zeilen.min()}..{zeilen.max()}, x {spalten.min()}..{spalten.max()}")

for f in fehlt:
    print(f"{f:28} FEHLT im zweiten Ordner")
    befunde += 1
for f in zuviel:
    print(f"{f:28} NUR im zweiten Ordner")
    befunde += 1

print(f"\n{len(namen)} Bilder verglichen, Schwelle {schwelle}/255, {befunde} mit Befund.")
sys.exit(1 if befunde else 0)
