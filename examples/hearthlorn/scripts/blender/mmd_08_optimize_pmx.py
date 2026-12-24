"""Round-2 PMX postprocessor: aligned bone display, accessory physics, optional facial morphs."""
import bpy, sys, os, json, re, math, collections
from mathutils import Vector, Euler
from bl_ext.user_default.mmd_tools.core import pmx

ROOT = r"E:\try-ai\Clockmaker_Blender"
argv=sys.argv[sys.argv.index('--')+1:]
inp,out=argv[0],argv[1]
work=os.path.join(ROOT,"_work")
m=pmx.load(inp)
B=m.bones; n=len(B); byname={b.name:i for i,b in enumerate(B)}
children=collections.defaultdict(list)
for i,b in enumerate(B):
    if b.parent is not None and b.parent>=0: children[b.parent].append(i)
rig=json.load(open(os.path.join(ROOT,"05_verification","物理骨权重中心.json"),encoding="utf-8"))
weight_by_name={r["name"]:r for r in rig}

# ------------------------------------------------------------------ alignment
def is_facial(i):
    par=B[i].parent; seen=set()
    while par is not None and par>=0 and par not in seen:
        if B[par].name=='joint_face': return True
        seen.add(par); par=B[par].parent
    return False

# For standard MMD deform chains, make the displayed tail point to the joint's primary child.
MAIN={
 '上半身':'上半身2','上半身2':'上半身3','上半身3':'首','首':'頭',
 '右肩':'右腕','右腕':'右ひじ','右ひじ':'右手首','右手首':'右中指１',
 '左肩':'左腕','左腕':'左ひじ','左ひじ':'左手首','左手首':'左中指１',
 '右足':'右ひざ','右ひざ':'右足首','右足首':'右足先EX',
 '左足':'左ひざ','左ひざ':'左足首','左足首':'左足先EX',
}
# straight spine controls. Values are PMX-space tail offsets.
MANUAL_VECTOR={'センター':(0.0,-3.5,0.0),'グルーブ':(0.0,1.5,0.0),'腰':(0.0,1.65,0.0),'頭':(0.0,1.65,0.0),
               '右目':(-0.169,-0.013,-0.541),'左目':(0.169,-0.013,-0.541)}
for i,b in enumerate(B):
    nm=b.name
    if b.isIK: continue
    if nm in MANUAL_VECTOR:
        b.displayConnection=MANUAL_VECTOR[nm]; continue
    target=None
    if nm in MAIN and MAIN[nm] in byname: target=byname[MAIN[nm]]
    elif i in (0,1) or nm in ('腰',): pass
    elif children[i]:
        cs=children[i]
        if nm.endswith('_JNT'):
            def score(c):
                r=weight_by_name.get(B[c].name,{})
                return (r.get('weight_sum',0), -c)
            target=max(cs,key=score)
        else:
            # helper/eye/twist bones: follow the most heavily weighted direct child
            def score2(c):
                r=weight_by_name.get(B[c].name,{})
                return (r.get('weight_sum',0), -c)
            target=max(cs,key=score2)
    if target is not None and target!=i and B[target].parent==i:
        b.displayConnection=int(target); continue
    # Leaves: continue smoothly beyond the parent->child segment instead of using the raw FBX local axis.
    if b.parent is not None and b.parent>=0:
        p=B[b.parent]; dx=b.location[0]-p.location[0]; dy=b.location[1]-p.location[1]; dz=b.location[2]-p.location[2]
        L=math.sqrt(dx*dx+dy*dy+dz*dz)
        if L>1e-5:
            oldlen=0.0
            if isinstance(b.displayConnection,(tuple,list)):
                oldlen=math.sqrt(sum(float(v)*v for v in b.displayConnection))
            if oldlen<=0: oldlen=min(max(L,0.25),1.0)
            oldlen=min(max(oldlen,0.18),0.75)
            b.displayConnection=(dx/L*oldlen,dy/L*oldlen,dz/L*oldlen)

# Hide the 68 raw HSR facial-control helper bones from the MMD operation UI; keep 左目/右目
# visible for eye movement. Their skin weights are untouched and procedural morphs use them.
hidden=[]
for i,b in enumerate(B):
    if is_facial(i) and b.name not in ('左目','右目'):
        b.visible=False; hidden.append(b.name)
    if b.name in ('joint_face','joint_skin_GRP') or (b.name.startswith('eye_') or b.name.startswith('eyebrow_') or b.name.startswith('eyelid')):
        b.visible=False
for bn in ('Collar_M_JNT',):
    pass
