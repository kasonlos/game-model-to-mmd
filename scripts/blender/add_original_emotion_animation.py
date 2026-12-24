"""Recovered original Watchmaker emotions -> PBR armature Actions + original-derived shape keys.

Input curves were decoded from the original game Emo_Watchmaker_00_* AnimationClips
(AnimeStudio + corrected SR short-index-array fallback).  Paths are CRC32-matched
to original face-bone transform paths.  Only rotations are applied here; every value
is the original sampled absolute local rotation mapped into the imported FBX rest frame.
"""
import bpy, sys, os, json, math
from mathutils import Quaternion, Matrix
ROOT=r"E:\try-ai\Clockmaker_Blender"
argv=sys.argv[sys.argv.index('--')+1:]; out_blend=argv[0]
curves=json.load(open(os.path.join(ROOT,'05_verification','原版表情曲线_映射数据.json'),encoding='utf-8'))
metrics=json.load(open(os.path.join(ROOT,'05_verification','原版表情曲线_峰值数据.json'),encoding='utf-8'))
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE'); face=next(o for o in bpy.data.objects if o.type=='MESH' and '面部_Face' in o.name)
if arm.animation_data and arm.animation_data.action: arm.animation_data.action=None
if arm.animation_data and arm.animation_data.nla_tracks:
    for tr in arm.animation_data.nla_tracks: tr.mute=True
for pb in arm.pose.bones:
    pb.rotation_mode='QUATERNION'; pb.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()

def rest_rel_quat(b):
    m=b.matrix_local.copy()
    if b.parent: m=b.parent.matrix_local.inverted() @ m
    return m.to_quaternion()
restq={b.name:rest_rel_quat(b) for b in arm.data.bones}
mapped=sorted(curves['Ani_Default']['samples'][0]['bones'].keys())
for n in mapped: assert n in arm.pose.bones and n in restq

def quat_for(name, q_xyzw):
    qa=Quaternion((q_xyzw[3],q_xyzw[0],-q_xyzw[1],-q_xyzw[2])); qa.normalize()
    return restq[name].inverted() @ qa
def set_pose(sample):
    for n in mapped: arm.pose.bones[n].rotation_quaternion=quat_for(n,sample['bones'][n]['q'])
    bpy.context.view_layer.update()
def reset_pose():
    for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()

# --- Original motion Actions (60 fps, original seconds converted to frames) ---
reset_pose(); scene=bpy.context.scene
if scene.render.fps!=60: scene.render.fps=60; scene.render.fps_base=1.0
make_actions=[]
for short,clip in curves.items():
    act=bpy.data.actions.new('原版_'+short)
    # Use one fcurve per quaternion component per bone; keep quaternions sign-continuous.
    prev={}
    for n in mapped:
        comps=[[] for _ in range(4)]
        for sample in clip['samples']:
            q=quat_for(n,sample['bones'][n]['q']); vals=[q.w,q.x,q.y,q.z]
            if n in prev and sum(a*b for a,b in zip(vals,prev[n]))<0: vals=[-v for v in vals]
            prev[n]=vals
            for i in range(4): comps[i].append((sample['time']*60.0,vals[i]))
        for i in range(4):
            fc=act.fcurves.new(data_path='pose.bones["%s"].rotation_quaternion'%n,index=i)
            fc.keyframe_points.add(len(comps[i]))
            for kp,(f,v) in zip(fc.keyframe_points,comps[i]): kp.co=(f,v); kp.interpolation='LINEAR'
            fc.update()
    act.use_fake_user=True; make_actions.append(act.name)
    print('ORIGINAL_ACTION',act.name,'fcurves',len(act.fcurves),'keys',len(clip['samples']),'duration',clip['duration'])
if arm.animation_data is None: arm.animation_data_create()
arm.animation_data.action=None; reset_pose()
scene.frame_start=0; scene.frame_end=max(round(c['duration']*60.0) for c in curves.values())

# --- Original peaks -> extra relative Shape Keys, without touching the original 45 ---
keys=face.data.shape_keys.key_blocks
if len(keys)!=46: raise RuntimeError('expected Basis + 45 previously approved shape keys, got %d'%len(keys))
if face.data.shape_keys.animation_data: face.data.shape_keys.animation_data_clear()
for k in keys: k.value=0.0
reset_pose(); dg=bpy.context.evaluated_depsgraph_get(); basis=[v.co.copy() for v in face.evaluated_get(dg).data.vertices]
if face.data.shape_keys.key_blocks[0].data[0].co != basis[0]: raise RuntimeError('Basis coords mismatch')
report=[]; label_map={'Ani_Blink':'原版_瞬き','Ani_CloseEye':'原版_閉眼','Ani_PhotoGraph_Gentle':'原版_微笑','Ani_PhotoGraph_Angry':'原版_怒り','Ani_PhotoGraph_Shy':'原版_照れ','Ani_PhotoGraph_Surprise':'原版_驚き','Ani_PhotoGraph_Trouble':'原版_困り','Ani_Battle_Hit':'原版_被撃','Ani_Battle_Stun':'原版_眩暈','Ani_Idleshow':'原版_待機','Ani_Default':'原版_通常'}
for short in ['Ani_Default','Ani_CloseEye','Ani_PhotoGraph_Gentle','Ani_PhotoGraph_Angry','Ani_PhotoGraph_Shy','Ani_PhotoGraph_Surprise','Ani_PhotoGraph_Trouble','Ani_Blink','Ani_Idleshow','Ani_Battle_Hit','Ani_Battle_Stun']:
    clip=curves[short]; idx=metrics[short]['peak']['index']; sample=clip['samples'][idx]; reset_pose(); set_pose(sample)
    ev=face.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; delta=[ev.vertices[i].co-basis[i] for i in range(len(basis))]
    md=max(d.length for d in delta); nchg=sum(d.length>1e-5 for d in delta); mean=sum(d.length for d in delta)/len(delta)
    name=label_map[short]; kb=face.shape_key_add(name=name,from_mix=False); kb.value=0.0
    for i,d in enumerate(delta): kb.data[i].co=basis[i]+d
    rec={'name':name,'name_e':'Original_'+short.replace('Ani_PhotoGraph_','Photo_'),'source_clip':'Emo_Watchmaker_00_'+short,'category':2,'changed_vertices':nchg,'max_displacement_m':round(md,6),'mean_displacement_m':round(mean,6),'peak_time_seconds':sample['time'],'peak_sample_index':idx,'method':'original game facial animation absolute rotations at sampled peak; no procedural tuning'}
    report.append(rec); print('ORIGINAL_MORPH',name,short,'peak',idx,round(sample['time'],4),'changed',nchg,'max',round(md,6),'mean',round(mean,7))
reset_pose()
face['original_emotion_morphs']='11 original-derived shapes appended after approved45; see 05_verification/原版表情Morph报告.json'
arm['original_emotion_actions']=json.dumps(make_actions,ensure_ascii=False)
arm['original_emotion_method']='Recovered source Emo_Watchmaker_00_* AnimationClips; mapped absolute facial rotations at 60fps; see 03_scripts/add_original_emotion_animation.py'
scene['original_emotion_actions']=','.join(make_actions)
bpy.ops.wm.save_as_mainfile(filepath=out_blend,compress=True)
json.dump(report,open(os.path.join(ROOT,'05_verification','原版表情Morph报告.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('ORIGINAL_EMOTIONS_SAVED',out_blend,os.path.getsize(out_blend),'actions',len(make_actions),'shapekeys',len(face.data.shape_keys.key_blocks))
