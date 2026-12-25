"""Bare-bones OBJ: one object per group, flat colours, no textures, UVs or normals."""
from pathlib import Path
import bpy
import numpy as np

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / "export/lite"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "export/subway_car.blend"))

# textured materials become their average colour
def linear(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    b = m.node_tree.nodes.get("Principled BSDF")
    for n in [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]:
        px = np.array(n.image.pixels[:]).reshape(-1, 4)[:, :3].mean(axis=0)
        b.inputs["Base Color"].default_value = (*linear(px), 1)
        m.node_tree.nodes.remove(n)

dg = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
baked = {o: bpy.data.meshes.new_from_object(o.evaluated_get(dg)) for o in meshes}
for o, me in baked.items():
    o.modifiers.clear()
    o.data = me
groups = {}
for o in meshes:
    groups.setdefault(o.parent.name, []).append(o)
for name, obs in groups.items():
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
    bpy.ops.object.join()
    bpy.data.objects.remove(bpy.data.objects[name])
    obs[0].name = obs[0].data.name = name

bpy.ops.wm.obj_export(filepath=str(OUT / "subway_car_lite.obj"), global_scale=100,
                      export_triangulated_mesh=True, export_uv=False, export_normals=False,
                      export_materials=True, path_mode="STRIP")
