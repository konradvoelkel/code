# Logo „EiDL interaktiv“

Abgeleitet vom EiDL-Logo (`eidl-skript/logo/eidl-logo.svg`: Sigmoide über zwei Schichten) mit einem
Code-Element in `#b39ef2`, dem Dunkelmodus-Akzent des EiDL-Farbtons 295° (siehe `eidl-skript/BRANDING.md`).

| Datei | Inhalt |
|---|---|
| `eidl-code-logo.svg` | **Variante A** (im Einsatz): Terminal-Prompt `>_` oben links, die Sigmoide als „Ausgabe“ |
| `eidl-code-logo-small.svg` | Favicon-Silhouette (32×32-Viewbox) zu Variante A |
| `eidl-code-logo-variante-b.svg` | Alternative B: Code-Klammern `< />` um die Aktivierung |
| `vergleich_original_A_B.png` | Original, A, B nebeneinander |

Exporte liegen in `frontend/public/` (`favicon.ico` 16/32/48, `favicon-32.png`, `192x192.png`, `512x512.png`,
`eidl-code-logo.svg`). Neu erzeugen (Chromium rendert das SVG, Pillow baut das ICO):

```bash
R=eidl/logo/render.js
for s in 192 512; do node $R eidl/logo/eidl-code-logo.svg frontend/public/${s}x${s}.png $s; done
for s in 16 32 48; do node $R eidl/logo/eidl-code-logo-small.svg /tmp/f$s.png $s; done
cp /tmp/f32.png frontend/public/favicon-32.png
python3 -c "from PIL import Image; i=[Image.open(f'/tmp/f{s}.png') for s in (16,32,48)]; i[2].save('frontend/public/favicon.ico', sizes=[(16,16),(32,32),(48,48)], append_images=i[:2])"
cp eidl/logo/eidl-code-logo.svg frontend/public/
```
