"""Build real facial-expression vertex morphs on the PBR Face mesh from the original facial bone rig.

The source FBX has no BlendShapes; its high-resolution face rig (72 bones) is the expression source.
Each morph below is baked from an actual weighted pose, then stored as a shape key.
"""
import bpy, sys, os, json
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
out_blend=argv[0]
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE'); face=next(o for o in bpy.data.objects if '面部_Face' in o.name)
if arm.mode!='OBJECT': bpy.ops.object.mode_set(mode='OBJECT')

def spec():
    return {}
def add(dst,name,vals):
    a=dst.setdefault(name,[0.0,0.0,0.0])
    for i,v in enumerate(vals): a[i]+=v
def merge(dst,src,scale=1.0):
    for n,v in src.items(): add(dst,n,[x*scale for x in v])

def blink(scale=1.0):
    d={}
    for s in 'LR':
        for p in ('inn','M','out'):
            add(d,'eyeup_'+p+'_'+s,[0,-.0105*scale,0]); add(d,'eyedn_'+p+'_'+s,[0,.0025*scale,0])
    return d
def squint(up=1.0,down=1.0):
    d={}
    for s in 'LR':
        for p in ('inn','M','out'):
            add(d,'eyeup_'+p+'_'+s,[0,-.0020*up,0]); add(d,'eyedn_'+p+'_'+s,[0,.0048*down,0])
    return d
def brows(inner=0,mid=0,outer=0):
    d={}
    for s in 'LR':
        for part,val in (('Inn',inner),('Mid',mid),('Out',outer)):
            if val:
                add(d,'brow_'+part+'_'+s,[0,val,0]); add(d,'eyebrow_'+part+'_'+s,[0,val,0])
    return d
def raise_cheeks(v):
    d={'chhek_L':[0,v,0],'chhek_R':[0,v,0]}; return d
def corners(up=0,out=0,down_in=0):
    d={}
    for s,m in (('L',1),('R',-1)):
        add(d,'lipConner_'+s,[out*m,up,0])
    return d
def mouth_a(scale=1.0):
    d={}
    add(d,'lipLower_M',[0,-.0060*scale,0]); add(d,'mouthLower_M',[0,-.0035*scale,0]); add(d,'lipUpper_M',[0,.0015*scale,0])
    for s,m in (('L',1),('R',-1)):
        add(d,'lipLower_00_'+s,[.0010*m,-.0050*scale,0]); add(d,'lipLower_01_'+s,[.0020*m,-.0050*scale,0])
        add(d,'lipConner_'+s,[.0018*m,-.0015*scale,0])
    return d
def mouth_i():
    d={}
    for s,m in (('L',1),('R',-1)):
        add(d,'lipConner_'+s,[.0060*m,.0015,0])
        add(d,'lipUpper_00_'+s,[.0023*m,.0010,0]); add(d,'lipUpper_01_'+s,[.0023*m,.0010,0])
        add(d,'lipLower_00_'+s,[.0023*m,.0015,0]); add(d,'lipLower_01_'+s,[.0023*m,.0015,0])
    add(d,'lipUpper_M',[0,-.0010,0]); add(d,'lipLower_M',[0,.0010,0])
    return d
def mouth_u():
    d={}
    for s,m in (('L',1),('R',-1)):
        add(d,'lipConner_'+s,[-.0030*m,0,0])
        add(d,'lipUpper_00_'+s,[-.0015*m,.0015,0]); add(d,'lipUpper_01_'+s,[-.0015*m,.0015,0])
        add(d,'lipLower_00_'+s,[-.0015*m,-.0010,0]); add(d,'lipLower_01_'+s,[-.0015*m,-.0010,0])
    add(d,'lipUpper_M',[0,.0025,0]); add(d,'lipLower_M',[0,-.0025,0])
    return d
def mouth_e(scale=1.0):
    d={}
    for s,m in (('L',1),('R',-1)):
        add(d,'lipConner_'+s,[.0040*m,.0015,0])
        add(d,'lipUpper_01_'+s,[.0025*m,.0010,0]); add(d,'lipLower_01_'+s,[.0025*m,-.0010,0])
        add(d,'lipLower_00_'+s,[.0015*m,-.0025*scale,0]); add(d,'lipLower_M',[0,-.0015*scale,0])
    add(d,'lipUpper_M',[0,.0020,0]); add(d,'mouthLower_M',[0,-.0010,0])
    return d
