# Christmas mailer box, opened out (3D model for Cinema 4D)

A 3D rebuild of `reference.webp`: a corrugated mailer box opened out flat, with kraft inside and a red Christmas print outside. The camera and every panel's size and fold angle were solved from the photo, so viewing through `Camera_Reference` lines the model up with the photo (see `compare_reference_vs_model.jpg`).

| File | Use |
|---|---|
| `christmas_mailer_box.fbx` | **Open this in C4D.** Keep the `textures/` folder next to it. It includes the panel hierarchy and the camera |
| `christmas_mailer_box.obj` + `.mtl` | Fallback: geometry and materials only, as one flat list of objects |
| `christmas_mailer_box.glb` | glTF with textures embedded |
| `christmas_mailer_box.blend` | Blender source with packed textures, studio floor and lights |
| `textures/` | `kraft.png` (inside), `print_christmas_red.png` (outside), `corrugated_edge.png` (cut edges) |

## Size and build
- Base 30 × 20.1 cm. Board 3 mm thick, with a visible flute on every cut edge.
- **Back wall** (left in the photo): 16.4 cm, leaning back to 47°. On top is an 8.9 cm **hanger tab** with two round holes and Y-slits, cut right through the board.
- **Lid** (right in the photo): 16.5 cm, open to 57°, with its two side flaps and front flap folded in at 90°.
- **Left tray:** 15.6 cm deep, with printed rims on three sides folded up at 62°. They meet in mitred V-notches, as in the photo.
- **Right tray:** 14.1 cm deep, with a printed rim on its outer edge.

## Folding it in C4D
Each panel is its own object, parented to the panel it folds from:

```
ChristmasMailerBox
└─ Base
   ├─ Wall_Back ─ Wall_Back_HangerTab
   ├─ Lid ─ Lid_Flap_Side_B, Lid_Flap_Side_R, Lid_Flap_Front
   ├─ Tray_Left ─ Tray_Left_Rim_Outer, _FrontEnd, _BackEnd
   └─ Tray_Right ─ Tray_Right_Rim_Outer
```

Each object's axis sits on its fold line. Its fold angle is the rotation about the panel's own X axis (Blender) and comes in as one rotation channel in C4D. Check which one after import, because the FBX Y-up conversion can relabel it. 0° is flat, continuing the parent panel. Animate that channel to fold or unfold the box. Children follow their parent.

## Rebuilding
With the Blender Python module (`pip install bpy pillow numpy scipy`):
```
python source/fit.py                              # re-solve camera + panel sizes from the photo (writes fit.json)
python source/textures_box.py out/textures
python source/build_box.py --out $PWD/out
python source/export_box.py --out $PWD/out
```
`fit.py` needs `reference.webp` at `box2/ref.webp` relative to where you run it. Edit the paths, or skip it and keep the supplied `fit.json`.

## How close it is
The shape, proportions, fold angles and camera match the photo: the panel corners land within about 10 px at 1254 px. The print is a procedural lookalike, not the actual artwork: crimson with diamond patches and baubles carrying white snowflakes. Supply the real print file and it can be swapped onto `Print_Christmas_Red`. Folds are sharp hinges, without the slight rounding of real creased board, and the lighting is a simple studio setup.
