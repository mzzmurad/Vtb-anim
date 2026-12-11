# Jewellery in glass baubles on a snowy fir branch: 3D scene

A 3D rebuild of the reference photo: three clear glass baubles with gold caps, hung on blue satin ribbons from a snowy fir branch. One holds a solitaire ring and a pavé band, one a chain with a quatrefoil pendant, and one a pair of ribbed hoop earrings, each resting on snow. Every object is its own named mesh, at real-world size (the baubles are 9 cm across).

![preview](preview.png)

## Files

**Keep the folder together:** the FBX files load the backdrop gradient from `textures/`.

| File | Use |
|---|---|
| `jewel_baubles.fbx` | **Whole scene for Cinema 4D** (File > Merge). C4D-safe export: no lights, no embedded textures, plain vertex normals |
| `split/bauble_1_rings.fbx`, `bauble_2_necklace.fbx`, `bauble_3_earrings.fbx`, `snowy_branch.fbx`, `camera_backdrop.fbx` | The same scene in parts, to merge one at a time |
| `jewel_baubles.abc` | Alembic fallback (File > Merge): every object, the hierarchy, UVs and the camera, already in centimetres. It has no materials |
| `jewel_baubles.usdc` | USD alternative for C4D 2024+ |
| `jewel_baubles.obj` + `.mtl` | Fallback: one object per mesh |
| `jewel_baubles.blend` | Blender source scene (it has the preview lights) |
| `build_scene.py` | Generates everything. `pip install bpy`, then `python3 build_scene.py` (add `--preview` to render `preview.png`) |

## Hierarchy

```
Jewel_Baubles_Scene
├─ Camera_Photo_Match         97 mm lens, 36 mm sensor, 1024×1280 frame: matches the photo
├─ Backdrop                   blue radial gradient (textures/backdrop_blue_gradient.png)
├─ Bauble_1_Rings             null on the branch where the ribbon hangs
│   ├─ B1_Glass · B1_Cap · B1_Loop · B1_Ribbon · B1_Snow
│   ├─ Ring_Solitaire         Solitaire_Band · Solitaire_Prongs · Solitaire_Diamond
│   └─ Ring_Pave_Band         Pave_Band · Pave_Diamonds
├─ Bauble_2_Necklace          B2_Glass · B2_Cap · B2_Loop · B2_Ribbon · B2_Snow
│   ├─ Necklace               Chain_Left · Chain_Right (individual oval links)
│   └─ Quatrefoil_Pendant     Pendant_Gold_Frame · Pendant_Pearl_Inlay · Pendant_Bead_Rim · Pendant_Bail
├─ Bauble_3_Earrings          B3_Glass · B3_Cap · B3_Loop · B3_Ribbon · B3_Snow
│   ├─ Earring_Left           Earring_Left_Hoop · Earring_Left_Post
│   └─ Earring_Right          Earring_Right_Hoop · Earring_Right_Post
└─ Snowy_Branch               Branch_Wood · Branch_Snow · Fir_Sprig_01…16 (Twigs + Needles)
                              Pine_Cone_01/02 (each with a snow cap)
```

**Each bauble's null sits on the branch where its ribbon hangs.** Rotate the null and the bauble swings like a pendulum, so a gentle sway only needs a Vibrate tag or a few rotation keys.

## Notes for Cinema 4D
- **Glass and diamonds need re-making in your renderer.** FBX can't carry refraction, so `Glass_Clear` and `Diamond` arrive as plain white materials. In Redshift or Octane, make them refractive with no roughness: about 1.45 IOR for the glass and 2.42 for the diamonds. The glass is modelled with a real wall thickness (1.2 mm, outer and inner surface), so it refracts correctly.
- **Other materials:** `Gold_Polished` and `Gold_Cap_Brushed` are metals (set them as metallic or conductor). `Mother_of_Pearl` is creamy white with a clear coat, and `Snow` is white (subsurface scattering and a little sparkle noise help it). `Ribbon_Satin_Blue` is a glossy satin.
- **Backdrop:** the gradient texture is mapped so it lines up with the camera. For the photo's look, put it in the luminance or emission channel.
- **Lights** are not in the FBX. The photo is lit with a soft key from the upper left, thin strip lights at the sides that make the bright edges on the glass, and a soft blue glow behind the middle bauble.
- **Scale:** Blender metres arrive as C4D centimetres. If the scene comes in 100× too small or too big, change the scale in the FBX import dialog.
- **Polycount:** about 126k polygons (176k once triangulated), most of it fir needles. The needle density is set in `fir_needles(axis, 6000, …)` in `build_scene.py`.
