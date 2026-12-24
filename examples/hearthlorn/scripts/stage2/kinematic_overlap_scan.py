"""Kinematic worst-case screen of PMX capsule pairs over a VMD.

This is a *pre-screen*, not a replacement for native MMD physics. It places
every rigid capsule at its bone-following target using FK and measures allowed
capsule-capsule overlap. Cloth that swings away can be less overlapped; cloth
whose root target goes through an arm/leg/body is a high-risk frame to inspect
in native MMD.
"""
from __future__ import annotations
import argparse, json, math, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
VENDOR = HERE / "_ref_mmd_cli" / "vendor"
sys.path.insert(0, str(VENDOR))
from mmd_cli.formats import pmx, vmd  # noqa: E402
from mmd_cli import fk  # noqa: E402


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    n = math.sqrt(dot(a, a))
    return mul(a, 1 / n) if n > 1e-12 else (0.0, 1.0, 0.0)


def seg_seg_dist(p1, q1, p2, q2):
    # closest distance between segments p1-q1 and p2-q2 (Ericson)
    d1, d2, r = sub(q1, p1), sub(q2, p2), sub(p1, p2)
    a, e, f = dot(d1, d1), dot(d2, d2), dot(d2, r)
    eps = 1e-12
    if a <= eps and e <= eps:
        return math.sqrt(dot(r, r))
    if a <= eps:
        s, t = 0.0, max(0.0, min(1.0, f / e))
    else:
        c = dot(d1, r)
        if e <= eps:
            t, s = 0.0, max(0.0, min(1.0, -c / a))
        else:
            b = dot(d1, d2)
            den = a * e - b * b
            s = max(0.0, min(1.0, (b * f - c * e) / den)) if den > eps else 0.0
            t = (b * s + f) / e
            if t < 0:
                t = 0.0
                s = max(0.0, min(1.0, -c / a))
            elif t > 1:
                t = 1.0
                s = max(0.0, min(1.0, (b - c) / a))
    c1 = add(p1, mul(d1, s))
    c2 = add(p2, mul(d2, t))
    return math.sqrt(dot(sub(c1, c2), sub(c1, c2)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pmx", required=True)
    ap.add_argument("--motion", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--last", type=int)
    ap.add_argument("--rest", action="store_true", help="evaluate the no-motion rest pose")
    args = ap.parse_args()
    data = json.loads((STAGE / "00_基线备份" / "基线物理数据.json").read_text(encoding="utf-8"))
    model = pmx.load(args.pmx)
    motion = vmd.Motion("", [], [], [], [], [], []) if args.rest else vmd.load(args.motion)
    bones = data["bones"]
    bone_pos = {b["i"]: tuple(b["location"]) for b in bones}
    bnames = {b["name"]: b for b in bones}
    rig = data["rigids"]
    bybone = {b["name"]: b["i"] for b in bones}
    # Use all bones as FK targets; this also includes all parent chains.
    names = [b.name for b in model.bones]
    pose = fk.Pose(model, motion, names)
    pmx_index = {b.name: b.index for b in model.bones}
    # Rest direction of each capsule. PMX capsule local Y is its long axis.
    dirs = {}
    for r in rig:
        if r["type"] != 2:
            continue
        name, loc, h = r["name"], tuple(r["location"]), float(r["size"][1])
        if r["mode"] in (1, 2):
            b = bone_pos[r["bone"]]
            dirs[r["i"]] = norm(mul(sub(loc, b), 2.0))
        elif name in ("HIT_Pelvis", "HIT_Abdomen", "HIT_MidChest", "HIT_UpperChest_R", "HIT_UpperChest_L"):
            dirs[r["i"]] = (0.0, 1.0, 0.0)
        elif name.startswith(("HIT_", "PART_")):
            bname = r["bone_name"]
            # limb bone -> child; PART uses its own name's bone and the next joint
            if name.startswith("PART_"):
                limb = {"ShoulderPart1_R": "右腕", "ShoulderPart1_L": "左腕", "ElbowPart1_R": "右ひじ", "ElbowPart1_L": "左ひじ", "HipPart1_R": "右足", "HipPart1_L": "左足"}[bname]
                child = {"右腕": "右ひじ", "左腕": "左ひじ", "右ひじ": "右手首", "左ひじ": "左手首", "右足": "右ひざ", "左足": "左ひざ"}[limb]
                a, b = bone_pos[bybone[limb]], bone_pos[bybone[child]]
            elif name.startswith("HIT_UpperArm_"):
                a, b = bone_pos[bybone[bname]], bone_pos[bybone[{"右腕": "右ひじ", "左腕": "左ひじ"}[bname]]]
            elif name.startswith("HIT_Forearm_"):
                a, b = bone_pos[bybone[bname]], bone_pos[bybone[{"右ひじ": "右手首", "左ひじ": "左手首"}[bname]]]
            elif name.startswith("HIT_Thigh_"):
                a, b = bone_pos[bybone[bname]], bone_pos[bybone[{"右足": "右ひざ", "左足": "左ひざ"}[bname]]]
            elif name.startswith("HIT_Calf_"):
                a, b = bone_pos[bybone[bname]], bone_pos[bybone[{"右ひざ": "右足首", "左ひざ": "左足首"}[bname]]]
            else:
                raise ValueError(name)
            dirs[r["i"]] = norm(sub(b, a))
    active = [r for r in rig if r["mode"] in (1, 2) and r["mask"] != 0]
    statics = [r for r in rig if r["mode"] == 0 and not r["name"].startswith(("ANC_", "COL_"))]
    # Pair whitelist according to the PMX group/mask rules.
    pairs = []
    all_pairs = []
    for d in active:
        for s in statics:
            allowed = bool((d["mask"] & (1 << s["group"])) and (s["mask"] & (1 << d["group"])))
            all_pairs.append((d, s, allowed))
            if allowed:
                pairs.append((d, s))
    print(f"pairs={len(pairs)} active={len(active)} statics={len(statics)}", flush=True)
    last = 0 if args.rest else (args.last if args.last is not None else max(k.frame for k in motion.bones))
    recs = []
    t0 = time.time()
    for frame in range(0, last + 1, args.step):
        w = pose.world(frame)
        # world transform of rigid body target
        shapes = {}
        for r in active + statics:
            i = r["i"]
            bi = r["bone"]
            bn = r["bone_name"]
            wp, wr = w[pmx_index[bn]]
            c_rest, b_rest = tuple(r["location"]), tuple(bones[bi]["location"])
            c = add(wp, fk.rotate(wr, sub(c_rest, b_rest)))
            axis = fk.rotate(wr, dirs[i])
            half = 0.5 * float(r["size"][1])
            shapes[i] = (sub(c, mul(axis, half)), add(c, mul(axis, half)), float(r["size"][0]))
        worst = []
        excluded = []
        for d, s, allowed in all_pairs:
            p1, q1, r1 = shapes[d["i"]]
            p2, q2, r2 = shapes[s["i"]]
            # skip spheres as segments with zero length, still works
            dist = seg_seg_dist(p1, q1, p2, q2)
            overlap = r1 + r2 - dist
            if overlap > 0.03:
                if allowed:
                    worst.append((overlap, d["name"], s["name"]))
                else:
                    excluded.append((overlap, d["name"], s["name"]))
        worst.sort(reverse=True)
        excluded.sort(reverse=True)
        recs.append({
            "frame": frame,
            "worst": [[round(a, 4), b, c] for a, b, c in worst[:6]], "count": len(worst),
            "excluded_worst": [[round(a, 4), b, c] for a, b, c in excluded[:12]], "excluded_count": len(excluded),
        })
    out = {
        "kind": "FK kinematic target-overlap pre-screen (NOT native MMD result)",
        "pmx": args.pmx, "motion": args.motion, "step": args.step, "last": last,
        "seconds": round(time.time() - t0, 1), "records": recs,
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    top = sorted((((r["worst"][0] if r["worst"] else [0]), r["frame"]) for r in recs), reverse=True)[:20]
    print("TOP", top, flush=True)


if __name__ == "__main__":
    main()