changed_tail=sum(1 for b in B if isinstance(b.displayConnection,int))
print("ALIGNMENT visible_control_bones",sum(1 for b in B if b.visible),"hidden_facial",len(hidden),"int_child_tails",changed_tail)

# -------------------------------------------------------------------- physics
# Rebuild this section from scratch so tuning runs never append a second set.
m.rigids=[]; m.joints=[]
# Accessory JNT chains from the original rig already carry skin weights.  Each
# weighted JNT gets a dynamic body; two unweighted roots act as static anchors.
# The eight non-JNT parents and selected large body bones get static colliders.
JNT={i for i,b in enumerate(B) if b.name.endswith('_JNT')}
dynamic={i for i in JNT if weight_by_name.get(B[i].name,{}).get('verts',0)>0}
static_jnt=JNT-dynamic

def rigid(name_e,bone_idx,loc,mode,typ,size,mass,group,mask,fric=.5,bounce=0.0,va=1.0,ra=1.0,rot=(0.0,0.0,0.0)):
    r=pmx.Rigid(); r.name=name_e; r.name_e=name_e; r.bone=bone_idx
    r.collision_group_number=group; r.collision_group_mask=mask
    r.type=typ; r.size=list(size); r.location=list(loc); r.rotation=list(rot)
    r.mass=float(mass); r.velocity_attenuation=float(va); r.rotation_attenuation=float(ra)
    r.bounce=float(bounce); r.friction=float(fric); r.mode=mode
    m.rigids.append(r); return len(m.rigids)-1

def is_hair(nm): return nm.startswith('Hair_')
def is_fur(nm): return nm.startswith('ShoulderFur')
def is_coat(nm): return nm.startswith(('Coat','Collar','ShouderSleeve','ElbowSleeve'))
def is_ribbon(nm): return any(k in nm for k in ('Lace','Bow','Ribbon','Necklace'))
def is_metal(nm): return any(k in nm for k in ('Watch','Telescope','BeltPart','ClothBut','Scapula1','Chain'))
def group_for(nm):
    if is_hair(nm): return 1
    if is_coat(nm) or is_fur(nm): return 2
    return 3
def radius_for(nm):
    if is_hair(nm):
        if nm.startswith('Hair_BM'): return 0.25
        return 0.105
    if is_fur(nm): return 0.36
    if is_coat(nm):
        if nm.startswith(('CoatHem','Coat_A')): return 0.42
        if nm.startswith('Collar'): return 0.28
        return 0.28
    if nm.startswith(('Telescope','ChestWatchPart','ChestWatch_R')): return 0.22
    if is_ribbon(nm): return 0.12
    if 'Belt' in nm: return 0.15
    return 0.16
def mass_for(nm,depth=0):
    # Reference Gepard cloak/hair chains: heavy root, progressively lighter tips.
    if is_hair(nm): base,decay=(3.0,.83) if nm.startswith('Hair_BM') else (1.8,.82)
    elif is_fur(nm): base,decay=3.0,.82
    elif is_coat(nm): base,decay=5.0,.83
    elif is_metal(nm): base,decay=1.2,.88
    elif is_ribbon(nm): base,decay=1.4,.86
    elif 'Belt' in nm: base,decay=1.5,.86
    else: base,decay=1.4,.85
    return max(.16,base*(decay**depth))
def limits_for(nm):
    # Only swing around the two horizontal/rest axes.  Y (twist about the capsule/vertical) is locked, as in Gepard.
    if is_hair(nm): a=.07 if nm.startswith('Hair_BM') else .055
    elif is_fur(nm): a=.095
    elif is_coat(nm): a=.135
    elif is_metal(nm): a=.03
    elif is_ribbon(nm): a=.085
    elif 'Belt' in nm: a=.07
    else: a=.06
    return (a,0.0,a)

def capsule_rot_for(direction):
    """PMX Euler -> mmd_tools/Blender uses rotation_euler=(-rx,-rz,-ry), mode YXZ.
    Find the rotation taking local Z onto the joint->child chain direction."""
    d=Vector((direction[0],direction[2],direction[1]))
    if d.length<1e-7: return (0.0,0.0,0.0)
    e=d.normalized().to_track_quat('Z','Y').to_euler('YXZ')
    return (-float(e.x),-float(e.z),-float(e.y))

depth={}
for i in sorted(dynamic):
    p=B[i].parent
    depth[i]=(depth[p]+1 if p in depth else 0)

