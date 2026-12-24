"""Run inside Blender: import an FBX and write a structural report."""
import json
import os
import sys
import traceback

import bpy


def main():
    argv = sys.argv
    fbx_path = argv[argv.index("--") + 1]
    report_path = argv[argv.index("--") + 2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx_path, use_custom_normals=True)
    report = {
        "blender_version": bpy.app.version_string,
        "fbx_path": fbx_path,
        "objects": [],
        "materials": [],
        "images": [],
        "actions": [a.name for a in bpy.data.actions],
    }
    for o in bpy.data.objects:
        d = {
            "name": o.name,
            "type": o.type,
            "parent": o.parent.name if o.parent else None,
            "parent_type": o.parent_type,
            "parent_bone": o.parent_bone,
            "location": list(o.location),
            "rotation_euler_deg": [round(v * 57.295779513, 3) for v in o.rotation_euler],
            "scale": list(o.scale),
            "dimensions": list(o.dimensions),
            "matrix_world": [list(r) for r in o.matrix_world],
        }
        if o.type == "MESH":
            me = o.data
            d.update(
                {
                    "mesh_name": me.name,
                    "vertices": len(me.vertices),
                    "edges": len(me.edges),
                    "polygons": len(me.polygons),
                    "loops": len(me.loops),
                    "triangles": sum(len(p.vertices) - 2 for p in me.polygons),
                    "uv_layers": [u.name for u in me.uv_layers],
                    "color_attributes": [c.name for c in me.color_attributes] if hasattr(me, "color_attributes") else [],
                    "materials": [m.name if m else None for m in me.materials],
                    "material_polygon_counts": {
                        str(i): sum(1 for p in me.polygons if p.material_index == i)
                        for i in set(p.material_index for p in me.polygons)
                    },
                    "vertex_groups_count": len(o.vertex_groups),
                    "vertex_groups": [g.name for g in o.vertex_groups],
                    "modifiers": [
                        {"name": m.name, "type": m.type, "object": getattr(getattr(m, "object", None), "name", None)}
                        for m in o.modifiers
                    ],
                    "shape_keys": [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else [],
                    "bounds_world": [list(o.matrix_world @ __import__("mathutils").Vector(c)) for c in o.bound_box],
                }
            )
        if o.type == "ARMATURE":
            arm = o.data
            d.update(
                {
                    "armature_name": arm.name,
                    "bones_count": len(arm.bones),
                    "bones": [
                        {
                            "name": b.name,
                            "parent": b.parent.name if b.parent else None,
                            "head": list(b.head_local),
                            "tail": list(b.tail_local),
                            "deform": b.use_deform,
                        }
                        for b in arm.bones
                    ],
                    "pose_bones_count": len(o.pose.bones),
                    "custom_props": {k: o[k] for k in o.keys() if k != "_RNA_UI"},
                    "animation_data_action": o.animation_data.action.name if o.animation_data and o.animation_data.action else None,
                }
            )
        report["objects"].append(d)

    for m in bpy.data.materials:
        md = {"name": m.name, "use_nodes": m.use_nodes, "blend_method": m.blend_method}
        if m.use_nodes and m.node_tree:
            md["nodes"] = []
            for n in m.node_tree.nodes:
                nd = {"name": n.name, "type": n.type, "label": n.label}
                if n.type == "TEX_IMAGE":
                    nd["image"] = n.image.name if n.image else None
                    nd["filepath"] = n.image.filepath if n.image else None
                md["nodes"].append(nd)
            md["links"] = [
                f"{l.from_node.name}.{l.from_socket.name} -> {l.to_node.name}.{l.to_socket.name}"
                for l in m.node_tree.links
            ]
        report["materials"].append(md)
    for im in bpy.data.images:
        if im.name in {"Render Result", "Viewer Node"}:
            continue
        report["images"].append(
            {
                "name": im.name,
                "filepath": im.filepath,
                "source": im.source,
                "size": list(im.size),
                "channels": im.channels,
                "colorspace": im.colorspace_settings.name,
                "packed": bool(im.packed_file),
                "users": im.users,
            }
        )
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print("INSPECT_REPORT", report_path)
    print("OBJECTS", [(o["name"], o["type"], o.get("vertices"), o.get("bones_count")) for o in report["objects"]])
    print("MATERIALS", [m["name"] for m in report["materials"]])
    print("IMAGES", report["images"])


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
