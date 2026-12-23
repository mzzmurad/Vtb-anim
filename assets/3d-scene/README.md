# Christmas tray scene: 3D model for Cinema 4D

A 3D rebuild of the flat-lay Christmas key visual: the tree-shaped tray, the three glass baubles with glowing filament text (**100.000₼**, **26x**, **0%**), the layered paper tree with its snow cap and gold star, the megaphone, two clapperboards, frosted branches and the little sparkles.

![preview](preview.png)

Left: the reference image. Middle: the model from straight above. Right: the model at an angle.

## Files (`models/`)

| File | Use |
|---|---|
| `christmas_tray_scene.obj` + `.mtl` | Cinema 4D: **File › Merge…**, units **centimetres** |
| `christmas_tray_scene.glb` | Same scene as glTF (C4D 2023+, Blender, web viewers) |

## Layout and scale

Every object was placed from its pixel position in the reference image at **0.05 cm per pixel**, so the frame is **56.1 × 70.1 cm**, centred on the origin. The scene lies on the floor (Y is up), and the top of the image is −Z. To match the picture, look at it from the **Top** view: put a camera straight above at Y ≈ 150 cm, looking down. An orthographic (parallel) camera matches the image 1:1, so set its zoom to show 56 × 70 cm. If the scene comes in upside down after import, spin the camera 180° around its viewing axis.

## Objects

Each part is its own object, so you can re-material, hide or animate it separately.

- **Background**: the blue floor, with a 6 cm bleed around the frame.
- **Tray_Floor** and **Tray_Rim**: the tree-shaped tray. The rim is a rounded wall 1.35 cm high and 0.85 cm thick.
- **Tree_Tier_1…4**, **Tree_Snow_Cap** and **Star**: the stacked paper tree, which runs off the left edge like in the picture, plus its snow cap and the inflated gold star.
- **Ornament_100000_Manat_*, Ornament_26x_*, Ornament_0pct_***: each bauble has these parts:
  - `_Glass`: a hollow shell 0.32 cm thick.
  - `_Cap`: the gold cap, with eight raised snowflakes around it.
  - `_Loop`: the hanging ring.
  - `_Filament`: the glowing text.
  - `_Hanger`: the wire, knot and two leads holding the text.
  The text is traced from the Sacramento script font, the same as the bulbs in `../3d-bulbs`.
- **Megaphone_Horn**, **_Horn_Inside**, **_Driver**, **_Handle** and **_Collar**: the megaphone.
- **Clapper_Left_*** and **Clapper_Right_***: each has the board, white stripes, chalk lines and hinge screws.
- **Branch_Top**, **Branch_Right_Upper** and **Branch_Right_Lower**: the frosted leaves and needle sprays.
- **Sparkles**: the six small glowing stars.

## Materials

Colours were sampled from the reference image.

| Material | Suggested C4D setup |
|---|---|
| Background_Blue, Tray_Floor, Tray_Rim, Tree_Blue | Matte to satin blue; Tray_Rim is lighter |
| Snow_White | Soft white, slight subsurface |
| Gold | Metal, roughness ~0.2 (star, caps, loops, megaphone parts) |
| Glass_Green / Glass_Lime / Glass_Teal | Coloured glass: transparency with absorption colour, IOR 1.5 |
| Filament_Glow, Hanger_Wire | Luminance, warm yellow (plus Glow or bloom for the halo) |
| Megaphone_Blue / Megaphone_Light | Satin plastic |
| Clapper_Navy / Clapper_White / Silver | Satin plastic and metal |
| Pine_Frost | Pale blue, rough, with a little sheen |
| Sparkle_Glow | Luminance, white |

## Rebuilding

`python3 make_scene.py` regenerates `models/`. It needs `numpy`, `trimesh`, `shapely`, `mapbox_earcut`, `pillow` and `scikit-image`, and reuses the helpers in `../3d-bulbs`. Positions are the pixel lists near the top of the script (`TRAY`, `TIERS`, `SNOW`, `STAR`, `ORNAMENTS` and so on), so you can nudge any object by editing its pixel coordinates.
