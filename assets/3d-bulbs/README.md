# Filament-text bulbs (3D, for Cinema 4D)

![preview](preview.png)

| File | Bulb | Text |
|---|---|---|
| `models/bulb_flask_100000_manat.obj` / `.glb` | Flask-shaped, lime glass | 100.000₼ |
| `models/bulb_globe_26x.obj` / `.glb` | Round globe, lime glass | 26x |
| `models/bulb_st64_0pct.obj` / `.glb` | ST64 teardrop Edison, teal glass | 0% |

Only the bulbs are modelled, with no background. The preview glass is a quick WebGL stand-in; the real look comes from your C4D materials.

## Importing into Cinema 4D
- **File › Merge** the `.obj`, with the `.mtl` next to it. Each bulb arrives as separate, named objects, each with a material already assigned. C4D 2023 or later can also open the `.glb`.
- Units are **centimetres**, Y is up, and the text faces the default front camera. The flask is about 14 cm tall, the globe 19 cm and the ST64 14 cm.
- **0% bulb:** it is modelled standing up. To lay it on its side with the base to the right, as in the reference, rotate it **B = −90°**; the text then reads left to right.

| Object | Suggested material |
|---|---|
| `Glass` | Glass with a green or teal absorption colour, IOR 1.5. It is a real shell with 1.4 mm walls, so refraction works |
| `Filament` | Warm luminance or emission (about #FFB84D), plus glow or bloom |
| `Lead_Wires` | Thin metal wires running from the glass stem to the ends of the text |
| `Glass_Stem` | Clear glass |
| `Base_Copper` | Copper metal, with modelled E27 threads |
| `Base_Insulator`, `Base_Contact` | Black glass and brass |

The text uses the **Sacramento** script font: each character is traced to its centreline and turned into a wire, and neighbouring characters are joined with thin baseline strokes so it reads as one connected line of handwriting. The font has no ₼, so the ₼ is drawn to match, and the period is a small ring so it shows up as wire. Two lead wires hold the text, one near its top left and one near its top right. Where the wire crosses itself, one pass is lifted in Z so it goes over the other instead of cutting through it.

## Rebuilding
`python3 make_bulbs.py` regenerates `models/` (needs `numpy`, `trimesh`, `pillow` and `scikit-image`). The text is traced in `font_paths.py`; `python3 font_paths.py out.png` plots it. To change a text, edit `TEXTS` there.

Sacramento (`fonts/Sacramento-Regular.ttf`) is © 2012 Brian J. Bonislawsky (Astigmatic), released under the SIL Open Font License 1.1.
