"""Independently re-import the delivered PMX with SekaiBlender's mmd_tools and report."""
import bpy, sys, os
argv=sys.argv[sys.argv.index('--')+1:]
pmx=argv[0]
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes,bpy.data.armatures,bpy.data.materials,bpy.data.images,bpy.data.actions):
    for b in list(datablocks):
        if b.users==0: datablocks.remove(b)
print('IMPORT_BEGIN',pmx,bpy.app.version_string)
res=bpy.ops.mmd_tools.import_model(filepath=pmx,scale=0.08,types={'MESH','ARMATURE','MORPHS','DISPLAY','PHYSICS'},clean_model=True,rename_bones=False,log_level='WARNING')
print('IMPORT_RESULT',res)
roots=[o for o in bpy.data.objects if getattr(o,'mmd_type',None)=='ROOT']
for r in roots: print('IMPORT_ROOT',r.name,repr(r.mmd_root.name),repr(r.mmd_root.name_e))
arm=next((o for o in bpy.data.objects if o.type=='ARMATURE' and o.parent and getattr(o.parent,'mmd_type',None)=='ROOT'),None)
if arm:
    print('IMPORT_ARM',arm.name,len(arm.data.bones),'roots',[b.name for b in arm.data.bones if b.parent is None])
    print('IMPORT_CONCOUNT',sum(len(pb.constraints) for pb in arm.pose.bones))
meshes=[o for o in bpy.data.objects if o.type=='MESH']
for o in meshes:
    print('IMPORT_MESH',o.name,len(o.data.vertices),len(o.data.polygons),'mats',[m.name if m else None for m in o.data.materials],'uv',[u.name for u in o.data.uv_layers],'vg',len(o.vertex_groups),'mods',[(m.type,getattr(m,'object',None).name if getattr(m,'object',None) else None) for m in o.modifiers])
for m in bpy.data.materials:
    mm=getattr(m,'mmd_material',None)
    if mm:
        print('IMPORT_MAT',m.name,'name_j',mm.name_j,'name_e',mm.name_e,'texrel',mm.texture_rel_path,'alpha',mm.alpha)
for i in bpy.data.images:
    if i.source=='FILE': print('IMPORT_IMG',i.name,list(i.size),i.filepath,bool(i.packed_file),i.has_data)
print('IMPORT_ACTIONS',len(bpy.data.actions),'SHAPEKEYS',[(o.name,len(o.data.shape_keys.key_blocks) if o.data.shape_keys else 0) for o in meshes])
out=argv[1] if len(argv)>1 else None
if out:
    bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
    print('IMPORT_SAVED',out)