def mouth_o():
    d={}
    for s,m in (('L',1),('R',-1)):
        add(d,'lipConner_'+s,[-.0018*m,-.0008,0])
        add(d,'lipUpper_00_'+s,[.0015*m,.0018,0]); add(d,'lipUpper_01_'+s,[.0015*m,.0018,0])
        add(d,'lipLower_00_'+s,[.0025*m,-.0040,0]); add(d,'lipLower_01_'+s,[.0025*m,-.0040,0])
    add(d,'lipLower_M',[0,-.0055,0]); add(d,'mouthLower_M',[0,-.0025,0]); add(d,'lipUpper_M',[0,.0030,0])
    return d
def smile(scale=1.0,lip_only=False):
    d={}
    for s,m in (('L',1),('R',-1)):
        add(d,'lipConner_'+s,[.0038*m*scale,.0032*scale,0]); add(d,'lipUpper_01_'+s,[.0018*m*scale,.0015*scale,0]); add(d,'lipUpper_00_'+s,[.0010*m*scale,.0008*scale,0]); add(d,'lipLower_01_'+s,[.0016*m*scale,.0012*scale,0])
    if not lip_only:
        merge(d,raise_cheeks(.0030*scale)); merge(d,squint(scale,scale))
    return d

PRESETS=[]
def reg(name,name_e,category,build):
    PRESETS.append((name,name_e,category,build()))

reg('まばたき','Blink',2,lambda:blink(1.0))
# explicit one-sided winks
def wink(side):
    d={}
    for p in ('inn','M','out'):
        add(d,'eyeup_'+p+'_'+side,[0,-.0105,0]); add(d,'eyedn_'+p+'_'+side,[0,.0025,0])
    return d
reg('ウィンク右','Wink (character right / viewer left)',2,lambda:wink('R'))
reg('ウィンク左','Wink (character left / viewer right)',2,lambda:wink('L'))
reg('笑い','Joyful Smile',4,lambda:smile(1.0))
reg('にこり','Gentle Smile',4,lambda:smile(.72,True))
reg('社交微笑','Soft Polite Smile',4,lambda:smile(.48,False))
d={}; merge(d,squint(1.0,1.0)); d.update(brows(inner=.0015,mid=.0015,outer=.0015)); merge(d,smile(.85,True)); reg('照れ','Shy / Bashful',4,lambda:d)
d={}; d.update(brows(inner=.0015,mid=.0007)); merge(d,squint(.38,.45)); merge(d,smile(.34,True)); reg('やさしい','Gentle',4,lambda:d)
reg('怒り','Angry',4,lambda:{})
d=PRESETS[-1][3]
for s in 'LR':
    for p in ('inn','M','out'): add(d,'eyeup_'+p+'_'+s,[0,-.0038,0])
    add(d,'brow_Inn_'+s,[0,-.0045,0]); add(d,'eyebrow_Inn_'+s,[0,-.0045,0]); add(d,'brow_Mid_'+s,[0,-.0015,0]); add(d,'eyebrow_Mid_'+s,[0,-.0015,0]); add(d,'brow_Out_'+s,[0,.0025,0]); add(d,'eyebrow_Out_'+s,[0,.0025,0]); add(d,'lipConner_'+s,[-.001 if s=='L' else .001,-.0025,0])
add(d,'lipLower_M',[0,-.0010,0])
d={}; merge(d,brows(inner=.0045,mid=.0015,outer=-.0025)); merge(d,squint(.25,.38)); d.update(corners(-.0040)); add(d,'lipLower_01_L',[0,-.001,0]); add(d,'lipLower_01_R',[0,-.001,0]); reg('悲しい','Sad',4,lambda:d)
d={}; merge(d,brows(inner=.0032,mid=.0008,outer=-.0015)); merge(d,squint(.50,.65)); d.update(corners(-.0022)); reg('困る','Troubled',4,lambda:d)
d={}; merge(d,blink(.55)); merge(d,squint(1.0,0)); add(d,'lipUpper_M',[0,-.0010,0]); add(d,'lipLower_M',[0,.0010,0]); reg('ジト目','Half-lidded / Unimpressed',4,lambda:d)
reg('びっくり','Surprised',4,lambda:{})
d=PRESETS[-1][3]
for s in 'LR':
    for p in ('inn','M','out'): add(d,'eyeup_'+p+'_'+s,[0,.0040,0]); add(d,'eyedn_'+p+'_'+s,[0,-.0020,0])
    for part in ('Inn','Mid','Out'): add(d,'brow_'+part+'_'+s,[0,.0070,0]); add(d,'eyebrow_'+part+'_'+s,[0,.0070,0])