ALLMASK=0xFFFF
# static structural bodies: the one per non-JNT parent is also its joint anchor.
anchor_parents=sorted({B[i].parent for i in JNT if B[i].parent not in JNT})
anchor_rigid={}; static_bodies=[]
# Round 4: joint anchors are NOT collision shapes.  Keep them tiny and masked out;
# dedicated, region-grouped inner-body capsules below do collision.
anchor_radius={}
for p in anchor_parents:
    nm=B[p].name; r=.08
    idx=rigid('ANC_'+nm,p,B[p].location,*[pmx.Rigid.MODE_STATIC,pmx.Rigid.TYPE_SPHERE,(r,0.0,0.0),1.0,0,0x0000])
    anchor_rigid[p]=idx; static_bodies.append((B[p].name,r))
# Dedicated collision-only static capsules.  Radii are INSIDE the body by roughly
# one cloth-capsule radius: collision effective radius = r_static + r_cloth.
# This matches the actual surface without starting deeply embedded in resting cloth.
# group G4=torso core; G5/G6=right/left arm; G7/G8=right/left leg.
G_CORE,G_RARM,G_LARM,G_RLEG,G_LLEG=4,5,6,7,8
CLOTH_BIT=1<<2   # dynamic cloth group is 2
ACCESSORY_BIT=1<<3  # ribbons/laces/belts/metal accessories group
BODY_COLLISION_BITS=CLOTH_BIT|ACCESSORY_BIT
def hit_capsule(label,bone_name,pa,pb,radius,grp):
    assert bone_name in byname,bone_name
    va=Vector(pa); vb=Vector(pb); dv=vb-va; h=dv.length; c=(va+vb)*.5
    rr=capsule_rot_for(dv)
    rigid('HIT_'+label,byname[bone_name],list(c),pmx.Rigid.MODE_STATIC,pmx.Rigid.TYPE_CAPSULE,(radius,h,0.0),1.0,grp,BODY_COLLISION_BITS,rot=rr)

# Torso uses overlapping vertical columns like the reference Gepard upper-body rig.
# Attached to standard spine bones so the collider follows every VMD rotation.
hit_capsule('Pelvis','下半身',(0,12.95,0.05),(0,14.35,0.05),.82,G_CORE)
hit_capsule('Abdomen','上半身',(0,14.10,0.0),(0,15.20,0.0),.88,G_CORE)
hit_capsule('MidChest','上半身2',(0,15.10,0.03),(0,16.20,0.03),.92,G_CORE)
hit_capsule('UpperChest_R','上半身3',(-.55,16.30,0.03),(-.55,18.05,0.03),1.02,G_CORE)
hit_capsule('UpperChest_L','上半身3',(.55,16.30,0.03),(.55,18.05,0.03),1.02,G_CORE)

# Limb capsules follow the actual PMX joints, slightly inside the skin surface.
for side,suf,garm,gleg in (('右','R',G_RARM,G_RLEG),('左','L',G_LARM,G_LLEG)):
    hit_capsule('UpperArm_'+suf,side+'腕',B[byname[side+'腕']].location,B[byname[side+'ひじ']].location,.34,garm)
    hit_capsule('Forearm_'+suf,side+'ひじ',B[byname[side+'ひじ']].location,B[byname[side+'手首']].location,.28,garm)
    hit_capsule('Thigh_'+suf,side+'足',B[byname[side+'足']].location,B[byname[side+'ひざ']].location,.48,gleg)
    hit_capsule('Calf_'+suf,side+'ひざ',B[byname[side+'ひざ']].location,B[byname[side+'足首']].location,.31,gleg)

# Round 5: six additional *weighted accessory-part bones* were present in the skin
# but had no rigid body in round 4.  They are rigid/following parts (shoulder,
# elbow, hip), so they are mode0 follow-bone capsules rather than loose pendulums.
# Centers/radii are measured from their actual PBR weighted vertices.
PART_SPECS=[
 ('ShoulderPart1_R','右腕','右ひじ',(-3.326,16.393,.611),.50,1.30,G_RARM),
 ('ShoulderPart1_L','左腕','左ひじ',(3.422,16.335,.409),.50,1.30,G_LARM),
 ('ElbowPart1_R','右ひじ','右手首',(-5.466,13.771,.494),.36,1.05,G_RARM),
 ('ElbowPart1_L','左ひじ','左手首',(5.619,13.799,.619),.32,.95,G_LARM),
 ('HipPart1_R','右足','右ひざ',(-.988,8.609,.202),.50,2.80,G_RLEG),
 ('HipPart1_L','左足','左ひざ',(1.022,9.254,.069),.50,2.80,G_LLEG),
]
for pname,limb,child,center,rr,hh,gg in PART_SPECS:
    assert pname in byname and limb in byname and child in byname
    dv=Vector(B[byname[child]].location)-Vector(B[byname[limb]].location)
    rigid('PART_'+pname,byname[pname],list(center),pmx.Rigid.MODE_STATIC,pmx.Rigid.TYPE_CAPSULE,(rr,hh,0.0),1.0,gg,BODY_COLLISION_BITS,rot=capsule_rot_for(dv))
