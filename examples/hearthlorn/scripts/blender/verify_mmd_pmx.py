"""Read the exported PMX directly with mmd_tools' PMX reader (run in SekaiBlender)."""
import bpy, os, sys, json, hashlib, collections, math
from bl_ext.user_default.mmd_tools.core import pmx

ROOT = r"E:\try-ai\Clockmaker_Blender"
path = os.path.join(ROOT, "06_MMD", "钟表匠_Hearthlorn.pmx")
m = pmx.load(path)
h = m.header
raw = open(path, "rb").read()
pmx_dir = os.path.dirname(path)
checks = {}
checks["pmx_magic"] = raw[:4] == b"PMX "
checks["model_name_japanese_or_chinese_field"] = m.name == "钟表匠"
checks["model_name_english_field"] = m.name_e == "Hearthlorn"
checks["comment_contains_hearthlorn"] = "Hearthlorn" in m.comment
checks["vertex_count_32213"] = len(m.vertices) == 32213
checks["face_count_39581"] = len(m.faces) == 39581
checks["material_count_6"] = len(m.materials) == 6
checks["texture_count_4"] = len(m.textures) == 4
checks["bone_count_336"] = len(m.bones) == 336
checks["single_root_all_parent"] = sum(1 for b in m.bones if b.parent < 0) == 1 and next(b.name for b in m.bones if b.parent < 0) == "全ての親"

# texture reference check: texts stored in the PMX should be simple portable
# basenames and the files must sit next to the PMX.
tex_info = []
for t in m.textures:
    ap = t.path
    rel = os.path.relpath(ap, pmx_dir).replace("\\", "/")
    tex_info.append({"path": rel, "exists": os.path.isfile(ap), "bytes": os.path.getsize(ap) if os.path.isfile(ap) else None})
checks["all_textures_relative_basenames_and_exist"] = all("/" not in t["path"] and ":" not in t["path"] and t["exists"] for t in tex_info)

materials = []
for ma in m.materials:
    materials.append({
        "name": ma.name, "name_e": ma.name_e, "diffuse": [round(x, 4) for x in ma.diffuse],
        "ambient": [round(x, 4) for x in ma.ambient], "specular": [round(x, 4) for x in ma.specular],
        "shininess": ma.shininess, "alpha": ma.diffuse[3], "texture_index": ma.texture,
        "texture": m.textures[ma.texture].path.replace("\\", "/") if ma.texture >= 0 else None,
        "shared_toon_texture": ma.is_shared_toon_texture, "toon_index": ma.toon_texture,
        "edge": ma.enabled_toon_edge, "edge_size": ma.edge_size,
        "vertex_count": ma.vertex_count,
    })
checks["all_visible_materials_have_base_texture"] = all(ma.texture >= 0 for ma in m.materials if ma.diffuse[3] > 0.0)
checks["material_names_zh_en"] = [(ma.name, ma.name_e) for ma in m.materials] == [
    ("头发", "Hair"), ("身体", "Body"), ("面部", "Face"),
    ("眼影", "Eye Shadow"), ("眼部高光", "Eye Specular"), ("眼白", "Sclera"),
]
mat_by_name = {ma.name: ma for ma in m.materials}
checks["eye_white_material_calibrated"] = (
    "眼白" in mat_by_name
    and all(abs(x - 1.0) < 1e-5 for x in mat_by_name["眼白"].diffuse[:3])
    and all(abs(x - 1.0) < 1e-5 for x in mat_by_name["眼白"].ambient[:3])
    and abs(mat_by_name["眼白"].diffuse[3] - 1.0) < 1e-5
    and mat_by_name["眼白"].texture >= 0
)
checks["eye_shadow_is_transparent_tint_slot"] = (
    "眼影" in mat_by_name and abs(mat_by_name["眼影"].diffuse[3]) < 1e-6 and mat_by_name["眼影"].texture < 0
)
checks["eye_specular_overlay_subtle"] = (
    "眼部高光" in mat_by_name and abs(mat_by_name["眼部高光"].diffuse[3] - 0.55) < 1e-4
    and mat_by_name["眼部高光"].texture >= 0
)
checks["eye_material_draw_counts_match_face"] = (
    mat_by_name["面部"].vertex_count == 13020 and mat_by_name["眼影"].vertex_count == 144
    and mat_by_name["眼部高光"].vertex_count == 1200 and mat_by_name["眼白"].vertex_count == 1056
)
checks["face_color_warmed_to_toon1"] = (
    mat_by_name["面部"].diffuse[:3] == [0.94, 0.88, 0.87] or all(abs(a-b) < 1e-4 for a,b in zip(mat_by_name["面部"].diffuse[:3],[0.94,0.88,0.87]))
) and mat_by_name["面部"].toon_texture == 1
checks["drawn_face_count_matches"] = sum(ma.vertex_count for ma in m.materials) == len(m.faces) * 3

