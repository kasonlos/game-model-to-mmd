import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
d = json.loads((ROOT / "00_基线备份" / "基线物理数据.json").read_text(encoding="utf-8"))
rigids = d["rigids"]
bones = d["bones"]
parent = {b["i"]: b["parent"] for b in bones}
byname = {b["name"]: b for b in bones}

by = collections.defaultdict(list)
for r in rigids:
    if r["mode"] == 2:
        by[(r["group"], r["mask"])].append(r)
for key, vals in sorted(by.items()):
    print(f"\nGROUP {key} COUNT {len(vals)}")
    for r in vals:
        print(
            f"{r['i']:3} {r['name']:34} bone={r['bone_name']:28} "
            f"r={r['size'][0]:.3f} h={r['size'][1]:.2f} "
            f"loc={[round(a, 2) for a in r['location']]} mass={r['mass']:.2f} "
            f"va={r['velocity_attenuation']} ra={r['rotation_attenuation']}"
        )

print("\nNON-HAIR DYNAMIC COUNTS")
counts = collections.Counter()
for r in rigids:
    if r["mode"] == 2:
        counts[r["name"].split("_")[0]] += 1
print(dict(counts))

print("\nSTATIC COLLIDERS")
for r in rigids:
    if r["mode"] == 0 and not r["name"].startswith(("ANC_", "COL_")):
        b = bones[r["bone"]]
        print(
            f"{r['i']:3} {r['name']:28} bone={r['bone_name']:20} parent={bones[b['parent']]['name'] if b['parent']>=0 else None:20} "
            f"g={r['group']} m={r['mask']} r={r['size'][0]} h={r['size'][1]} "
            f"loc={[round(a, 2) for a in r['location']]} rot={[round(a, 3) for a in r['rotation']]}"
        )

print("\nROOT/CHAIN STRUCTURE OF DYNAMIC BODIES")
rdest = {j["dest"]: j["src"] for j in d["joints"]}
for r in rigids:
    if r["mode"] == 2 and (r["name"].split("_")[0] not in ("Hair",)):
        src = rdest.get(r["i"])
        srcname = rigids[src]["name"] if src is not None else "-"
        print(f"{r['i']:3} {r['name']:34} <- {srcname}")
