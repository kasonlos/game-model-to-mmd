"""Render actual PBR shape-key expressions (not bone poses) for visual QA.
Usage: blender -b FILE -P render_expression_samples.py -- OUT_DIR [samples=...]
"""
import bpy, sys, os
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
outdir=argv[0]; only=set(argv[1:]) if len(argv)>1 else None
os.makedirs(outdir,exist_ok=True)
face=next(o for o in bpy.data.objects if o.type=='MESH' and '面部_Face' in o.name)
keys=face.data.shape_keys.key_blocks
names=['まばたき','笑い','怒り','びっくり','悲しい','あ','にやり２','恥ずかしい','ワ','なごみ','怒り目','笑い2']
if only: names=[n for n in names if n in only]
scene=bpy.context.scene; cam=scene.camera
loc=Vector((.24,-1.11,1.69)); target=Vector((0,.01,1.655)); cam.location=loc; cam.rotation_euler=(target-loc).to_track_quat('-Z','Y').to_euler(); cam.data.lens=105
scene.render.engine='CYCLES'; prefs=bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type='CUDA'; prefs.get_devices()
for d in prefs.devices: d.use=d.type=='CUDA'
scene.cycles.device='GPU'; scene.cycles.samples=64; scene.cycles.use_denoising=True
scene.render.resolution_x=820; scene.render.resolution_y=820; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
for name in names:
    for k in keys: k.value=0.0
    keys[name].value=1.0
    face.update_tag(); bpy.context.view_layer.update()
    scene.render.filepath=os.path.join(outdir,f"{name}.png")
    bpy.ops.render.render(write_still=True); print('MORPH_RENDERED',name,scene.render.filepath)
for k in keys: k.value=0.0
