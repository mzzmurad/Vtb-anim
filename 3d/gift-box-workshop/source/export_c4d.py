# C4D-safe exports: cleaned geometry (no n-gons, no degenerate faces, no stray verts),
# textures as external files next to the model, no embedded media, no area light.
import bpy, bmesh, os, sys, shutil
OUT = sys.argv[sys.argv.index('--out') + 1]
DST = os.path.join(OUT, 'c4d_safe'); os.makedirs(os.path.join(DST, 'textures'), exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'gift_box_workshop.blend'))
sc = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
stats = dict(ngons=0, degenerate=0)
for o in list(sc.objects):
    if o.type != 'MESH':
        continue
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))   # applies subdivision / solidify
    o.modifiers.clear()
    o.data = me
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bad = [f for f in bm.faces if f.calc_area() < 1e-10]
    stats['degenerate'] += len(bad)
    bmesh.ops.delete(bm, geom=bad, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    ng = [f for f in bm.faces if len(f.verts) > 4]
    stats['ngons'] += len(ng)
    bmesh.ops.triangulate(bm, faces=ng, quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.validate(clean_customdata=True)
# drop lights C4D's FBX/OBJ path can't map; keep the camera
for o in list(sc.objects):
    if o.type == 'LIGHT' and o.data.type == 'AREA':
        bpy.data.objects.remove(o)
# textures as plain files
bpy.ops.file.unpack_all(method='WRITE_LOCAL') if any(i.packed_file for i in bpy.data.images) else None
for im in bpy.data.images:
    if im.source != 'FILE': continue
    src = bpy.path.abspath(im.filepath)
    name = os.path.basename(src)
    if os.path.exists(src):
        shutil.copy(src, os.path.join(DST, 'textures', name))
    im.filepath = os.path.join(DST, 'textures', name)
print('cleaned', stats)
bpy.ops.export_scene.fbx(filepath=os.path.join(DST, 'gift_box_workshop_c4d.fbx'), object_types={'EMPTY', 'CAMERA', 'LIGHT', 'MESH'},
    use_mesh_modifiers=False, mesh_smooth_type='FACE', path_mode='RELATIVE', embed_textures=False,
    axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', add_leaf_bones=False, bake_anim=False,
    use_custom_props=False, use_tspace=False)
bpy.ops.wm.obj_export(filepath=os.path.join(DST, 'gift_box_workshop.obj'), export_selected_objects=False,
    apply_modifiers=False, export_materials=True, path_mode='RELATIVE', forward_axis='NEGATIVE_Z', up_axis='Y',
    export_object_groups=False, export_normals=True, export_uv=True)
print('done')
