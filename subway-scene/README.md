# Subway car scene

3D model of the subway-door frame, built to open in Cinema 4D.

| File | Use |
|---|---|
| `export/subway_car.fbx` | Main file for Cinema 4D (File > Open). Textures embedded. |
| `export/subway_car.glb` | Alternative for C4D versions with glTF import. |
| `export/subway_car.blend` | Blender source (uses `textures/`). |
| `preview.png` | Blender Cycles render from the scene camera. |

Objects are named and grouped (Walls, Doors, Windows, Benches, Handrails,
DrumStool, GuitarCase, Signs, Graffiti, Fittings, Ceiling, Floor, Lights).
Select `Camera` to get the reference framing (16:9).

Rebuild: `pip install bpy pillow numpy && python build.py --render`
(Pacifico and Permanent Marker fonts have their own open licences.)
