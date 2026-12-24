import json, sys, collections
from pathlib import Path
root = Path(__file__).resolve().parent.parent / "01_基线证据"
for motion in ("IRISOUT_M", "HoldOnTight", "PhutHon"):
    d = json.loads((root / motion / "kinematic_overlap_screen.json").read_text(encoding="utf-8"))
    print("\n====", motion, "frames", len(d["records"]), "====")
    for key in ("worst", "excluded_worst"):
        best = {}
        frames = {}
        for r in d["records"]:
            for ov, a, b in r[key]:
                if ov > best.get((a, b), [0])[0]:
                    best[(a, b)] = [ov, r["frame"]]
                    frames[(a, b)] = [r["frame"]]
                elif ov == best[(a,b)][0] and r["frame"] not in frames[(a,b)]:
                    frames[(a,b)].append(r["frame"])
        print("--", key, "pairs", len(best))
        for (a, b), (ov, f) in sorted(best.items(), key=lambda kv: -kv[1][0])[:22]:
            print(f"{ov:.3f} f{f:4} n={len(frames[(a,b)]):4} {a:34} vs {b}")
    recs = d["records"]
    for key in ("worst", "excluded_worst"):
        for th in (0.1,0.25,0.5):
            print(key, ">", th, sum(1 for r in recs if r[key] and r[key][0][0] > th))

    # group excluded overlaps by dynamic family and target static family
    agg = collections.Counter()
    for r in recs:
        for ov,a,b in r.get("excluded_worst",[]):
            if ov > 0.15:
                af = "_".join(a.split("_")[1:3])
                agg[(af,b)] += 1
    print("excluded families >.15 top", agg.most_common(20))
