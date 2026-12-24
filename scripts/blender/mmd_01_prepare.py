"""Prepare a clean MMD working copy from the fixed PBR .blend (run in SekaiBlender 5.3)."""
import bpy, sys, os, json
from mathutils import Vector

ROOT = r"E:\try-ai\Clockmaker_Blender"
argv = sys.argv[sys.argv.index("--") + 1 :]
out_path = argv[0]

scene = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
char_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm]
print("PREP_LOADED", bpy.app.version_string, arm.name, len(arm.data.bones), [o.name for o in char_meshes])
print("PREP_WORLD_BEFORE", [[round(min((o.matrix_world @ Vector(c))[i] for c in o.bound_box), 4) for i in range(3)] for o in char_meshes])

# Keep only the character. The PBR lighting rig belongs to the other .blend.
for o in list(bpy.data.objects):
    if o != arm and o not in char_meshes:
        bpy.data.objects.remove(o, do_unlink=True)
for c in list(bpy.data.collections):
    if c.users == 0 or len(c.objects) == 0:
        try:
            bpy.data.collections.remove(c)
        except Exception:
            pass
scene.camera = None

# Bake the armature's FBX X+90° object rotation and the mesh parent transforms
# into local coordinates. This makes the skeleton Z-up in local space, which is
# what Convert-to-MMD's missing-bone builder and mmd_tools expect.
bpy.ops.object.select_all(action="DESELECT")
for o in [arm] + char_meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.context.view_layer.update()
print("PREP_ARM_MATRIX", [[round(v, 5) for v in row] for row in arm.matrix_world])
for o in char_meshes:
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    print("PREP_MESH_WORLD", o.name, "bounds", [round(min(p[i] for p in pts), 4) for i in range(3)], [round(max(p[i] for p in pts), 4) for i in range(3)], "matrix", [[round(v, 3) for v in r] for r in o.matrix_world])
for bn in ["Root_M", "Spine1_M", "Neck_M", "Head_M", "Scapula_L", "Shoulder_L", "Elbow_L", "Wrist_L", "Hip_L", "Knee_L", "Ankle_L", "Toes_L"]:
    b = arm.data.bones[bn]
    print("PREP_BONE", bn, "parent", b.parent.name if b.parent else None, "head", [round(v, 4) for v in b.head_local], "tail", [round(v, 4) for v in b.tail_local])

# Sanity: armature still deforms after applying transforms.
from mathutils import Quaternion
body = next(o for o in char_meshes if "身体_Body" in o.name)
dg = bpy.context.evaluated_depsgraph_get()
before = [(body.evaluated_get(dg).matrix_world @ v.co).copy() for v in body.evaluated_get(dg).data.vertices]
pb = arm.pose.bones["Shoulder_R"]; pb.rotation_mode = "QUATERNION"
arm_axis = arm.matrix_world.to_quaternion().inverted() @ Vector((0, 1, 0))
loc_axis = pb.bone.matrix_local.to_quaternion().inverted() @ arm_axis
pb.rotation_quaternion = Quaternion(loc_axis, 0.6)
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
after = [(body.evaluated_get(dg).matrix_world @ v.co).copy() for v in body.evaluated_get(dg).data.vertices]
print("PREP_DEFORM_MAX_DISPLACEMENT", max((a - b).length for a, b in zip(after, before)))
pb.rotation_quaternion = Quaternion((1, 0, 0, 0)); bpy.context.view_layer.update()

bpy.ops.wm.save_as_mainfile(filepath=out_path, compress=True)
print("PREP_SAVED", out_path)
