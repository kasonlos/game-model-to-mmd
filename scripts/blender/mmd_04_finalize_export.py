"""Finalize MMD metadata/materials and export the portable PMX from SekaiBlender."""
import bpy, sys, os, json
from mathutils import Vector

ROOT = r"E:\try-ai\Clockmaker_Blender"
argv = sys.argv[sys.argv.index("--") + 1 :]
out_pmx = argv[0]
out_blend = argv[1] if len(argv) > 1 else None

root = next(o for o in bpy.data.objects if getattr(o, "mmd_type", None) == "ROOT")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE" and o.parent == root)
print("FINAL_ROOT", root.name, root.mmd_root.name, root.mmd_root.name_e, arm.name, len(arm.data.bones))

# Remove the plugin's hidden backup armature and the old auxiliary Face_Mask
# sheet. The real eye overlays now live on the Face mesh's original submeshes.
for o in list(bpy.data.objects):
    if "backup" in o.name and o.type == "ARMATURE":
        print("FINAL_REMOVE_BACKUP", o.name)
        bpy.data.objects.remove(o, do_unlink=True)
eye = next((o for o in bpy.data.objects if "EyeSpecular" in o.name), None)
if eye:
    print("FINAL_REMOVE_ADDITIVE_OVERLAY", eye.name)
    bpy.data.objects.remove(eye, do_unlink=True)

root.name = "钟表匠"
root.mmd_root.name = "钟表匠"
root.mmd_root.name_e = "Hearthlorn"
arm.name = "钟表匠_MMD_Armature"
comment_zh = (
    "钟表匠 / 失乡客（Hearthlorn）｜来源：崩坏：星穹铁道 4.8，Watchmaker_00 角色模型。\n"
    "由 SekaiBlender 5.3 的 Convert-to-MMD 与 mmd_tools 转换；标准 MMD 骨骼、腿部 IK。"
)
comment_en = (
    "The Watchmaker / Hearthlorn (Mikhail) - Honkai: Star Rail 4.8 Watchmaker_00.\n"
    "Converted with SekaiBlender 5.3, Convert-to-MMD and mmd_tools. Standard MMD bones and leg IK."
)
for text_name, body in (("ModelComment", comment_zh), ("ModelComment_EN", comment_en)):
    txt = bpy.data.texts.get(text_name) or bpy.data.texts.new(text_name)
    txt.clear()
    txt.write(body)
root.mmd_root.comment_text = "ModelComment"
root.mmd_root.comment_e_text = "ModelComment_EN"

# ---------------------------------------------------------------------------
# Tidy three control-pivot positions produced by Convert-to-MMD's generic
# missing-bone pass. Its センター/グルーブ/腰 were placed at z=0.53/0.85/1.03 m.
# For useful MMD posing they belong at the hips. Keep the bone roll/direction
# exactly as created, shift the three non-deforming control pivots together to
# the hip, and keep 下半身/上半身 attached at the waist as the plugin built them.
# The weighted bones themselves are left untouched.
# ---------------------------------------------------------------------------
if arm.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="DESELECT")
arm.select_set(True); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
ebs = arm.data.edit_bones
pivot = Vector((0.0, 0.0063, 1.03))
for nm in ("センター", "グルーブ", "腰"):
    eb = ebs[nm]
    old_head = eb.head.copy(); old_tail = eb.tail.copy()
    direction = old_tail - old_head
    eb.head = (old_head.x, pivot.y, pivot.z)
    eb.tail = eb.head + direction
    print("FINAL_CONTROL_PIVOT", nm, "head", [round(v,4) for v in eb.head], "tail", [round(v,4) for v in eb.tail])
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()

def setup_material(blender_name, name_j, name_e, diffuse, ambient, specular, shininess,
                   toon_index, edge_color=None, edge_weight=1.0, shadows=True, alpha=1.0):
    mat = bpy.data.materials.get(blender_name)
    if mat is None:
        print("FINAL_MAT_MISSING", blender_name)
        return
    mm = mat.mmd_material
    mm.name_j = name_j
    mm.name_e = name_e
    mm.diffuse_color = diffuse
    mm.ambient_color = ambient
    mm.specular_color = specular
    mm.shininess = shininess
    mm.alpha = alpha
    mm.is_double_sided = True
    mm.enabled_drop_shadow = shadows
    mm.enabled_self_shadow_map = shadows
    mm.enabled_self_shadow = shadows
    mm.is_shared_toon_texture = True
    mm.shared_toon_texture = toon_index
    if edge_color is not None:
        mm.enabled_toon_edge = True
        mm.edge_color = edge_color
        mm.edge_weight = edge_weight
    else:
        mm.enabled_toon_edge = False
    mm.sphere_texture_type = "0"
    mm.texture_rel_path = ""
    mm.comment = "Clockmaker / Hearthlorn - Star Rail Watchmaker_00; converted for MMD"
    # Exporter reads the base texture from the node named mmd_base_tex. Show which
    # image is wired to guarantee a readable manifest.
    base = mat.node_tree.nodes.get("mmd_base_tex") if mat.node_tree else None
    print("FINAL_MAT", blender_name, "->", name_j, "|", name_e, "| tex", base.image.name if base and base.image else None,
          "| diffuse", list(mm.diffuse_color), "| ambient", list(mm.ambient_color), "| toon", mm.shared_toon_texture)

setup_material("MAT_钟表匠_身体_Body", "身体", "Body",
               (0.96, 0.96, 0.96), (0.60, 0.60, 0.64), (0.07, 0.07, 0.08), 8.0,
               1, edge_color=(0.035, 0.040, 0.075, 1.0), edge_weight=1.0, shadows=True)
