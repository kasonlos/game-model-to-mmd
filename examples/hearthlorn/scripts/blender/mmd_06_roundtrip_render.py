"""Render the freshly re-imported PMX via mmd_tools' Cycles material converter."""
import bpy, sys, os, time
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
out=argv[0]
scene=bpy.context.scene
mesh=next(o for o in bpy.data.objects if o.type=='MESH' and any(m.type=='ARMATURE' for m in o.modifiers))
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
print('RMW_BOUNDS',[(round(min((mesh.matrix_world@Vector(c))[i] for c in mesh.bound_box),3),round(max((mesh.matrix_world@Vector(c))[i] for c in mesh.bound_box),3)) for i in range(3)],'arm scale',tuple(arm.scale),'parent',arm.parent.name if arm.parent else None)
for o in bpy.context.selected_objects: o.select_set(False)
mesh.select_set(True); bpy.context.view_layer.objects.active=mesh
r=bpy.ops.mmd_tools.convert_materials_for_cycles(use_principled=True,clean_nodes=True)
print('RMW_CONVERT',r)
bpy.ops.mesh.primitive_plane_add(size=30,location=(0,0,0))
floor=bpy.context.object; floor.name='tmp_floor'
m=bpy.data.materials.new('tmp_floor_mat'); m.use_nodes=True
bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); bs.inputs['Base Color'].default_value=(0.035,0.05,0.085,1); bs.inputs['Roughness'].default_value=0.55
floor.data.materials.append(m)
def area(name,loc,target,energy,color,size):
    d=bpy.data.lights.new(name,'AREA'); d.energy=energy; d.color=color; d.shape='DISK'; d.size=size
    o=bpy.data.objects.new(name,d); scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
area('tmp_key',(2.4,-3.2,3.3),(0,0,1.15),300,(1.0,.86,.75),2.6)
area('tmp_fill',(-2.8,-2.0,1.9),(0,0,1.05),150,(.84,.9,1.0),3.0)
area('tmp_rim',(1.2,2.25,2.85),(0,0,1.28),420,(.62,.82,1.0),2.1)
cd=bpy.data.cameras.new('tmp_cam'); cd.lens=78; cam=bpy.data.objects.new('tmp_cam',cd); scene.collection.objects.link(cam)
loc=Vector((1.65,-4.3,1.25)); target=Vector((0,0.05,.93)); cam.location=loc; cam.rotation_euler=(target-loc).to_track_quat('-Z','Y').to_euler(); scene.camera=cam
scene.world=bpy.data.worlds.new('tmp_world'); scene.world.use_nodes=True; bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs['Color'].default_value=(.05,.065,.1,1); bg.inputs['Strength'].default_value=.35
scene.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type='CUDA'; prefs.get_devices()
for d in prefs.devices: d.use=d.type=='CUDA'
scene.cycles.device='GPU'; scene.cycles.samples=80; scene.cycles.use_denoising=True
scene.render.resolution_x=1000; scene.render.resolution_y=1400; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.filepath=out
scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'; scene.view_settings.exposure=0.0
os.makedirs(os.path.dirname(out),exist_ok=True)
t=time.time(); bpy.ops.render.render(write_still=True); print('RMW_DONE',out,time.time()-t)
