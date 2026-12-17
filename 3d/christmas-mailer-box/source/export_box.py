import bpy, bmesh, os, sys, shutil
OUT = sys.argv[sys.argv.index('--out') + 1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, 'christmas_mailer_box.blend'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -0.3
ng = 0
for o in sc.objects:          # C4D-safe meshes: no n-gons, no stray verts
    if o.type != 'MESH': continue
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    f5 = [f for f in bm.faces if len(f.verts) > 4]; ng += len(f5)
    bmesh.ops.triangulate(bm, faces=f5, quad_method='BEAUTY', ngon_method='BEAUTY')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.validate()
print('triangulated ngons', ng)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'christmas_mailer_box.blend'))
common = dict(object_types={'EMPTY', 'CAMERA', 'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE',
              axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', add_leaf_bones=False, bake_anim=False, use_custom_props=False)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'christmas_mailer_box.fbx'), path_mode='RELATIVE', embed_textures=False, **common)
bpy.ops.wm.obj_export(filepath=os.path.join(OUT, 'christmas_mailer_box.obj'), export_materials=True, path_mode='RELATIVE',
                      forward_axis='NEGATIVE_Z', up_axis='Y')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'christmas_mailer_box.glb'), export_format='GLB', export_cameras=True)
print('exported')
