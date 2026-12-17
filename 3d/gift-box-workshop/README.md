# Gift-box workshop: chair Christmas tree (3D scene for Cinema 4D)

A 3D rebuild of `reference.webp`: an opened gift box that turns into a carpenter's workshop, with a Christmas tree made of stacked blue armchairs. The camera was fitted to the reference, so the scene lines up with it when viewed through `Camera_Reference`. Every object is real mesh with UVs and image textures, so it imports into C4D without Blender-only nodes.

| File | Use |
|---|---|
| `gift_box_workshop_c4d.zip` | **Use this if C4D crashes on the FBX below.** A cleaned FBX and an OBJ with external textures: triangles and quads only, subdivision applied, no embedded media, no area light. Unzip it, keep `textures/` beside the models, and open `gift_box_workshop_c4d.fbx` (or the `.obj` as a fallback) |
| `gift_box_workshop.fbx` | Original FBX (File > Merge/Open). Textures are embedded, and it includes the camera, the lights and a null hierarchy |
| `gift_box_workshop.glb` | The same scene as glTF (C4D 2023+ can import it) |
| `gift_box_workshop.blend` | Blender source with packed textures |
| `textures/` | The same PNGs, in case C4D asks for texture paths |
| `preview_render.png`, `compare_reference_vs_model.jpg` | Cycles preview through the fitted camera, and that preview next to the reference |
| `carpenter_closeup.jpg` | Two close-up views of the carpenter |
| `source/` | Scripts that generate everything (see below) |

## In Cinema 4D
- **Scale:** modelled in metres (the figure is 1.64 m tall), so in C4D the floor is about 440 × 423 cm. If it comes in 100× too big or small, change the scale in the FBX import dialog.
- **Camera:** `Camera_Reference` uses a 35 mm lens on a 36 mm sensor, at 1122 × 1402 px (4:5 portrait). It needs a **vertical film offset of 20.7 %** (Blender shift_y 0.207), which puts the box in the lower half of the frame. Check Film Offset Y on the camera after import. If the box sits high in the frame, set it to 20.7 %, or −20.7 % if it moves the wrong way.
- **Hierarchy** (nulls): `GiftBox_Workshop` > `Box` (floor, flaps, walls), `Workshop` (bench, pegboards, tools, lamp), `ChairTree` (44 chairs + the one being held), `Carpenter`, `Ladder`, `FairyLights`, `Props` (planks, Windsor chair, gift), `Ribbons`, `Backdrop` (blue cyclorama), `Lights`.
- **Fairy lights:** `FairyLights_Bulbs` uses an emissive material. Turn on luminance/emission in your renderer (Redshift/Octane: emission ≈ 5–15) to get the glow.
- **Lights:** these are placeholders for look-dev: a sun, a front area fill, the lamp bulb, warm points inside and in front of the tree, and a rim light. Expect to relight in C4D.
- **Carpenter:** 48 named parts under the `Carpenter` null: Nordic sweater (with yoke pattern, ribbed hem, collar and cuffs), slim jeans with rolled hems, laced boots, a leather apron (bib, wrap skirt, crossed back straps, waist tie with a bow and tails), and a head with a ribbed beanie, ears, nose and hair. The arms are posed so the hands grip under the seat of the chair he is lifting. The parts are static meshes with no rig. To re-pose him, edit `source/carpenter.py` and rebuild, or rig the meshes in C4D.
- About 257k triangles. The chairs are separate objects so you can animate each one.

## Rebuilding / changing it
Requires the Blender Python module (`pip install bpy pillow numpy scipy`, Python 3.13):
```
python source/textures.py out/textures
python source/build.py --out $PWD/out
python source/export.py --out $PWD/out
```
`carpenter.py` builds the figure. `cam.py` holds the fitted camera. `camfit.py` shows how it was solved from the floor corners. Tree tiers, positions and sizes are plain numbers in `build.py`.

## How close it is
Layout, proportions and the camera match the reference: the floor corners land within a few pixels. The reference is an AI image whose perspective is not fully consistent, so some walls and props are placed to match it visually, not on a strict grid. Details are simplified: the carpenter is stylised (no facial features beyond nose and ears, and no fine cloth wrinkles), the tools are simple shapes, and the lighting and colour grade are approximate (the preview is darker than the reference).
