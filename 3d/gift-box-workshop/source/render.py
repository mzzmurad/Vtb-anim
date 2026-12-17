import bpy, sys
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(a[3]) if len(a)>3 else 32
sc.cycles.use_denoising=True
sc.render.resolution_percentage=int(a[2]); sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'
sc.view_settings.exposure=-0.2
sc.render.filepath=a[1]; bpy.ops.render.render(write_still=True)
