"""Build an isolated physics-only candidate from the frozen 222-rigid baseline.

Run in SekaiBlender. The baseline file is only read. The output directory gets a
separate candidate PMX plus the four referenced texture copies so native MMD can
load it without touching the final delivery directory.
"""
import bpy, sys, os, json, shutil, hashlib
from bl_ext.user_default.mmd_tools.core import pmx

argv = sys.argv[sys.argv.index("--") + 1 :]
base_pmx, out_dir, spec_json = argv[0], argv[1], argv[2]
spec = json.load(open(spec_json, encoding="utf-8"))
os.makedirs(out_dir, exist_ok=True)
m = pmx.load(base_pmx)
before = []
for r in m.rigids:
    before.append({
        "name": r.name, "mode": int(r.mode), "type": int(r.type),
        "group": int(r.collision_group_number), "mask": int(r.collision_group_mask),
        "size": [float(x) for x in r.size], "mass": float(r.mass),
        "va": float(r.velocity_attenuation), "ra": float(r.rotation_attenuation),
        "bounce": float(r.bounce), "friction": float(r.friction),
        "location": [float(x) for x in r.location], "rotation": [float(x) for x in r.rotation],
    })
by_name = {r.name: r for r in m.rigids}
log = []
for op in spec.get("operations", []):
    kind = op["op"]
    targets = []
    names = op.get("names")
    if names is None:
        prefixes = tuple(op.get("prefixes", []))
        exclude = tuple(op.get("exclude_prefixes", []))
        names = [
            r.name for r in m.rigids
            if (not prefixes or r.name.startswith(prefixes)) and not (exclude and r.name.startswith(exclude))
        ]
    for n in names:
        if n not in by_name:
            raise KeyError("no rigid named %s" % n)
        targets.append(by_name[n])
    if kind == "add_mask":
        add = int(op["bits"])
        for r in targets:
            old = int(r.collision_group_mask)
            r.collision_group_mask = old | add
            log.append({"op": kind, "name": r.name, "old": old, "new": int(r.collision_group_mask)})
    elif kind == "remove_mask":
        remove = int(op["bits"])
        for r in targets:
            old = int(r.collision_group_mask)
            r.collision_group_mask = old & ~remove
            log.append({"op": kind, "name": r.name, "old": old, "new": int(r.collision_group_mask)})
    elif kind == "set_mask":
        for r in targets:
            old = int(r.collision_group_mask)
            r.collision_group_mask = int(op["value"])
            log.append({"op": kind, "name": r.name, "old": old, "new": int(r.collision_group_mask)})
    elif kind == "scale_radius":
        factor = float(op["factor"])
        for r in targets:
            old = float(r.size[0])
            # mmd_tools rigid sizes are a mutable list-like vector; assign a fresh tuple/list
            r.size[0] = float(r.size[0]) * factor
            log.append({"op": kind, "name": r.name, "field": "radius", "old": old, "new": float(r.size[0])})
    elif kind == "set_radius":
        for r in targets:
            old = float(r.size[0])
            r.size[0] = float(op["value"])
            log.append({"op": kind, "name": r.name, "field": "radius", "old": old, "new": float(r.size[0])})
    elif kind == "set_attr":
        field = op["field"]
        assert field in ("mass", "velocity_attenuation", "rotation_attenuation", "bounce", "friction"), field
        for r in targets:
            old = getattr(r, field)
            setattr(r, field, op["value"])
            log.append({"op": kind, "name": r.name, "field": field, "old": float(old), "new": float(op["value"])})
    else:
        raise ValueError(kind)

out_pmx = os.path.join(out_dir, "candidate.pmx")
m.comment = spec.get("comment", m.comment)
m.comment_e = spec.get("comment_e", m.comment_e)
for t in m.textures:
    t.path = os.path.basename(t.path)
pmx.save(out_pmx, m)
# The frozen backup carries the PMX only. Referenced textures remain in the
# delivery folder next to the live final; copy those four PNGs into the
# candidate folder so the candidate is independently loadable in native MMD.
texture_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "06_MMD")
for src in os.listdir(texture_dir):
    if src.lower().endswith(".png") and src.startswith("Avatar_Watchmaker"):
        dst = os.path.join(out_dir, src)
        if os.path.abspath(os.path.join(texture_dir, src)) != os.path.abspath(dst):
            shutil.copy2(os.path.join(texture_dir, src), dst)

after_m = pmx.load(out_pmx)
changed = []
for i, r in enumerate(after_m.rigids):
    a = before[i]
    b = {
        "name": r.name, "mode": int(r.mode), "type": int(r.type),
        "group": int(r.collision_group_number), "mask": int(r.collision_group_mask),
        "size": [float(x) for x in r.size], "mass": float(r.mass),
        "va": float(r.velocity_attenuation), "ra": float(r.rotation_attenuation),
        "bounce": float(r.bounce), "friction": float(r.friction),
        "location": [float(x) for x in r.location], "rotation": [float(x) for x in r.rotation],
    }
    diff = {k: [a[k], b[k]] for k in a if a[k] != b[k]}
    if diff:
        changed.append({"index": i, "name": r.name, "diff": diff})
raw = open(out_pmx, "rb").read()
report = {
    "candidate": spec.get("id"), "title": spec.get("title"), "rationale": spec.get("rationale"),
    "base_pmx": base_pmx, "base_sha256": hashlib.sha256(open(base_pmx, "rb").read()).hexdigest().upper(),
    "candidate_pmx": out_pmx, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest().upper(),
    "counts": {"rigids": len(after_m.rigids), "joints": len(after_m.joints), "morphs": len(after_m.morphs),
               "bones": len(after_m.bones), "vertices": len(after_m.vertices), "faces": len(after_m.faces)},
    "operations": log, "changed_rigids": changed,
    "unchanged_non_physics": {
        "bones": len(before) == len(after_m.rigids) and len(after_m.bones) == len(pmx.load(base_pmx).bones),
        "morphs": len(after_m.morphs) == len(pmx.load(base_pmx).morphs),
    },
}
with open(os.path.join(out_dir, "candidate_manifest.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)
print("CANDIDATE_BUILT", out_pmx, len(raw), report["sha256"], "changed", len(changed), "ops", len(log))