add(d,'lipUpper_M',[0,.0030,0]); add(d,'lipLower_M',[0,-.0080,0])
for s,m in (('L',1),('R',-1)):
    add(d,'lipUpper_00_'+s,[.0025*m,.0015,0]); add(d,'lipUpper_01_'+s,[.0025*m,.0015,0]); add(d,'lipLower_00_'+s,[.004*m,-.0040,0]); add(d,'lipLower_01_'+s,[.004*m,-.0040,0]); add(d,'lipConner_'+s,[.0035*m,0,0])
d={}; merge(d,brows(inner=-.0020,mid=-.0008,outer=.0004)); add(d,'lipConner_L',[0,-.0012,0]); add(d,'lipConner_R',[0,-.0012,0]); add(d,'lipUpper_M',[0,-.0004,0]); reg('真面目','Serious',4,lambda:d)
d={}; merge(d,brows(inner=.0030,mid=.0006,outer=-.0012)); merge(d,squint(.55,.3)); merge(d,smile(.55,True)); reg('困った笑顔','Awkward Smile',4,lambda:d)
reg('あ','Mouth A (open)',3,lambda:mouth_a(1.0))
reg('あ２','Mouth A (wide open)',3,lambda:mouth_a(1.32))
reg('い','Mouth I (teeth spread)',3,lambda:mouth_i())
reg('う','Mouth U (rounded small)',3,lambda:mouth_u())
reg('え','Mouth E (mid open)',3,lambda:mouth_e(1.0))
reg('え１','Mouth E (wider)',3,lambda:mouth_e(1.25))
reg('お','Mouth O (round open)',3,lambda:mouth_o())
reg('口角上げ','Mouth Corners Up',3,lambda:smile(.75,True))
reg('口角下げ','Mouth Corners Down',3,lambda:corners(-.0040))
reg('口横広げ','Mouth Wide',3,lambda:{**{n:[v[0]*1.55,v[1],0] for n,v in mouth_i().items()},'lipLower_M':[0,.0010,0]})
# narrow: pull corners inward, slightly lower upper sides
d={}
for s,m in (('L',1),('R',-1)):
    add(d,'lipConner_'+s,[-.0033*m,0,0]); add(d,'lipUpper_01_'+s,[-.0020*m,.0008,0]); add(d,'lipLower_01_'+s,[-.0020*m,.0008,0])
reg('口横縮げ','Mouth Narrow',3,lambda:d)
# pain / flinch
d={}; merge(d,blink(.72)); merge(d,brows(inner=-.0035,mid=-.0010,outer=.0010)); merge(d,mouth_e(.9)); d.update(corners(-.0020)); reg('痛み','Flinch / Pain',4,lambda:d)
# Battle stunned: asymmetric brows/eyes and slack mouth
d={}; merge(d,blink(.42)); add(d,'eyeup_M_L',[0,-.0030,0]); add(d,'eyedn_M_L',[0,.0020,0]); merge(d,brows(inner=.0025,mid=.0010,outer=-.0010)); d.update(mouth_e(.55)); reg('ぼんやり','Dazed / Stunned',4,lambda:d)

# --- Round-3: align coverage/names with the supplied working MMD models ---
# Those models expose layered eyes, a neutral/closed set and multiple smile strengths.
# The following are additional weighted-rig poses, not mere renamed copies.
reg('ウィンク２','Wink 2 (playful)',2,lambda:{**wink('R'),**smile(.62,True)})
d={}
for s,m in (('L',1),('R',-1)):
    add(d,'lipConner_'+s,[.0039*m,.0030,0]); add(d,'lipUpper_01_'+s,[.0015*m,.0011,0]); add(d,'lipLower_01_'+s,[.0014*m,.0009,0])