print("PHYSICS_ATTACHED_PARTS",[(r.name,m.bones[r.bone].name,r.collision_group_number,r.collision_group_mask,round(float(r.size[0]),2),round(float(r.size[1]),2)) for r in m.rigids if r.name.startswith('PART_')])

def cloth_mask(nm):
    # Selective whitelist per chain: torso always, then matching arms for collar/sleeve,
    # and both legs for hanging coat tails.  Fur/other ribbons stay isolated as before.
    if is_fur(nm): return (1<<G_CORE)|(1<<G_RARM)  # shoulder fur is on character-right shoulder
    if not is_coat(nm):
        # Group-3 laces, chains, watch/ribbons, belts, telescope: let them collide
        # with the inner body too (fur was handled above; hair keeps its own dynamics).
        return 0 if is_hair(nm) else sum((1<<g) for g in (G_CORE,G_RARM,G_LARM,G_RLEG,G_LLEG))
    core=1<<G_CORE
    if nm.startswith(('ShouderSleeve','ElbowSleeve')):
        return core | (1<<(G_RARM if nm.endswith('_R') or '_R_' in nm or '_R_' in nm else G_LARM))
    if nm.startswith('Collar'):
        # side letters in original names: _R / _FR / _BR are character-right (x<0)
        right=any(k in nm for k in ('_R','_FR','_BR'))
        return core | (1<<(G_RARM if right else G_LARM))
    if nm.startswith('Coat_') or nm.startswith('CoatHemBase_L'):
        return core | (1<<G_LARM) | (1<<G_LLEG)
    return core | (1<<G_RLEG) | (1<<G_LLEG)

jt_by_bone={}
for i in sorted(dynamic):
    nm=B[i].name; g=group_for(nm); rad=radius_for(nm)
    # Collision-isolation test: coarse static spheres overlapped the accessory roots.
    mask=cloth_mask(nm)
    # Put the body COM at the skinned weight centroid of its piece, NOT at the joint pivot.
    # This offset is essential: a sphere centred on its joint would have no gravity torque.
    wd=weight_by_name.get(nm); loc=list(B[i].location)
    # Capsule axis follows the pivot->primary child (or parent->pivot for a leaf),
    # exactly like the working capsules in the Gepard reference.  Capsules have
    # much larger rotational inertia than tiny spheres and avoid wild flapping.
    cs=[c for c in children[i] if c in dynamic]
    if cs:
        c=max(cs,key=lambda j: weight_by_name.get(B[j].name,{}).get('weight_sum',0))
        dv=Vector(B[c].location)-Vector(B[i].location)
    else:
        p=B[i].parent; dv=Vector(B[i].location)-Vector(B[p].location)
    h=dv.length
    if h<1e-4:
        dv=Vector(loc)-Vector(B[i].location); h=max(dv.length,.08)
    # Round-4 collision geometry: as in Gepard's working capsules, place the body
    # centre on the chain axis at pivot + half the segment length.  The old
    # weighted-cloud centroid could be off-axis and make a tilted capsule pass
    # through its own torso collider at rest.
    loc=list(Vector(B[i].location)+dv.normalized()*(h*.5))
    rad=min(rad,max(.035,h*.46))
    rot=capsule_rot_for(dv)
    dm=pmx.Rigid.MODE_DYNAMIC if is_hair(nm) else pmx.Rigid.MODE_DYNAMIC_BONE
    damp=.99 if is_hair(nm) else .98
    jt_by_bone[i]=rigid('PHY_'+nm,i,loc,*[dm,pmx.Rigid.TYPE_CAPSULE,(rad,h,0.0),mass_for(nm,depth[i]),g,mask],va=damp,ra=damp,rot=rot)
# Unweighted JNT roots are static anchors for their moving children.
for i in sorted(static_jnt):
    nm=B[i].name
    rad=.48 if nm=='Collar_M_JNT' else .38
    jt_by_bone[i]=rigid('COL_'+nm,i,B[i].location,pmx.Rigid.MODE_STATIC,pmx.Rigid.TYPE_SPHERE,(rad,0.0,0.0),1.0,0,0x0000)

