# mes° ornaments on a pine branch: 3D scene

A 3D rebuild of the reference photo: three mes° products hanging as ornaments from velvet ribbons, a clipped card and a pine branch. Every object is its own named mesh, at real-world size.

![preview](preview.png)

## Files

**Keep the folder together:** the FBX files load their label textures from `textures/`.

| File | Use |
|---|---|
| `mes_tree.fbx` | **Whole scene for Cinema 4D** (File > Merge). This is a C4D-safe export: no lights, no embedded textures, plain vertex normals |
| `split/mes_products.fbx`, `split/mes_card_clip.fbx`, `split/mes_pine_tree.fbx`, `split/mes_camera_backdrop.fbx` | The same scene in four parts. Merge them one at a time if the full file gives trouble; the pine tree holds about 95% of the polygons |
| `mes_tree.abc` | Alembic fallback that C4D always reads (File > Merge): every object, the hierarchy, UVs and the camera, already in centimetres. It has no materials |
| `mes_tree.usdc` | USD alternative for C4D 2024+ |
| `mes_tree.obj` + `.mtl` | Fallback: one object per mesh, with no hierarchy or camera |
| `mes_tree.blend` | Blender source scene (it still has the three area lights) |
| `textures/` | Label wraps for the three products and the card face (10 px per mm) |
| `build_scene.py` | Generates everything. `pip install bpy`, then `python3 build_scene.py` (add `--preview` to render `preview.png`) |

If Cinema 4D crashes on import: merge `split/mes_card_clip.fbx` first (it is tiny), then the other parts, to find the one it stops on, or use `mes_tree.abc`.

## Hierarchy (as it appears in the C4D Object Manager)

```
MES_Scene
├─ Camera_Photo_Match           93.6 mm lens, 36 mm sensor, 1024×1280 frame: matches the photo
├─ Backdrop                     taupe wall
├─ Ornament_MULTITASK_Jar       null at the hanging point
│   ├─ Jar_Body (label texture) · Jar_Collar · Jar_Cap
│   └─ Jar_Ribbon · Jar_Ribbon_Tie
├─ Ornament_GOOD_ROOTS_Mist     Mist_Body · Mist_Collar · Mist_Cap · Mist_Ribbon · Mist_Ribbon_Tie
├─ Ornament_OFF_DUTY_Serum      Serum_Body · Serum_Neck · Serum_Cap · Serum_Ribbon · Serum_Ribbon_Tie
├─ Card_with_Clip               null at the clip's lever
│   ├─ Card (mes° logo texture)
│   └─ Clip_Jaws · Clip_Spring_Roll · Clip_Lever_Front · Clip_Lever_Back
└─ Pine_Tree
    ├─ Trunk
    ├─ Branch_01 … Branch_24    each one a null with _Wood, _Needles, _Twig_xx, _Bud_xx and _Bud_Tip
    └─ Pine_Cones               Pine_Cone_01 … 08
```

**The ornament and card nulls sit exactly where each ribbon loops over its twig.** Rotate a null and the ornament swings like a pendulum, which makes a gentle sway animation easy: put a Vibrate tag on the null, or keyframe its rotation.

## Notes for Cinema 4D
- **Lights** are left out of the FBX. Light it in C4D: a large soft key from the upper left front, a dim fill from the right and a warm rim from behind.
- **Scale:** Blender metres arrive as C4D centimetres (the white bottle is about 16 cm tall and the card is 14.2 × 10.8 cm). If the scene comes in 100× too small or too big, change the scale in the FBX import dialog.
- **Materials:** these are standard PBR materials with base colour, roughness and metalness. The needles use three greens (`Pine_Needle_Dark/Mid/Light`) assigned per needle. For a closer match to the photo, re-make them in Redshift or Octane: velvet sheen on `Ribbon_Velvet`, a fine noise bump on `Mist_Body_Label` and `Card_Paper`, and translucency on the needles.
- **Polycount:** about 250k polygons, almost all of them needles. To thin the tree, change the needle density in `needle_brush(axis, 7500, …)` and `needle_brush(sax, 6500, …)` in `build_scene.py` and run it again.
- **Labels:** these are recreated from the photo with stand-in fonts (Inter for the logo, JetBrains Mono for the label copy). For production, swap in the brand's real label artwork as the body textures. The UVs wrap the body cylindrically, with the front centre of the label at U = 0.5.
