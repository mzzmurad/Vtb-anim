# Clean up and export the conveyor scene for Cinema 4D (FBX + OBJ) and glTF.
import bpy, bmesh, os, sys
OUT = sys.argv[sys.argv.index('--out') + 1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'christmas_conveyor.blend'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'
src = bpy.data.objects.get('Roller_src')
if src: bpy.data.objects.remove(src)
for o in sc.objects:          # single-user meshes so FBX material slots stay right
    if o.type == 'MESH' and o.data.users > 1:
        o.data = o.data.copy()
ng = 0
for o in sc.objects:          # C4D-safe: no n-gons, no stray verts
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    f5 = [f for f in bm.faces if len(f.verts) > 4]; ng += len(f5)
    bmesh.ops.triangulate(bm, faces=f5, quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.validate()
print('triangulated ngons', ng)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'christmas_conveyor.blend'))
common = dict(object_types={'EMPTY', 'CAMERA', 'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='FACE',
              axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', add_leaf_bones=False, bake_anim=False, use_custom_props=False)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'christmas_conveyor.fbx'), path_mode='RELATIVE', embed_textures=False, **common)
bpy.ops.wm.obj_export(filepath=os.path.join(OUT, 'christmas_conveyor.obj'), export_materials=True, path_mode='RELATIVE',
                      forward_axis='NEGATIVE_Z', up_axis='Y')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'christmas_conveyor.glb'), export_format='GLB', export_cameras=True)
print('exported', sum(len(o.data.polygons) for o in sc.objects if o.type == 'MESH'), 'faces')