setup_material("MAT_钟表匠_面部_Face", "面部", "Face",
               (0.94, 0.88, 0.87), (0.68, 0.635, 0.615), (0.02, 0.02, 0.02), 4.0,
               1, edge_color=None, shadows=False)
setup_material("MAT_钟表匠_头发_Hair", "头发", "Hair",
               (0.97, 0.97, 0.97), (0.64, 0.67, 0.72), (0.12, 0.13, 0.15), 12.0,
               1, edge_color=(0.045, 0.070, 0.120, 1.0), edge_weight=1.0, shadows=True)

# Extra eye layers restored on the Face mesh. The original MMD reference models
# keep eye white, iris and highlights as separate materials rather than an
# emissive white card. These PMX values are the MMD-side equivalent of the
# approved Blender candidate 3:
# - EyeShadow was a texture-less multiplicative tint; MMD has no multiply
#   blend, so keep its geometry/material in the PMX but alpha=0 (invisible).
#   The approved colour is already carried by the face/iris textures.
# - EyeSpecular is the authored soft RGBA glint over the iris. Keep it subtle.
# - Sclera keeps its original pale texture. Full diffuse plus full neutral
#   ambient compensates for MMD's toon/self-shadow darkening; the round-trip
#   render is tuned to match the approved candidate-3 grey-white, not pure white.
setup_material("MAT_钟表匠_眼影_Mat_EyeShadow_01", "眼影", "Eye Shadow",
               (0.8405, 0.7903, 0.9057), (0.42, 0.395, 0.453), (0.0, 0.0, 0.0), 0.0,
               0, edge_color=None, shadows=False, alpha=0.0)
setup_material("MAT_钟表匠_眼部高光_EyeSpecular", "眼部高光", "Eye Specular",
               (0.90, 0.92, 1.0), (0.55, 0.58, 0.66), (0.12, 0.12, 0.15), 8.0,
               0, edge_color=None, shadows=False, alpha=0.55)
setup_material("MAT_钟表匠_眼白_Sclera", "眼白", "Sclera",
               (1.0, 1.0, 1.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0), 0.0,
               0, edge_color=None, shadows=False, alpha=1.0)

# Bilingual/English bone identification for MMD editors. Japanese names remain
# the motion-compatible primary names; mmd_tools falls back to bone.name if
# name_j is empty, so writing it explicitly keeps PMX headers unambiguous.
eng = {
    "全ての親": "Root", "センター": "Center", "グルーブ": "Groove", "腰": "Waist",
    "下半身": "Lower Body", "上半身": "Upper Body", "上半身2": "Upper Body 2", "上半身3": "Upper Body 3",
    "首": "Neck", "頭": "Head", "左目": "Left Eye", "右目": "Right Eye",
    "左肩": "Left Shoulder", "右肩": "Right Shoulder", "左腕": "Left Arm", "右腕": "Right Arm",
    "左ひじ": "Left Elbow", "右ひじ": "Right Elbow", "左手首": "Left Wrist", "右手首": "Right Wrist",
    "左足": "Left Leg", "右足": "Right Leg", "左ひざ": "Left Knee", "右ひざ": "Right Knee",
    "左足首": "Left Ankle", "右足首": "Right Ankle", "左足先EX": "Left Toe EX", "右足先EX": "Right Toe EX",
    "左足IK親": "Left Leg IK Parent", "右足IK親": "Right Leg IK Parent",
    "左足ＩＫ": "Left Leg IK", "右足ＩＫ": "Right Leg IK", "左つま先ＩＫ": "Left Toe IK", "右つま先ＩＫ": "Right Toe IK",
    "左親指０": "Left Thumb 0", "左親指１": "Left Thumb 1", "左親指２": "Left Thumb 2",
    "右親指０": "Right Thumb 0", "右親指１": "Right Thumb 1", "右親指２": "Right Thumb 2",
}
for side, en_side in (("左", "Left"), ("右", "Right")):
    for jp, en in (("人指", "Index"), ("中指", "Middle"), ("薬指", "Ring"), ("小指", "Pinky")):
        for k in "１２３":
            eng[f"{side}{jp}{k}"] = f"{en_side} {en} {k}"

missing_en = []
for pb in arm.pose.bones:
    mn = getattr(pb, "mmd_bone", None)
    if mn is None:
        continue
    mn.name_j = pb.name
    if pb.name in eng:
        mn.name_e = eng[pb.name]
    elif pb.name.isascii():
        mn.name_e = pb.name
    else:
        missing_en.append(pb.name)
print("FINAL_BONE_NAMES", "total", len(arm.pose.bones), "untranslated_nonascii", len(missing_en), missing_en[:10])

bpy.ops.object.select_all(action="DESELECT")
root.select_set(True); bpy.context.view_layer.objects.active = root
bpy.context.view_layer.update()

if out_blend:
    bpy.ops.wm.save_as_mainfile(filepath=out_blend, compress=True)
    print("FINAL_SAVED_BLEND", out_blend, os.path.getsize(out_blend))

os.makedirs(os.path.dirname(out_pmx), exist_ok=True)
res = bpy.ops.mmd_tools.export_pmx(filepath=out_pmx, scale=12.5, copy_textures_mode="OVERWRITE",
                                   auto_texture_rel_path_depth=0, fix_bone_order=True,
                                   sort_materials=False, visible_meshes_only=False,
                                   normal_handling="PRESERVE_ALL_NORMALS", export_vertex_colors_as_adduv2=False,
                                   log_level="WARNING")
print("FINAL_EXPORT_RESULT", res, out_pmx, os.path.getsize(out_pmx) if os.path.exists(out_pmx) else None)
print("FINAL_EXPORT_FILES", [(f, os.path.getsize(os.path.join(os.path.dirname(out_pmx), f))) for f in os.listdir(os.path.dirname(out_pmx))])