merge(d,squint(.22,.18)); merge(d,brows(inner=-.0006)); reg('にやり','Smirk / Confident',4,lambda:d)
d={}; merge(d,squint(.48,.42)); merge(d,brows(inner=-.0010,mid=-.0004)); merge(d,smile(.80,True)); add(d,'lipConner_L',[.0007,.0005,0]); reg('にやり２','Smirk 2 / Sly',4,lambda:d)
d={}; merge(d,squint(1.0,1.0)); merge(d,brows(inner=.0008,mid=.0005)); merge(d,smile(.95,True)); reg('にやり３','Smirk 3 / Delighted',4,lambda:d)
d=mouth_a(1.28); merge(d,raise_cheeks(.0022)); d.update(corners(.0035,.0035)); merge(d,squint(.55,.8)); merge(d,brows(inner=.0012,mid=.0016,outer=.0012)); reg('ワ','Open-mouth Cheer (WA)',4,lambda:d)
d={}
for s,m in (('L',1),('R',-1)):
    add(d,'lipConner_'+s,[-.0017*m,0,0]); add(d,'lipUpper_00_'+s,[-.0008*m,.0005,0]); add(d,'lipLower_00_'+s,[-.0008*m,.0005,0])
add(d,'lipUpper_M',[0,-.0010,0]); add(d,'lipLower_M',[0,.0011,0]); reg('ん','Closed-mouth Hum (N)',3,lambda:d)
d={}; d.update(brows(inner=.0020,mid=.0008,outer=.0002)); merge(d,squint(.42,.58)); merge(d,smile(.42,True)); merge(d,raise_cheeks(.0012)); reg('なごみ','Soothing Warm Smile',4,lambda:d)
d={}; merge(d,squint(.95,.95)); merge(d,brows(inner=.0022,mid=.0015,outer=.0010)); merge(d,smile(.80,True)); add(d,'chhek_L',[-.0014,0,0]); add(d,'chhek_R',[.0014,0,0]); reg('恥ずかしい','Embarrassed / Bashful',4,lambda:d)
d={}; merge(d,brows(inner=.0048,mid=.0018,outer=-.0028)); merge(d,squint(.28,.43)); d.update(corners(-.0042)); add(d,'lipLower_01_L',[0,-.0012,0]); add(d,'lipLower_01_R',[0,-.0012,0]); reg('悲しむ','Sad / Melancholy',4,lambda:d)
d={}; merge(d,brows(inner=-.0048,mid=-.0017,outer=.0026)); 
for s in 'LR':
    for p in ('inn','M','out'): add(d,'eyeup_'+p+'_'+s,[0,-.0036,0])
reg('怒り目','Angry Eyes',2,lambda:d)
d={}; merge(d,squint(.76,.78)); merge(d,smile(.84,True)); merge(d,raise_cheeks(.0021)); reg('笑い1','Joyful Smile 1 (medium)',4,lambda:d)
d={}; merge(d,squint(1.18,1.18)); merge(d,smile(1.05,True)); merge(d,raise_cheeks(.0030)); d.update(brows(inner=.0015,mid=.0015,outer=.0015)); reg('笑い2','Joyful Smile 2 (bright)',4,lambda:d)
d=mouth_a(.65); merge(d,squint(.55,.55)); merge(d,brows(inner=.0012,mid=.0015,outer=.0015)); d.update(corners(.0020,.0020)); reg('びっくり1','Surprised 1 (soft)',4,lambda:d)
d={}
for s,m in (('L',1),('R',-1)):
    add(d,'lipConner_'+s,[-.0040*m,0,0]); add(d,'lipUpper_01_'+s,[-.0024*m,.001,0]); add(d,'lipLower_01_'+s,[-.0024*m,.001,0]); add(d,'lipUpper_00_'+s,[-.0025*m,0,0]); add(d,'lipLower_00_'+s,[-.0025*m,0,0])
reg('口横狭め','Mouth Narrower',3,lambda:d)
d={'lipUpper_M':[0,.0018,0]}
for s,m in (('L',1),('R',-1)):
    add(d,'lipUpper_01_'+s,[0,.0012,0]); add(d,'lipUpper_00_'+s,[0,.0006,0]); add(d,'lipConner_'+s,[0,.0006,0])
reg('口上','Upper Lip Up',3,lambda:d)
d={'lipLower_M':[0,-.0022,0]}
for s,m in (('L',1),('R',-1)):
    add(d,'lipLower_01_'+s,[0,-.0012,0]); add(d,'lipLower_00_'+s,[0,-.0007,0]); add(d,'lipConner_'+s,[0,-.0010,0])
reg('口下','Lower Lip Down',3,lambda:d)
d={}; merge(d,brows(inner=-.0012,mid=-.0004)); merge(d,squint(.32,.28)); d.update(corners(-.0020)); merge(d,raise_cheeks(.0012)); add(d,'lipLower_M',[0,-.0007,0]); reg('ムッ','Pout / Sulky',4,lambda:d)

