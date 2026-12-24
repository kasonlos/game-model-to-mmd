"""Dump baseline PMX physics and bone metadata via mmd_tools' PMX reader."""
import bpy, sys, os, json, hashlib, collections
from bl_ext.user_default.mmd_tools.core import pmx

argv = sys.argv[sys.argv.index("--") + 1 :]
src, out = argv[0], argv[1]
m = pmx.load(src)
raw = open(src, "rb").read()
data = {
    "file": src,
    "bytes": len(raw),
    "sha256": hashlib.sha256(raw).hexdigest().upper(),
    "counts": {
        "vertices": len(m.vertices), "faces": len(m.faces), "textures": len(m.textures),
        "materials": len(m.materials), "bones": len(m.bones), "morphs": len(m.morphs),
        "rigids": len(m.rigids), "joints": len(m.joints),
    },
    "bones": [
        {
            "i": i, "name": b.name, "name_e": b.name_e, "parent": int(b.parent) if b.parent is not None else -1,
            "location": [float(v) for v in b.location],
        }
        for i, b in enumerate(m.bones)
    ],
    "rigids": [],
    "joints": [],
}
for i, r in enumerate(m.rigids):
    data["rigids"].append({
        "i": i, "name": r.name, "name_e": r.name_e, "bone": int(r.bone),
        "bone_name": m.bones[int(r.bone)].name,
        "mode": int(r.mode), "type": int(r.type), "group": int(r.collision_group_number),
        "mask": int(r.collision_group_mask),
        "size": [float(v) for v in r.size], "location": [float(v) for v in r.location],
        "rotation": [float(v) for v in r.rotation],
        "mass": float(r.mass), "velocity_attenuation": float(r.velocity_attenuation),
        "rotation_attenuation": float(r.rotation_attenuation), "bounce": float(r.bounce),
        "friction": float(r.friction),
    })
for i, j in enumerate(m.joints):
    data["joints"].append({
        "i": i, "name": j.name, "name_e": j.name_e, "type": int(getattr(j, "type", getattr(j, "mode", -1))),
        "src": int(j.src_rigid), "dest": int(j.dest_rigid),
        "src_name": m.rigids[int(j.src_rigid)].name,
        "dest_name": m.rigids[int(j.dest_rigid)].name,
        "location": [float(v) for v in j.location], "rotation": [float(v) for v in j.rotation],
        "min_loc": [float(v) for v in j.minimum_location], "max_loc": [float(v) for v in j.maximum_location],
        "min_rot": [float(v) for v in j.minimum_rotation], "max_rot": [float(v) for v in j.maximum_rotation],
        "spring_loc": [float(v) for v in j.spring_constant],
        "spring_rot": [float(v) for v in j.spring_rotation_constant],
    })
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
print("DUMPED", out, data["sha256"], data["counts"])