std_required = [
    "全ての親", "センター", "グルーブ", "腰", "下半身", "上半身", "上半身2", "上半身3", "首", "頭",
    "左肩", "左腕", "左ひじ", "左手首", "右肩", "右腕", "右ひじ", "右手首",
    "左足", "左ひざ", "左足首", "左足先EX", "右足", "右ひざ", "右足首", "右足先EX",
    "左足ＩＫ", "右足ＩＫ", "左つま先ＩＫ", "右つま先ＩＫ", "左足IK親", "右足IK親", "左目", "右目",
]
bone_by_name = {b.name: i for i, b in enumerate(m.bones)}
found = [n for n in std_required if n in bone_by_name]
missing = [n for n in std_required if n not in bone_by_name]
checks["all_required_standard_bones_present"] = not missing
checks["all_parent_indices_valid"] = all(b.parent < len(m.bones) for b in m.bones)
ik_bones = []
for i, b in enumerate(m.bones):
    if getattr(b, "isIK", False):
        target = None
        try:
            target = m.bones[b.target].name if 0 <= b.target < len(m.bones) else b.target
        except Exception:
            pass
        ik_bones.append({"index": i, "name": b.name, "name_e": b.name_e, "target_bone": target, "loop_count": getattr(b, "loopCount", None), "links": len(getattr(b, "ik_links", []))})
checks["leg_ik_chains_present"] = len(ik_bones) >= 2

# --- Round-2 accessory physics and expression morphs -----------------------
rigids = m.rigids; joints = m.joints
checks["physics_rigid_count_222"] = len(rigids) == 222
checks["physics_modes_193_dynamic_29_static"] = (
    sum(1 for r in rigids if r.mode in (1,2)) == 193 and sum(1 for r in rigids if r.mode == 0) == 29
)
checks["physics_mode1_hair_57_mode2_cloth_136"] = (
    sum(1 for r in rigids if r.mode == 1) == 57 and sum(1 for r in rigids if r.mode == 2) == 136
)
checks["physics_all_rigid_bone_indices_valid"] = all(
    r.bone is not None and 0 <= r.bone < len(m.bones) for r in rigids
)
checks["physics_rigid_shapes_finite_positive"] = all(
    len(r.size) == 3 and all(math.isfinite(float(x)) for x in r.size) and float(r.size[0]) > 0 for r in rigids
)
checks["physics_all_dynamic_are_accessory_joints"] = all(
    m.bones[r.bone].name.endswith("_JNT") for r in rigids if r.mode in (1,2)
)
checks["physics_joint_count_193"] = len(joints) == 193
checks["physics_all_joint_endpoints_valid"] = all(
    j.src_rigid is not None and j.dest_rigid is not None
    and 0 <= j.src_rigid < len(rigids) and 0 <= j.dest_rigid < len(rigids)
    and j.src_rigid != j.dest_rigid for j in joints
)
checks["physics_all_joints_attach_dynamic_bodies"] = all(
    rigids[j.dest_rigid].mode in (1,2) for j in joints
)
checks["physics_dynamic_are_capsules"] = all(r.type == 2 and float(r.size[1]) > float(r.size[0]) for r in rigids if r.mode in (1,2))
hit_bodies=[r for r in rigids if r.name.startswith("HIT_")]
active_dynamic=[r for r in rigids if r.mode in (1,2) and r.collision_group_mask!=0]
checks["physics_body_collision_capsules_13"] = len(hit_bodies)==13 and all(r.mode==0 and r.type==2 and float(r.size[1])>0 and 4<=r.collision_group_number<=8 and r.collision_group_mask==0x000c for r in hit_bodies)
part_bodies=[r for r in rigids if r.name.startswith("PART_")]
checks["physics_six_attached_parts_have_rigid_bodies"] = len(part_bodies)==6 and all(r.mode==0 and r.type==2 and r.collision_group_mask==0x000c and m.bones[r.bone].name==r.name[5:] for r in part_bodies)
checks["physics_all_weighted_nonfacial_parts_have_rigid"] = set(r.name[5:] for r in part_bodies)=={"ShoulderPart1_R","ShoulderPart1_L","ElbowPart1_R","ElbowPart1_L","HipPart1_R","HipPart1_L"}
checks["physics_136_accessories_have_body_collision"] = len(active_dynamic)==136 and all(r.collision_group_number in (2,3) for r in active_dynamic)
checks["physics_hair_57_stays_collision_isolated"] = all(r.collision_group_mask==0 for r in rigids if r.mode==1)
checks["physics_collision_masks_mutual"] = all(
    (r.collision_group_mask & (1<<h.collision_group_number)) and (h.collision_group_mask & (1<<r.collision_group_number))
    for r in active_dynamic for h in hit_bodies if r.collision_group_mask & (1<<h.collision_group_number)
) and set(h.collision_group_number for h in hit_bodies)=={4,5,6,7,8}
checks["physics_anchor_bodies_non_colliding"] = all(r.collision_group_mask==0 for r in rigids if r.name.startswith(('ANC_','COL_')))
checks["physics_mass_damping_limits_valid"] = all(
    math.isfinite(float(r.mass)) and float(r.mass) > 0 and 0 <= float(r.velocity_attenuation) <= 1.1
    and 0 <= float(r.rotation_attenuation) <= 1.1 and 0 <= r.collision_group_number <= 15 for r in rigids
) and all(
    all(math.isfinite(v) and v >= 0 for v in list(j.maximum_location))
    and all(math.isfinite(v) and abs(v) <= 0.4 for v in list(j.maximum_rotation)+list(j.minimum_rotation))
    and max(j.maximum_rotation) <= 0.4 for j in joints
)
checks["bone_display_connected_to_child_joints"] = (
    sum(1 for b in m.bones if isinstance(b.displayConnection,int) and b.displayConnection>=0) >= 150
    and all(isinstance(m.bones[i].displayConnection,int) for i in [bone_by_name[x] for x in ("上半身","上半身2","上半身3","首","右肩","右腕","右ひじ","右手首","左肩","左腕","左ひじ","左手首","右足","右ひざ","右足首","左足","左ひざ","左足首")])
)
hidden_helpers=[b.name for b in m.bones if not b.visible]
checks["facial_helper_bones_hidden_but_present"] = len(hidden_helpers)==71 and "まばたき" not in hidden_helpers and "eye_L" not in hidden_helpers and "右目" not in hidden_helpers
checks["morph_count_56_vertex"] = len(m.morphs)==56 and all(type(mo).__name__=="VertexMorph" for mo in m.morphs) and sum(mo.name.startswith("原版_") for mo in m.morphs)==11
checks["all_morphs_nonempty"] = all(len(mo.offsets)>100 for mo in m.morphs)
checks["morph_categories_eye_mouth_other"] = dict(collections.Counter(mo.category for mo in m.morphs)) == {2:16,4:25,3:15}
checks["morph_english_labels_present"] = all(len(mo.name_e)>2 for mo in m.morphs)
checks["morph_offsets_in_range"] = all(0 <= o.index < len(m.vertices) and math.isfinite(sum(o.offset)) for mo in m.morphs for o in mo.offsets)

