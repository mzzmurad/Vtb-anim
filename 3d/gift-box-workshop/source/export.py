import bpy, os, sys
OUT=sys.argv[sys.argv.index('--out')+1]
bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT,'gift_box_workshop.blend'))
src=bpy.data.objects.get('Chair_Source')
if src: bpy.data.objects.remove(src)          # instances keep the mesh data
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=128; sc.cycles.use_denoising=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'; sc.view_settings.exposure=-0.2
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'gift_box_workshop.blend'), compress=True)
for o in sc.objects:
    if o.type=='MESH' and o.data.users>1: o.data=o.data.copy()
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT,'gift_box_workshop.fbx'), object_types={'EMPTY','CAMERA','LIGHT','MESH'},
    use_mesh_modifiers=True, mesh_smooth_type='FACE', path_mode='COPY', embed_textures=True,
    axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', use_custom_props=False, add_leaf_bones=False, bake_anim=False)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'gift_box_workshop.glb'), export_format='GLB', export_apply=True,
    export_cameras=True, export_lights=True)
tris=sum(sum(len(p.vertices)-2 for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().polygons) for o in sc.objects if o.type=='MESH')
print('objects',len([o for o in sc.objects if o.type=='MESH']),'tris',tris)
