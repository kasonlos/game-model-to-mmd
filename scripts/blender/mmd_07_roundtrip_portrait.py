"""Render a face portrait of the freshly re-imported PMX using mmd_tools' Cycles material conversion."""
import bpy, sys, os, time
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
out=argv[0]
scene=bpy.context.scene
mesh=next(o for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers))
for o in bpy.context.selected_objects: o.select_set(False)
mesh.select_set(True); bpy.context.view_layer.objects.active=mesh
r=bpy.ops.mmd_tools.convert_materials_for_cycles(use_principled=True,clean_nodes=True)
print('RMP_CONVERT',r)
def area(name,loc,target,energy,color,size):
    d=bpy.data.lights.new(name,'AREA'); d.energy=energy; d.color=color; d.shape='DISK'; d.size=size
    o=bpy.data.objects.new(name,d); scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
area('tmp_portrait_key',(1.6,-2.6,2.6),(0,0,1.65),160,(1.0,.9,.82),2.2)
area('tmp_portrait_fill',(-1.7,-2.0,1.9),(0,0,1.65),80,(.82,.9,1.0),2.4)
area('tmp_portrait_rim',(0.8,1.8,2.4),(0,0,1.68),150,(.62,.82,1.0),2.0)
cd=bpy.data.cameras.new('tmp_portrait_cam'); cd.lens=85.0; cam=bpy.data.objects.new('tmp_portrait_cam',cd); scene.collection.objects.link(cam)
loc=Vector((0.24,-1.11,1.69)); target=Vector((0.0,0.01,1.655)); cam.location=loc; cam.rotation_euler=(target-loc).to_track_quat('-Z','Y').to_euler(); scene.camera=cam
scene.world=bpy.data.worlds.new('tmp_portrait_world'); scene.world.use_nodes=True; bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs['Color'].default_value=(.045,.06,.09,1); bg.inputs['Strength'].default_value=.45
scene.render.engine='CYCLES'; prefs=bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type='CUDA'; prefs.get_devices()
for d in prefs.devices: d.use=d.type=='CUDA'
scene.cycles.device='GPU'; scene.cycles.samples=128; scene.cycles.use_denoising=True
scene.render.resolution_x=1100; scene.render.resolution_y=1100; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.filepath=out
scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'; scene.view_settings.exposure=0.0
os.makedirs(os.path.dirname(out),exist_ok=True)
t=time.time(); bpy.ops.render.render(write_still=True); print('RMP_DONE',out,time.time()-t)
