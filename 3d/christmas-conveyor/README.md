# Christmas roller conveyor (3D scene for Cinema 4D)

A 3D rebuild of `reference.webp`: a galvanised roller conveyor running diagonally through the frame, with silver-lilac tinsel along both rails and a tinsel Christmas tree behind it. The tree has blue-to-lime baubles and warm fairy lights. The camera was solved from the image: a 160 mm lens with the conveyor seen from about 22° above. Viewing through `Camera_Reference` lines the model up with the reference (see `compare_reference_vs_model.jpg`).

| File | Use |
|---|---|
| `christmas_conveyor.fbx` | **Open this in C4D.** Keep `textures/` next to it. Quads and triangles only (no n-gons), no embedded textures, includes the camera |
| `christmas_conveyor.obj` + `.mtl` | Fallback if the FBX gives trouble: geometry and materials only |
| `christmas_conveyor.glb` | glTF version |
| `christmas_conveyor.blend` | Blender source with the lights and render settings used for the preview |
| `christmas_conveyor_c4d.zip` | FBX + OBJ + textures in one download |

## Scene contents (units: metres; the conveyor runs along X)
```
ChristmasConveyor
├─ Conveyor     angle-iron side rails (web + top/bottom flanges), splice plates, hex bolts
├─ Rollers      73 steel rollers, Ø43 mm at 46.6 mm pitch, 42 cm between rails, with end caps and axle stubs
├─ Tinsel       Tinsel_Front (fluffy, outside the front rail) and Tinsel_Back. Each is a core tube plus thousands of foil strands
├─ Tree         silver-blue tinsel branch garlands, darker needle garlands, dark interior card
├─ Baubles      9 baubles, each with a cap. Gradient texture: blue at the top-left, lime at the bottom-right
├─ FairyLights  sagging wires + emissive bulbs
└─ Studio       teal floor (the lights are in the .blend only)
```

## Materials in C4D
- Steel, tinsel and caps are metallic. The look depends on reflections, so add an HDRI or Sky with a teal/blue environment.
- For the golden glow on the right of the reference, add a warm area light beyond the far (upper-right) end of the conveyor, about 1 m up.
- Set `FairyLight_Bulb` to luminance (orange, ~25) after import, because FBX emission does not always come through.

## How close it is
- **Matches the reference:** the layout, camera, conveyor direction, roller count and pitch, rail positions, tinsel paths, and bauble and light positions. They were back-projected from the reference pixels through the solved camera.
- **Approximate:** the tree is a set of tinsel garlands, not a full tree, because the reference only shows a strip of it. The tinsel is generated strands, so the individual strands differ.
- **Lighting:** the preview lighting is close but less warm and glowy than the reference. The reference has a strong bokeh/bloom look that is a render-stage effect.

## Rebuilding
With the Blender Python module (`pip install bpy pillow numpy scipy`), run from this folder:
```
python source/build_conv.py --out $PWD/out
python source/export_conv.py --out $PWD/out
```
