"""Step 5 of Convert-to-MMD: call its mmd_tools conversion entry point, then label model."""
import bpy, sys, os, json

argv = sys.argv[sys.argv.index("--") + 1 :]
out_path = argv[0]
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
if arm.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True); bpy.context.view_layer.objects.active = arm
print("USE_MMD_BEFORE", arm.name, "parent", arm.parent.name if arm.parent else None, "modes", arm.mode)
res = bpy.ops.object.use_mmd_tools_convert()
print("USE_MMD_RESULT", res)
root = arm.parent
print("USE_MMD_ROOT_FOUND", root, getattr(root, "mmd_type", None), getattr(root, "mmd_root", None))
if root is None or getattr(root, "mmd_type", None) != "ROOT":
    raise RuntimeError("Convert-to-MMD step 5 did not create an MMD root")

# User-requested bilingual MMD display names.
root.name = "钟表匠"
root.mmd_root.name = "钟表匠"
root.mmd_root.name_e = "Hearthlorn"
arm.name = "钟表匠_MMD_Armature"
print("USE_MMD_NAMES", root.name, root.mmd_root.name, root.mmd_root.name_e)
print("USE_MMD_OBJECTS", [(o.name, o.type, o.parent.name if o.parent else None, getattr(o,"mmd_type",None)) for o in bpy.data.objects])
print("USE_MMD_MESH_BONES", [(o.name, len(o.vertex_groups), len([m for m in o.modifiers if m.type=="ARMATURE"]), [m.name for m in o.data.materials]) for o in bpy.data.objects if o.type=="MESH"])
bpy.ops.wm.save_as_mainfile(filepath=out_path, compress=True)
print("USE_MMD_SAVED", out_path, os.path.getsize(out_path))
