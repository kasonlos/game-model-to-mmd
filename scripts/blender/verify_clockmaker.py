"""Run inside Blender on the final .blend and write a machine-checkable QA report."""
from __future__ import annotations

import json
import math
import os
import sys
import time

import bpy
from mathutils import Quaternion, Vector


def mesh_vertex_positions(obj, depsgraph):
    dg_obj = obj.evaluated_get(depsgraph)
    me = dg_obj.data
    return [dg_obj.matrix_world @ v.co for v in me.vertices]


def pose_world_rotation(arm, bone_name, world_axis, angle_deg):
    pb = arm.pose.bones[bone_name]
    pb.rotation_mode = "QUATERNION"
    arm_q = arm.matrix_world.to_quaternion()
    arm_axis = arm_q.inverted() @ Vector(world_axis)
    rest_q = pb.bone.matrix_local.to_quaternion()
    local_axis = rest_q.inverted() @ arm_axis
    pb.rotation_quaternion = Quaternion(local_axis, math.radians(angle_deg))


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def main():
    out_path = None
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if args:
            out_path = args[0]
    report_path = out_path or os.path.join(os.path.dirname(bpy.data.filepath), "05_verification", "验证报告.json")
    scene = bpy.context.scene
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm]
    bones = arm.data.bones
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "blender_version": bpy.app.version_string,
        "file": bpy.data.filepath,
        "scene": scene.name,
        "object_counts": {
            "armature": len([o for o in bpy.data.objects if o.type == "ARMATURE"]),
            "mesh": len([o for o in bpy.data.objects if o.type == "MESH"]),
            "lights": len([o for o in bpy.data.objects if o.type == "LIGHT"]),
            "camera": len([o for o in bpy.data.objects if o.type == "CAMERA"]),
            "empty": len([o for o in bpy.data.objects if o.type == "EMPTY"]),
        },
        "armature": {
            "name": arm.name,
            "data_name": arm.data.name,
            "bones": len(bones),
            "deform_bones": sum(1 for b in bones if b.use_deform),
            "roots": [b.name for b in bones if b.parent is None],
            "scale": list(arm.scale),
            "dimensions": list(arm.dimensions),
            "bone_names": [b.name for b in bones],
            "custom_properties": {k: arm[k] for k in arm.keys() if k != "_RNA_UI"},
        },
        "meshes": [],
        "materials": [],
        "images": [],
        "checks": {},
        "pose_tests": [],
    }
    total_unweighted = 0
    total_vert = 0
    for o in sorted(meshes, key=lambda x: x.name):
        if o.name.startswith("摄影棚"):
            continue
        me = o.data
        me.calc_loop_triangles()
        weights = []
        unweighted = 0
        influence_counts = []
        group_names = {g.index: g.name for g in o.vertex_groups}
        bad_groups = set()
        for v in me.vertices:
            ww = [(group_names[g.group], g.weight) for g in v.groups if g.weight > 0.0]
            influence_counts.append(len(ww))
            s = sum(w for _, w in ww)
            weights.append(s)
            if not ww or s <= 0:
                unweighted += 1
            for gn, _ in ww:
                if gn not in bones:
                    bad_groups.add(gn)
        total_unweighted += unweighted
        total_vert += len(me.vertices)
        coords = [o.matrix_world @ v.co for v in me.vertices]
        mins = [min(c[i] for c in coords) for i in range(3)]
        maxs = [max(c[i] for c in coords) for i in range(3)]
        uv = me.uv_layers.active.data if me.uv_layers.active else []
        uv_ranges = {}
        if uv:
            uv_ranges = {
                "U": [round(min(d.uv.x for d in uv), 5), round(max(d.uv.x for d in uv), 5)],
                "V": [round(min(d.uv.y for d in uv), 5), round(max(d.uv.y for d in uv), 5)],
            }
        md = {
            "name": o.name,
            "mesh_name": me.name,
            "vertices": len(me.vertices),
            "edges": len(me.edges),
            "polygons": len(me.polygons),
            "triangles": len(me.loop_triangles),
            "world_bounds_min": [round(x, 5) for x in mins],
            "world_bounds_max": [round(x, 5) for x in maxs],
            "world_height_m": round(maxs[2] - mins[2], 5),
            "parent": o.parent.name if o.parent else None,
            "parent_type": o.parent_type,
            "uv_layers": [u.name for u in me.uv_layers],
            "uv_ranges": uv_ranges,
            "vertex_groups": len(o.vertex_groups),
            "modifiers": [
                {"type": m.type, "name": m.name, "target": m.object.name if getattr(m, "object", None) else None}
                for m in o.modifiers
            ],
            "materials": [m.name if m else None for m in me.materials],
            "shape_keys": [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
            "hide_render": bool(o.hide_render),
            "weights": {
                "unweighted_vertices": unweighted,
                "sum_min": round(min(weights), 6),
                "sum_max": round(max(weights), 6),
                "sum_mean": round(sum(weights) / len(weights), 6),
                "max_influences": max(influence_counts),
                "mean_influences": round(sum(influence_counts) / len(influence_counts), 3),
                "groups_not_in_armature": sorted(bad_groups),
            },
        }
        report["meshes"].append(md)

    for mat in bpy.data.materials:
        if not mat.name.startswith("MAT_钟表匠_"):
            continue
        md = {"name": mat.name, "use_nodes": mat.use_nodes}
        if mat.use_nodes and mat.node_tree:
            md["images"] = []
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    md["images"].append(
                        {
                            "node": n.name,
                            "label": n.label,
                            "image": n.image.name,
                            "size": list(n.image.size),
                            "packed": bool(n.image.packed_file),
                            "packed_bytes": n.image.packed_file.size if n.image.packed_file else 0,
                            "colorspace": n.image.colorspace_settings.name,
                        }
                    )
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            md["is_transparent_tint"] = bool(bsdf is None and any(n.type == "BSDF_TRANSPARENT" for n in mat.node_tree.nodes))
            md["base_color_linked"] = bool(bsdf and bsdf.inputs["Base Color"].is_linked)
            md["roughness_linked"] = bool(bsdf and bsdf.inputs["Roughness"].is_linked)
            md["node_types"] = [n.type for n in mat.node_tree.nodes]
            if bsdf is not None:
                md["emission_strength"] = round(float(bsdf.inputs["Emission Strength"].default_value), 6) if "Emission Strength" in bsdf.inputs else None
        report["materials"].append(md)

    for img in bpy.data.images:
        if img.name in {"Render Result", "Viewer Node"} or img.source != "FILE":
            continue
        report["images"].append(
            {
                "name": img.name,
                "filepath": img.filepath,
                "size": list(img.size),
                "channels": img.channels,
                "colorspace": img.colorspace_settings.name,
                "packed": bool(img.packed_file),
                "packed_bytes": img.packed_file.size if img.packed_file else 0,
                "users": img.users,
            }
        )

    # ---- Structural checks -------------------------------------------------
    checks = report["checks"]
    checks["exactly_one_armature"] = len([o for o in bpy.data.objects if o.type == "ARMATURE"]) == 1
    checks["327_deform_bones"] = len(bones) == 327 and all(b.use_deform for b in bones)
    checks["4_character_meshes"] = len(report["meshes"]) == 4
    checks["all_meshes_parented_to_armature"] = all(m["parent"] == arm.name for m in report["meshes"])
    checks["all_meshes_have_armature_modifier_to_rig"] = all(
        any(md["type"] == "ARMATURE" and md["target"] == arm.name for md in m["modifiers"]) for m in report["meshes"]
    )
    checks["all_vertices_weighted"] = total_unweighted == 0
    checks["weight_sums_within_tolerance"] = all(0.999 <= m["weights"]["sum_min"] and m["weights"]["sum_max"] <= 1.001 for m in report["meshes"])
    checks["all_mesh_groups_are_bones"] = all(not m["weights"]["groups_not_in_armature"] for m in report["meshes"])
    checks["all_meshes_have_uv0"] = all("UV0" in m["uv_layers"] for m in report["meshes"])
    checks["all_core_materials_have_linked_base_color"] = all(
        m["base_color_linked"] for m in report["materials"] if not m.get("is_transparent_tint")
    )
    checks["all_core_images_packed"] = all(m["packed"] for m in report["images"])
    checks["metric_character_height_1.5_to_2.2m"] = 1.5 <= max(m["world_bounds_max"][2] for m in report["meshes"]) <= 2.2

    # Approved candidate 3 eye stack: original source positions/topology,
    # restored raw face submesh order + calibrated sclera material.
    face_obj = next(o for o in meshes if "面部_Face" in o.name)
    face_counts = {}
    for p in face_obj.data.polygons:
        mn = face_obj.data.materials[p.material_index].name
        face_counts[mn] = face_counts.get(mn, 0) + 1
    sclera = bpy.data.materials.get("MAT_钟表匠_眼白_Sclera")
    sclera_bsdf = next((n for n in sclera.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if sclera and sclera.use_nodes else None
    sclera_em = float(sclera_bsdf.inputs["Emission Strength"].default_value) if sclera_bsdf else None
    aux_mask = next(o for o in meshes if "眼部高光_EyeSpecular" in o.name)
    report["eye_validation"] = {
        "face_materials": [m.name for m in face_obj.data.materials],
        "face_polygon_counts_by_material": face_counts,
        "expected_counts": {
            "MAT_钟表匠_面部_Face": 4340,
            "MAT_钟表匠_眼影_Mat_EyeShadow_01": 48,
            "MAT_钟表匠_眼部高光_EyeSpecular": 400,
            "MAT_钟表匠_眼白_Sclera": 352,
        },
        "sclera_emission_strength": sclera_em,
        "aux_face_mask_hidden_from_render": bool(aux_mask.hide_render),
        "face_vertices": len(face_obj.data.vertices),
        "face_polygons": len(face_obj.data.polygons),
        "geometry_policy": "Original source positions and topology: no iris offset, no deleted faces.",
    }
    checks["eye_materials_restored_in_source_order"] = (
        face_counts == report["eye_validation"]["expected_counts"]
        and [m.name for m in face_obj.data.materials] == [
            "MAT_钟表匠_面部_Face",
            "MAT_钟表匠_眼影_Mat_EyeShadow_01",
            "MAT_钟表匠_眼部高光_EyeSpecular",
            "MAT_钟表匠_眼白_Sclera",
        ]
    )
    checks["sclera_calibrated_emission_0_20"] = sclera_em is not None and abs(sclera_em - 0.20) < 1e-5
    checks["aux_face_mask_hidden_from_render"] = bool(aux_mask.hide_render)
    checks["face_geometry_source_complete"] = len(face_obj.data.vertices) == 4176 and len(face_obj.data.polygons) == 5140

    # Round-2 facial morphs: real relative shape keys baked from the original
    # facial rig weights. All keys must rest at zero; each key must move vertices.
    key_blocks = list(face_obj.data.shape_keys.key_blocks) if face_obj.data.shape_keys else []
    expr_keys = key_blocks[1:] if key_blocks else []
    expr_info = []
    for kb in expr_keys:
        max_delta = max((math.sqrt(sum((kb.data[i].co[j] - key_blocks[0].data[i].co[j]) ** 2 for j in range(3))) for i in range(len(kb.data))), default=0.0)
        expr_info.append({"name": kb.name, "value": round(float(kb.value), 6), "max_displacement_m": round(max_delta, 6)})
    report["expressions"] = {
        "count": len(expr_keys),
        "shape_key_names": [k.name for k in expr_keys],
        "max_displacement_m": max((e["max_displacement_m"] for e in expr_info), default=0.0),
        "source": "Baked from the original 72-bone facial rig weights; relative shape keys on Face.",
    }
    checks["expression_morphs_present"] = len(expr_keys) == 45
    checks["all_expression_values_zero_at_rest"] = all(abs(float(k.value)) < 1e-6 for k in expr_keys)
    checks["all_expressions_move_vertices"] = all(e["max_displacement_m"] > 0.001 for e in expr_info)
    checks["face_basis_unchanged_by_expressions"] = len(key_blocks[0].data) == 4176 if key_blocks else False
    report["total_character_vertices"] = total_vert
    report["total_character_polygons"] = sum(m["polygons"] for m in report["meshes"])
    report["total_character_triangles"] = sum(m["triangles"] for m in report["meshes"])

    # ---- Pose/deformation tests --------------------------------------------
    dg = bpy.context.evaluated_depsgraph_get()
    rest_positions = {o.name: mesh_vertex_positions(o, dg) for o in meshes if not o.name.startswith("摄影棚")}

    def run_test(label, pose_specs, expected_meshes):
        reset_pose(arm)
        bpy.context.view_layer.update()
        for bone_name, axis, angle in pose_specs:
            pose_world_rotation(arm, bone_name, axis, angle)
        bpy.context.view_layer.update()
        dg_now = bpy.context.evaluated_depsgraph_get()
        result = {"label": label, "poses": [{"bone": b, "world_axis": list(a), "angle_deg": ang} for b, a, ang in pose_specs], "meshes": {}}
        for name in expected_meshes:
            o = bpy.data.objects[name]
            now = mesh_vertex_positions(o, dg_now)
            rest = rest_positions[name]
            ds = [(a - b).length for a, b in zip(now, rest)]
            result["meshes"][name] = {
                "max_vertex_displacement_m": round(max(ds), 6),
                "mean_vertex_displacement_m": round(sum(ds) / len(ds), 6),
                "moved_gt_1mm": sum(1 for d in ds if d > 0.001),
                "moved_gt_1cm": sum(1 for d in ds if d > 0.01),
            }
        # Verify bone world tails actually moved.
        for bone_name, _, _ in pose_specs:
            pb = arm.pose.bones[bone_name]
            rest_tail = arm.matrix_world @ pb.bone.tail_local
            posed_tail = arm.matrix_world @ pb.tail
            result.setdefault("bone_tail_displacement_m", {})[bone_name] = round((posed_tail - rest_tail).length, 6)
        report["pose_tests"].append(result)
        return result

    body = next(o.name for o in meshes if "身体_Body" in o.name)
    face = next(o.name for o in meshes if "面部_Face" in o.name)
    hair = next(o.name for o in meshes if "头发_Hair" in o.name)
    eye = next(o.name for o in meshes if "眼部高光" in o.name)
    t1 = run_test("抬起右臂_Shoulder_R", [("Shoulder_R", (0, 1, 0), -55.0)], [body])
    t2 = run_test("转动头部_Head_M", [("Head_M", (0, 0, 1), 22.0)], [face, hair, eye, body])
    t3 = run_test(
        "挥手组合姿势_Shoulder+Elbow+Wrist+Spine+Head",
        [
            ("Shoulder_R", (0, 1, 0), -78.0),
            ("Elbow_R", (0, 1, 0), -38.0),
            ("Spine2_M", (0, 0, 1), -6.0),
            ("Head_M", (0, 0, 1), 10.0),
        ],
        [body, face, hair, eye],
    )
    reset_pose(arm)
    bpy.context.view_layer.update()
    checks["shoulder_pose_deforms_body"] = t1["meshes"][body]["max_vertex_displacement_m"] > 0.05
    checks["head_pose_deforms_face_hair"] = all(t2["meshes"][n]["max_vertex_displacement_m"] > 0.005 for n in (face, hair, eye))
    checks["combined_pose_deforms_all_character_parts"] = all(t3["meshes"][n]["max_vertex_displacement_m"] > 0.002 for n in (body, face, hair, eye))
    checks["all_checks_passed"] = all(bool(v) for v in checks.values())
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("VERIFY_REPORT", report_path)
    print("VERIFY_CHECKS", json.dumps(checks, ensure_ascii=False))
    print("VERIFY_TOTALS", report["total_character_vertices"], report["total_character_polygons"], report["total_character_triangles"])
    for t in report["pose_tests"]:
        print("VERIFY_POSE", t["label"], {k: v["max_vertex_displacement_m"] for k, v in t["meshes"].items()})


if __name__ == "__main__":
    main()
