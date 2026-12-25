"""Plain OBJ export: triangles only, cleaned, no lights or camera, units in cm."""
from pathlib import Path
import bpy, bmesh

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / "export/obj"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "export/subway_car.blend"))

dg = bpy.context.evaluated_depsgraph_get()
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
baked = {o: bpy.data.meshes.new_from_object(o.evaluated_get(dg)) for o in meshes}
stats = dict(max_ngon=0, degenerate=0, non_finite=0)
for o, me in baked.items():
    stats["max_ngon"] = max([stats["max_ngon"]] + [len(p.vertices) for p in me.polygons])
    stats["degenerate"] += sum(p.area < 1e-10 for p in me.polygons)
    stats["non_finite"] += sum(not all(abs(c) < 1e6 for c in v.co) for v in me.vertices)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-5)
    bm.to_mesh(me)
    bm.free()
    o.modifiers.clear()
    o.data = me
print("SOURCE", stats)

# textures sit next to the OBJ so the .mtl can use bare file names
for img in bpy.data.images:
    if img.source == "FILE":
        path = OUT / Path(img.filepath).name
        path.write_bytes(Path(bpy.path.abspath(img.filepath)).read_bytes())
        img.filepath = str(path)

bpy.ops.wm.obj_export(filepath=str(OUT / "subway_car.obj"), global_scale=100,
                      export_triangulated_mesh=True, export_materials=True, path_mode="STRIP")