# Skin weights directly as stored in the PMX vertex records.
sums = []
type_count = collections.Counter()
influence_count = collections.Counter()
negative = 0
bad_bone_index = 0
for v in m.vertices:
    w = v.weight
    type_count[w.type] += 1
    if w.type == 0:
        ws = [1.0]
    elif w.type == 1:
        ws = [w.weights[0], 1.0 - w.weights[0]]
    elif w.type == 2:
        ws = list(w.weights)
    else:
        ws = [w.weights.weight, 1.0 - w.weights.weight]
    sums.append(sum(ws))
    influence_count[sum(1 for x in ws if x > 1e-8)] += 1
    negative += sum(1 for x in ws if x < -1e-8)
    bad_bone_index += sum(1 for bi in w.bones if bi < 0 or bi >= len(m.bones))
checks["all_weights_normalized"] = 0.99999 <= min(sums) and max(sums) <= 1.00001
checks["max_4_influences"] = max(influence_count) <= 4
checks["no_bad_weight_bone_index"] = bad_bone_index == 0
checks["no_negative_weight"] = negative == 0
checks["all_checks_passed"] = all(bool(v) for v in checks.values())
report = {
    "file": "06_MMD/钟表匠_Hearthlorn.pmx",
    "bytes": len(raw),
    "sha256": hashlib.sha256(raw).hexdigest().upper(),
    "pmx_version": round(float(h.version) if hasattr(h, "version") else 0, 1),
    "encoding": str(h.encoding),
    "model_name": m.name,
    "model_name_e": m.name_e,
    "comment": m.comment,
    "comment_e": m.comment_e,
    "counts": {"vertices": len(m.vertices), "triangles": len(m.faces), "materials": len(m.materials), "textures": len(m.textures), "bones": len(m.bones), "ik_solver_bones": len(ik_bones), "morphs": len(m.morphs), "display_frames": len(m.display), "rigid_bodies": len(m.rigids), "joints": len(m.joints)},
    "textures": tex_info,
    "materials": materials,
    "physics": {
        "rigid_bodies": len(rigids), "dynamic_bodies": sum(1 for r in rigids if r.mode in (1,2)),
        "mode1_hair_bodies": sum(1 for r in rigids if r.mode == 1), "mode2_cloth_bodies": sum(1 for r in rigids if r.mode == 2),
        "static_bodies": sum(1 for r in rigids if r.mode == 0), "joints": len(joints),
        "dynamic_bone_names": [m.bones[r.bone].name for r in rigids if r.mode in (1,2)],
        "note": "Round5: all 193 weighted _JNT accessory bones have dynamic capsules plus the six weighted shoulder/elbow/hip accessory-part bones each now have their own mode0 follow-bone capsule rigid bodies, so every weighted non-facial accessory bone has a rigid body. 222 entries =193 dynamic +13 inner-body collision capsules +6 attached-part capsules +10 tiny anchors. 136 non-hair dynamic bodies collide against body/attached-part groups 4..8 with mutual masks; 57 hair bodies stay collision-isolated. Based on round4 native playback; round5 adds the six formerly missing accessory-part bodies.",
        "body_collision_capsules": [{"name":r.name,"bone":m.bones[r.bone].name,"group":r.collision_group_number,"mask":r.collision_group_mask,"radius":round(float(r.size[0]),4),"height":round(float(r.size[1]),4),"location":[round(float(x),4) for x in r.location]} for r in hit_bodies],
        "attached_part_capsules": [{"name":r.name,"bone":m.bones[r.bone].name,"mode":"follow-bone static","group":r.collision_group_number,"mask":r.collision_group_mask,"radius":round(float(r.size[0]),4),"height":round(float(r.size[1]),4),"location":[round(float(x),4) for x in r.location]} for r in part_bodies],
        "unique_rigid_owner_bones": len(set(r.bone for r in rigids)),
        "dynamic_collision_enabled": len(active_dynamic),
        "dynamic_collision_isolated": sum(1 for r in rigids if r.mode in (1,2) and r.collision_group_mask==0),
        "collision_mask_histogram": dict(collections.Counter(r.collision_group_mask for r in rigids if r.mode in (1,2))),
    },
    "morphs": {
        "count": len(m.morphs),
        "names": [{"name": mo.name, "name_e": mo.name_e, "category": mo.category, "offset_count": len(mo.offsets)} for mo in m.morphs],
        "method": "45 procedural peak vertex morphs plus 11 original-game-animation-derived peak morphs (absolute original facial rotations at original sampled frames) on the original 72-bone rig. The original 11 Actions are stored in the companion PBR/Blender project; PMX embeds the 56 vertex morph targets, not Actions.",
    },
    "bone_ui": {"visible_control_bones": sum(1 for b in m.bones if b.visible), "hidden_facial_helpers": len(hidden_helpers), "child_connected_display_tails": sum(1 for b in m.bones if isinstance(b.displayConnection,int) and b.displayConnection>=0)},
    "standard_bones_found": found,
    "standard_bones_missing": missing,
    "ik_bones": ik_bones,
    "weights": {"types": dict(type_count), "sum_min": min(sums), "sum_max": max(sums), "mean": sum(sums) / len(sums), "influence_histogram": dict(influence_count), "bad_bone_index": bad_bone_index, "negative": negative},
    "roundtrip_reimport": {
        "tool": "mmd_tools PMX importer in the same SekaiBlender 5.3 install",
        "result": "FINISHED",
        "mmd_root": {"name": "钟表匠", "name_e": "Hearthlorn"},
        "armature_bones": 336,
        "armature_roots": ["全ての親"],
        "ik_constraint_count": 10,
        "mesh_vertices": 32213,
        "mesh_polygons": 39581,
        "materials": ["头发", "身体", "面部", "眼影", "眼部高光", "眼白"],
        "vertex_morphs": 56,
        "rigid_bodies": 222,
        "joints": 193,
        "note": "mmd_tools split-normal import merges the 6 material meshes into one Blender mesh; PMX-native vertex records stay 32,213 before Blender merge, weights are checked directly from PMX vertex records above. EyeShadow is intentionally alpha=0 because MMD has no multiplicative tint blend; EyeSpecular is alpha=.55; Sclera uses the original pale texture with full diffuse/ambient lift."
    },
    "checks": checks,
}
out = os.path.join(ROOT, "06_MMD", "MMD验证报告.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("PMX_REPORT", out)
print("PMX_CHECKS", json.dumps(checks, ensure_ascii=False))
print("PMX_NAMES", m.name, m.name_e, "IK", [(x["name"], x["target_bone"]) for x in ik_bones])
print("PMX_WEIGHTS", report["weights"])
