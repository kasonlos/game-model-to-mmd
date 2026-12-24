"""Use SekaiBlender's bundled Convert-to-MMD + mmd_tools on the prepared copy."""
import bpy, sys, os, traceback
from mathutils import Vector

ROOT = r"E:\try-ai\Clockmaker_Blender"
argv = sys.argv[sys.argv.index("--") + 1 :]
out_path = argv[0]
stage = argv[1] if len(argv) > 1 else "all"
scene = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")

def select_arm_only():
    if arm.mode != "OBJECT":
        try: bpy.ops.object.mode_set(mode="OBJECT")
        except Exception: pass
    bpy.ops.object.select_all(action="DESELECT")
    arm.hide_set(False); arm.hide_viewport = False
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm

select_arm_only()
orig_names = {b.name for b in arm.data.bones}
print("MMD_STAGE_BEGIN", stage, "objects", [o.name for o in bpy.data.objects], "mode", arm.mode)

# ---- Mapping: our rig follows a Genshin/UE-like naming scheme. --------------
# In this rig Scapula is the clavicle, Shoulder is the upper-arm pivot,
# Elbow the forearm pivot, Wrist the hand pivot, Hip the thigh pivot, etc.
mapping = {
    "all_parents_bone": "Main",
    "upper_body_bone": "Spine1_M",
    "neck_bone": "Neck_M",
    "head_bone": "Head_M",
    "left_shoulder_bone": "Scapula_L",
    "right_shoulder_bone": "Scapula_R",
    "left_upper_arm_bone": "Shoulder_L",
    "right_upper_arm_bone": "Shoulder_R",
    "left_lower_arm_bone": "Elbow_L",
    "right_lower_arm_bone": "Elbow_R",
    "left_hand_bone": "Wrist_L",
    "right_hand_bone": "Wrist_R",
    "lower_body_bone": "Root_M",
    "left_thigh_bone": "Hip_L",
    "right_thigh_bone": "Hip_R",
    "left_calf_bone": "Knee_L",
    "right_calf_bone": "Knee_R",
    "left_foot_bone": "Ankle_L",
    "right_foot_bone": "Ankle_R",
    "left_toe_bone": "Toes_L",
    "right_toe_bone": "Toes_R",
    "left_eye_bone": "eye_L",
    "right_eye_bone": "eye_R",
}

for side, S in (("left", "L"), ("right", "R")):
    mapping[f"{side}_thumb_0"] = f"ThumbFinger1_{S}"
    mapping[f"{side}_thumb_1"] = f"ThumbFinger2_{S}"
    mapping[f"{side}_thumb_2"] = f"ThumbFinger3_{S}"
    for finger, orig in (("index", "IndexFinger"), ("middle", "MiddleFinger"), ("ring", "RingFinger"), ("pinky", "PinkyFinger")):
        for i in (1, 2, 3):
            mapping[f"{side}_{finger}_{i}"] = f"{orig}{i}_{S}"

for prop, val in mapping.items():
    if val not in orig_names:
        raise RuntimeError(f"Mapping source missing: {prop} -> {val}")
    setattr(scene, prop, val)

# The plugin auto-detects the chain between 上半身 and 首. Set it explicitly too.
mapping["upper_body2_bone"] = "Spine2_M"
mapping["upper_body3_bone"] = "Chest_M"
setattr(scene, "upper_body2_bone", "Spine2_M")
setattr(scene, "upper_body3_bone", "Chest_M")
print("MMD_MAPPED_PROPS", len(mapping))

def op(name, **kwargs):
    select_arm_only()
    print("MMD_CALL", name, kwargs, "mode", arm.mode)
    res = getattr(bpy.ops.object, name)(**kwargs)
    print("MMD_RETURN", name, res, "mode", arm.mode)
    if "FINISHED" not in res:
        raise RuntimeError(f"Operator {name} returned {res}")

if stage in ("all", "rename"):
    op("rename_to_mmd")
    print("MMD_AFTER_RENAME", len(arm.data.bones), [b.name for b in arm.data.bones if any(ord(c)>0x3000 for c in b.name)][:90])
if stage in ("all", "rename", "complete"):
    op("complete_missing_bones")
    print("MMD_AFTER_COMPLETE", len(arm.data.bones))
if stage in ("all", "rename", "complete", "ik"):
    op("add_mmd_ik")
    print("MMD_AFTER_IK", len(arm.data.bones), "constraints", sum(len(pb.constraints) for pb in arm.pose.bones))
if stage in ("all", "rename", "complete", "ik", "collections"):
    op("create_bone_group", use_presets=True)
    print("MMD_COLLECTIONS", [c.name for c in arm.data.collections])
if stage == "all":
    op("use_mmd_tools_convert")
    root = arm.parent
    print("MMD_ROOT", root.name if root else None, root.mmd_type if root else None, getattr(root, "mmd_root", None))
    print("MMD_OBJECTS", [(o.name,o.type,o.parent.name if o.parent else None,getattr(o,"mmd_type",None)) for o in bpy.data.objects])

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=out_path, compress=True)
print("MMD_SAVED", out_path, os.path.getsize(out_path))
