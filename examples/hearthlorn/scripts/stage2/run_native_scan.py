"""Drive the installed native MikuMikuDance for a sequential frame check.

Uses the vendored MIT-licensed mmd-cli only for window/control access. Images
are rendered by native MMD, not Blender.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
ROOT = STAGE.parent
VENDOR = HERE / "_ref_mmd_cli" / "vendor"
MMD_CLI = [sys.executable, "-m", "mmd_cli"]

MOTIONS = {
    "IRISOUT_M": {
        "vmd": Path(r"E:\MMD\NutsDanceMotion_IRISOUTforMMD\NutsDanceMotion_IRISOUTforMMD\IRISOUT_M.vmd"),
        "last": 785,
    },
    "HoldOnTight": {
        # mmd-cli's Unicode-safe path check rejects the dagger characters in the
        # source folder. This is a byte-identical ASCII-path working copy.
        "vmd": HERE / "_inputs" / "HoldOnTight_motion.vmd",
        "source_vmd": Path(r"E:\MMD\Hold on Tight short by † Fairy Tale †\Hold on Tight short by 侕 Fairy Tale 侕\motion.vmd"),
        "last": 436,
    },
    "PhutHon": {
        "vmd": Path(r"E:\MMD\Motion [Phut Hon] By [Alexander]\Motion [Phut Hon] By [Alexander]\Motion.vmd"),
        "last": 1140,
    },
}


def env():
    e = os.environ.copy()
    e["PYTHONPATH"] = str(VENDOR)
    e["PYTHONUTF8"] = "1"
    e["PYTHONIOENCODING"] = "utf-8"
    return e


def cli(args: list[str], timeout=180):
    cp = subprocess.run(
        MMD_CLI + args,
        env=env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
    )
    out = cp.stdout.decode("utf-8", "replace").strip()
    err = cp.stderr.decode("utf-8", "replace").strip()
    if cp.returncode != 0:
        raise RuntimeError(f"mmd-cli failed rc={cp.returncode}: {out[:500]} {err[:500]}")
    return json.loads(out) if out else {}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="baseline")
    ap.add_argument("--pmx", required=True)
    ap.add_argument("--motion", choices=[*MOTIONS, "all"], default="all")
    ap.add_argument("--step", type=int, default=5)
    ap.add_argument("--evidence-root", default=str(STAGE / "01_基线证据"))
    ap.add_argument("--size", nargs=2, type=int, help="render size; if omitted keep the MMD view size")
    ap.add_argument("--only-frames", default="", help="comma-separated frame subset to export; still steps every frame sequentially")
    args = ap.parse_args()

    pmx = Path(args.pmx).resolve()
    if not pmx.is_file():
        raise FileNotFoundError(pmx)
    evidence = Path(args.evidence_root).resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    selected = list(MOTIONS) if args.motion == "all" else [args.motion]
    manifest_path = evidence / "scan_manifest.json"
    manifest = {
        "tag": args.tag,
        "started": dt.datetime.now().isoformat(timespec="seconds"),
        "pmx": str(pmx),
        "pmx_sha256": sha256(pmx),
        "step": args.step,
        "engine": "installed MikuMikuDance.exe, native physics ON, native image export 1920x1080",
        "motions": [],
    }
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if old.get("tag") == args.tag and old.get("pmx_sha256") == manifest["pmx_sha256"]:
            manifest["motions"] = [m for m in old.get("motions", []) if m.get("name") not in selected]
    for name in selected:
        spec = MOTIONS[name]
        last = spec["last"]
        frames = list(range(0, last + 1, args.step))
        if frames[-1] != last:
            frames.append(last)
        if args.only_frames:
            wanted = sorted({int(x) for x in args.only_frames.split(",") if x.strip() != ""})
            frames = [f for f in wanted if 0 <= f <= last]
            if not frames:
                raise ValueError("--only-frames selected no valid frame")
        outdir = evidence / name / "frames"
        outdir.mkdir(parents=True, exist_ok=True)
        script = STAGE / "scripts" / f"_batch_{args.tag}_{name}.txt"
        lines = [
            "new",
            f'model load "{pmx}"',
            f'motion load "{spec["vmd"]}" --frame 0 --model 0',
        ]
        frame_set = set(frames)
        for f in range(last + 1):
            lines.append(f"frame set {f}")
            if f in frame_set:
                out = (outdir / f"{name}_f{f:04d}.png").resolve()
                if out.exists():
                    out.unlink()
                size_arg = f" --size {args.size[0]} {args.size[1]}" if args.size and len([x for x in lines if x.startswith("render image")]) == 0 else ""
                lines.append(f'render image "{out}"{size_arg}')
        script.write_text("\n".join(lines) + "\n", encoding="utf-8")
        logjson = evidence / name / f"{name}_{args.tag}_native_batch.json"
        entry = {
            "name": name,
            "vmd": str(spec["vmd"]),
            "vmd_sha256": sha256(spec["vmd"]),
            "last_frame": last,
            "sample_frames": frames,
            "sample_count": len(frames),
            "frames_dir": str(outdir),
            "batch_log": str(logjson),
        }
        manifest["motions"].append(entry)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{args.tag}] {name}: {len(frames)} renders across {last+1} sequential frames", flush=True)
        t0 = time.time()
        cp = subprocess.run(
            MMD_CLI + ["--timeout", "45", "--out", str(logjson), "batch", str(script), "--keep-going"],
            env=env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=2400,
        )
        stdout = cp.stdout.decode("utf-8", "replace").strip()
        stderr = cp.stderr.decode("utf-8", "replace").strip()
        (evidence / name / f"{name}_{args.tag}_native_stdout.txt").write_text(stdout + "\n" + stderr, encoding="utf-8")
        entry["seconds"] = round(time.time() - t0, 1)
        entry["batch_rc"] = cp.returncode
        try:
            batch_doc = json.loads(logjson.read_text(encoding="utf-8"))
            entry["batch_ok"] = bool(batch_doc.get("ok"))
            entry["batch_failed"] = batch_doc.get("failed")
            entry["batch_ran"] = batch_doc.get("ran")
            for bad in batch_doc.get("results", []):
                if not bad.get("ok", True):
                    print(f"[{args.tag}] {name}: FAILED line {bad.get('line')} argv={bad.get('argv')} err={bad.get('error')}", flush=True)
        except Exception as e:
            entry["batch_parse_error"] = str(e)
        missing = [f for f in frames if not (outdir / f"{name}_f{f:04d}.png").is_file()]
        entry["missing"] = missing
        print(f"[{args.tag}] {name}: rc={cp.returncode} elapsed={entry['seconds']}s missing={len(missing)}", flush=True)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        if missing or cp.returncode != 0:
            raise RuntimeError(f"{name}: native batch rc={cp.returncode}, missing {missing[:20]}")
    manifest["finished"] = dt.datetime.now().isoformat(timespec="seconds")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SCAN_DONE", flush=True)


if __name__ == "__main__":
    main()
