# Nariman Narimanov metro station, Baku

Modelled from one reference photo. Posters are made-up artwork, not real adverts.

| File | Use |
|---|---|
| `export/narimanov.fbx` | Main file for Cinema 4D. Textures embedded, camera and lights included. |
| `export/obj/narimanov.obj` | Plain OBJ (centimetres), no camera or lights. |
| `preview.png` | Blender Cycles render from the scene camera. |

Scene: 28 columns on a shared mesh, about 70 m of platform. Groups: Columns,
Floor, Ceiling, Vaults, Walls, Tracks, Posters, Signs, Furniture, Lights.

Camera match in C4D: 16.6 mm focal length, 36 mm sensor, 1410x885 render,
position X -12, Y 160, Z 0 cm, looking down the platform, horizon 72 px (8%) below
the image centre (Film Offset Y).

Rebuild: `pip install bpy pillow numpy && python build.py --render`