joints_created=0
for i in sorted(dynamic):
    b=B[i]; p=b.parent
    if p is None: continue
    if p in jt_by_bone: pr=jt_by_bone[p]
    elif p in anchor_rigid: pr=anchor_rigid[p]
    else: continue
    nm=b.name; lim=limits_for(nm)
    j=pmx.Joint(); j.name='JNT_'+nm; j.name_e='JNT_'+nm; j.mode=pmx.Joint.MODE_SPRING6DOF
    j.src_rigid=pr; j.dest_rigid=jt_by_bone[i]; j.location=list(b.location); j.rotation=(0.0,0.0,0.0)
    j.minimum_location=(0.0,0.0,0.0); j.maximum_location=(0.0,0.0,0.0)
    j.minimum_rotation=(-lim[0],-lim[1],-lim[2]); j.maximum_rotation=lim
    j.spring_constant=(0.0,0.0,0.0); j.spring_rotation_constant=(0.0,0.0,0.0)
    m.joints.append(j); joints_created+=1
print("PHYSICS rigids",len(m.rigids),"static",sum(1 for r in m.rigids if r.mode==0),"dynamic",sum(1 for r in m.rigids if r.mode!=0),"mode1",sum(1 for r in m.rigids if r.mode==1),"mode2",sum(1 for r in m.rigids if r.mode==2),"joints",len(m.joints),"dynamic_bones",len(dynamic),"unweighted_static_jnt",len(static_jnt))
print("PHYSICS_HITS",[(r.name,r.collision_group_number,round(float(r.size[0]),2),round(float(r.size[1]),2)) for r in m.rigids if r.name.startswith('HIT_')])
print("PHYSICS_COLLIDING_CLOTH",sum(1 for i in dynamic if cloth_mask(B[i].name)),"ISOLATED_CLOTH",[B[i].name for i in dynamic if is_coat(B[i].name) and not cloth_mask(B[i].name)])
print("PHYSICS_COLLISION_MASKS",dict(collections.Counter(cloth_mask(B[i].name) for i in dynamic)))
print("PHYSICS_ANCHORS",static_bodies)
print("PHYSICS_MISSING_PARENT",[B[i].name for i in sorted(dynamic) if B[i].parent not in jt_by_bone and B[i].parent not in anchor_rigid])

# Facial morph metadata (shape keys -> PMX VertexMorph were already exported by mmd_tools).
if len(argv)>2:
    morph_report=json.load(open(argv[2],encoding="utf-8"))
    info={r["name"]:r for r in morph_report}
    for mo in m.morphs:
        r=info.get(mo.name)
        if r:
            mo.name_e=r["name_e"]; mo.category=int(r["category"])
        else:
            print("MORPH_UNMAPPED",mo.name)
    print("MORPHS",len(m.morphs),"BY_CATEGORY",dict(collections.Counter(mo.category for mo in m.morphs)),"BYTES",sum(len(mo.offsets) for mo in m.morphs))
    m.comment = (
        "钟表匠 / 失乡客（Hearthlorn）｜崩坏：星穹铁道 4.8 Watchmaker_00。\n"
        "眼部按 PBR 确认版恢复：眼白/眼部高光/眼影独立材质；配件为胶囊刚体与限位关节（参照已有效MMD模型质量梯度/阻尼/姿态）；45 个表情 Morph（原始面部骨权重烘焙）。\n"
        "Converted with SekaiBlender 5.3 Convert-to-MMD + mmd_tools; round-3 capsule cloth physics and layered expression set postprocessed.\n"
    )
    m.comment_e = (
        "The Watchmaker / Hearthlorn (Watchmaker_00) - Honkai: Star Rail 4.8.\n"
        "Approved eye-white grading; capsule accessory rigid-body/joint physics with graded masses and damping; 45 vertex facial morphs baked from the original 72-bone face rig.\n"
        "Converted with SekaiBlender 5.3, Convert-to-MMD and mmd_tools."
    )

# Save. Texture paths loaded absolute are rewritten relative to the destination by pmx.save.
os.makedirs(os.path.dirname(out),exist_ok=True)
for t in m.textures:
    t.path=os.path.basename(t.path)
pmx.save(out,m)
print("OPTIMIZED_SAVED",out,os.path.getsize(out),"bones",len(m.bones),"morphs",len(m.morphs),"rigids",len(m.rigids),"joints",len(m.joints))
