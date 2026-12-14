# AMORE interior: 3D scene

A 3D model of the reference photo `textures/reference.jpg`: a red lacquer sideboard, a turntable, a blue dome lamp, the AMORE poster, the tree print, books, records, a plant, a rug and a tall black window. It contains only geometry and a matched camera. Lights, materials and rendering are meant to be set up in Cinema 4D.

![render vs reference](preview_vs_reference.jpg)

Left: a plain test render from `Cam_Reference`. Right: the photo. `preview_overlay.jpg` shows the two blended.

## Files

| File | What |
|---|---|
| `export/amore_interior.fbx` | **Use this in Cinema 4D.** It keeps the null hierarchy, object names, material slots, UVs, normals and the camera |
| `export/amore_interior.obj` + `.mtl` | Fallback. It is in centimetres, but it has no hierarchy and no camera |
| `export/amore_interior.blend` | Blender 5.3 source scene, with the reference photo as the camera background |
| `textures/poster_amore.png` | AMORE poster artwork (2648 × 3952). It is drawn from the same outlines as the 3D letters |
| `textures/print_tree.png` | The tree print, cropped from the photo |
| `textures/reference.jpg` | The reference photo, for C4D's camera background |
| `source/build_scene.py` | Builds everything. Every measurement is in this file |

## Import into Cinema 4D

1. Go to File → Merge (or Open) and choose `export/amore_interior.fbx`. Keep the default units. The file is in real-world centimetres, so the sideboard boxes measure 86.3 / 76.2 × 38 × 36 cm.
2. Everything sits under one null, `AMORE_Interior`, with these groups: `Architecture`, `Sideboard`, `Wall_Art`, `Lamp`, `Turntable`, `Tabletop`, `Books`, `Records`, `Plant`, `Rug`, `Exterior` and `Cam_Reference`.
3. To match the photo, look through `Cam_Reference` and set the render size to 1200 × 1600 (or any 3:4 portrait size). The camera uses:
   - a 70.7 mm focal length on a 36 mm sensor (horizontal fit)
   - a position 380 cm from the wall, 74 cm above the floor, aimed straight at the wall
   - a lens shift (film offset) of X −0.0333 and Y +0.1067, both as fractions of the frame width, which keeps the verticals straight like the photo. The FBX stores this shift. If it doesn't come through on import, set Film Offset X to −3.33 % and Y to +10.67 %. If the view moves the wrong way, flip the signs.
4. Optionally, load `textures/reference.jpg` as the camera background to check the match.

## Materials

Each part already has its own named material slot, such as `Sideboard_Red_Lacquer`, `Lamp_Shade_Blue_Gloss`, `Window_Frame_Black`, `Glass`, `Frame_Oak`, `Poster_Paper_Cream`, `Poster_Ink_Red`, `Plant_Leaf_Glossy`, `Record_Sleeve_*` and `Book_*`. The colours are rough placeholders taken from the photo, so replace them with your own C4D materials.

- **Poster:** you have two options. You can put `poster_amore.png` on `Poster_AMORE_Paper`, which already has planar UVs. Or you can keep the separate letter meshes `Poster_AMORE_Letter_A…E` and give them a red material. The letters sit 0.2 mm above the paper. Hide them if you use the texture.
- **Tree print:** put `print_tree.png` on `Print_Tree_Image`, which has UVs. `Print_Left_Image` is the frame cut off at the left edge, and it is a plain placeholder.
- **Glass:** the window and every frame have real glass panes. For the frames, the panes sit about 1–1.8 cm in front of the artwork.
- **Lamp:** `Lamp_Diffuser`, `Lamp_Bulb` and `Lamp_Inner_Reflector` are the emitting parts.

## What's modelled

- **Room:** back wall (25 cm thick) with a window opening 48.6 × 205 cm. The window has a black frame set 6 cm into the reveal, with a transom, sash beads, two glass panes and a handle. There is a skirting board with a rounded top, and an oak floor of individual 13.6 cm planks with bevelled edges and staggered joints.
- **Sideboard:** two open lacquered boxes, 86.3 and 76.2 cm wide (as measured: the two boxes are not equal), 38 cm deep and 36 cm high. The panels are 2.5 cm thick, with rounded edges and no back panel, so the wall shows through like in the photo.
- **Turntable:** body, top plate, feet, two chrome knobs with markers, front slot, LED, platter, a grooved record with its label, spindle, tonearm with base, headshell, cartridge, counterweight and rest, the open lid (a shallow tray hinged at the back) and hinges. It also has a power cable to a plug and a wall socket.
- **Lamp:** dome shade with a rolled lip and a white inner lining, diffuser, bulb, socket, wall canopy and arm. The canopy and arm are hidden behind the shade in this view.
- **Wall art:** the 68 × 101 cm oak poster frame with the paper and the AMORE letters as real outlines. The 38 × 57 cm dark frames have a mat board, print sheet, image and glass. There is also a hidden nail behind each frame.
- **Tabletop:** a ribbed stoneware cup with coffee on a saucer, and the yellow board leaning on the wall.
- **Books:** six hardcovers, each with boards, a rounded spine and a page block, plus a charcoal box with a lid and a dark book behind it.
- **Records:** 58 sleeves of mixed thickness. They lean progressively to the left, as in the photo.
- **Plant:** a concrete pot with soil, three canes and 40 glossy, arching leaves. The leaves have a V-fold and 1.2 mm thickness.
- **Rug:** a chunky knit rug, with each of its roughly 9,700 stitches modelled as its own bump.
- **Exterior:** a simple set seen through the window: deck, glass balustrade, timber slat screen, white pergola and a planter. It is there to give the window something to show and to cast shadows; hide it if you don't need it.

The full scene is about 488,000 triangles. Most of them are in the rug stitches (`Rug_Knit_Loops`). If you'd rather use displacement, delete that object and keep `Rug_Base`.

## Accuracy notes

- I measured positions and sizes from the photo in pixels, then converted them to centimetres using the camera solve above. Items on the wall land within a few pixels of the photo. Items in front of the wall, such as the sideboard, lamp and plant, land within about 1 cm.
- The photo looks AI-generated, so its perspective isn't fully consistent. For example, the left box's inner side wall shows more than the camera position predicts. Where measurements disagreed, I kept the front view exact.
- Anything hidden in the photo is a sensible guess: the backs of objects, the lamp's wall arm, the outside, and the depths of the books and records. The plant leaves are procedural (random seed 7), so they match the shape and size of the canopy but not each individual leaf.

## Rebuild

```bash
pip install bpy shapely pillow   # bpy 5.3 needs Python 3.13
python interior-amore/source/build_scene.py
```