print('MORPH_DEFS',len(PRESETS),[(n,e) for n,e,c,_ in PRESETS])
# dense/symmetric safety mapping of bone names
unknown=[]
for _,_,_,d in PRESETS:
    for n in d:
        if n not in arm.pose.bones: unknown.append(n)
if unknown: raise RuntimeError(sorted(set(unknown)))

# Evaluate all poses before adding shape keys.
for pb in arm.pose.bones:
    pb.rotation_mode='QUATERNION'; pb.location=(0,0,0); pb.rotation_quaternion=(1,0,0,0); pb.scale=(1,1,1)
# Rebuilding over an existing expression-enabled file is supported: discard only
# previously-baked facial keys, restore the unchanged facial rig at rest, then bake
# the complete expanded set below from original weighted skin.
if face.data.shape_keys is not None:
    face.shape_key_clear()
if face.data.shape_keys is not None:
    raise RuntimeError('existing face shape keys were not cleared')
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
basis_eval=[v.co.copy() for v in face.evaluated_get(dg).data.vertices]
basis_orig=[v.co.copy() for v in face.data.vertices]
print('BASIS_MAX_DIFF',max((basis_eval[i]-basis_orig[i]).length for i in range(len(basis_eval))))
deltas=[]; report=[]
for name,name_e,cat,moves in PRESETS:
    for pb in arm.pose.bones: pb.location=(0,0,0)
    for bn,v in moves.items(): arm.pose.bones[bn].location=v
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); ef=face.evaluated_get(dg); em=ef.data
    # evaluated local coords; armature rest is identity local deformation
    delta=[em.vertices[i].co-basis_eval[i] for i in range(len(basis_eval))]
    maxd=max(d.length for d in delta); nchanged=sum(1 for d in delta if d.length>0.00001); deltamean=sum(d.length for d in delta)/len(delta)
    if maxd<0.00005 or nchanged<10: raise RuntimeError(f'Empty morph: {name} {maxd} {nchanged}')
    deltas.append(delta); report.append({'name':name,'name_e':name_e,'category':cat,'changed_vertices':nchanged,'max_displacement_m':round(maxd,6),'mean_displacement_m':round(deltamean,6)})
    print('MORPH_BAKED',name,'changed',nchanged,'max',round(maxd,5),'mean',round(deltamean,6))
for pb in arm.pose.bones: pb.location=(0,0,0)
bpy.context.view_layer.update()

# Rebuild key block values from the original rest coordinates.
face.shape_key_add(name='Basis',from_mix=False)
for (name,name_e,cat,moves),delta in zip(PRESETS,deltas):
    kb=face.shape_key_add(name=name,from_mix=False); kb.value=0.0
    for i,d in enumerate(delta): kb.data[i].co=basis_eval[i]+d
face.data.shape_keys.name='CTRL_钟表匠_表情ShapeKeys'
face.data.shape_keys.use_relative=True
face['expression_morphs']=json.dumps(report,ensure_ascii=False)
face['expression_method']='Baked from original 72-bone facial rig weights; vertex deltas at rest; no facial bones removed.'
arm['expression_count']=len(PRESETS)
# Make the PBR rig readable: thin sticks, and hide the 66 raw HSR facial helper controls from the viewport.
# They remain fully functional/deforming and drive the shape-key baker; only their display is hidden.
def descendants(b):
    return [b]+[c for ch in b.children for c in descendants(ch)]
hidden=0
for b in descendants(arm.data.bones['joint_face']):
    if b.name not in ('eye_L','eye_R'):
        try:
            b.hide=True; hidden+=1
        except Exception:
            pass
arm.data.display_type='STICK'
arm.show_in_front=False
arm['expression_display_hidden_helper_bones']=hidden
arm['physics_reference']='Secondary-motion rigid bodies and joints are authored in the exported PMX (214 rigid bodies, 193 joints); PBR rig remains kinematic.'
print('ARM_DISPLAY hidden_facial_helpers',hidden,'display_type',arm.data.display_type)
print('EXPRESSIONS_DONE',len(PRESETS),'TOTAL_KEYS',len(face.data.shape_keys.key_blocks))
bpy.ops.wm.save_as_mainfile(filepath=out_blend,compress=True)
open(os.path.splitext(out_blend)[0]+'_morph_report.json','w',encoding='utf-8').write(json.dumps(report,ensure_ascii=False,indent=1))
print('SAVED',out_blend,os.path.getsize(out_blend))
