"""Read VMD motion metadata without modifying the source motion."""
from __future__ import annotations

import json
import struct
import sys
from collections import Counter
from pathlib import Path


def read_vmd(path: Path) -> dict:
    raw = path.read_bytes()
    if raw[:30] != b"Vocaloid Motion Data 0002\x00\x00\x00\x00\x00":
        # Some files omit part of the fixed-width header; report actual shape.
        if not raw.startswith(b"Vocaloid Motion Data 0002"):
            raise ValueError("not a VMD 0002 file")
    off = 30
    model_name = raw[off : off + 20].split(b"\0", 1)[0].decode("cp932", "replace")
    off += 20
    # VMD stores the counts before each section, not five counters together.
    n_bone = struct.unpack_from("<I", raw, off)[0]
    off += 4

    bone_counts: Counter[str] = Counter()
    bone_frames: Counter[str] = Counter()
    last_frame = 0
    first_frame = None
    for _ in range(n_bone):
        name = raw[off : off + 15].split(b"\0", 1)[0].decode("cp932", "replace")
        frame = struct.unpack_from("<I", raw, off + 15)[0]
        off += 111
        bone_counts[name] += 1
        bone_frames[name] = max(bone_frames[name], frame)
        last_frame = max(last_frame, frame)
        first_frame = frame if first_frame is None else min(first_frame, frame)

    n_morph = struct.unpack_from("<I", raw, off)[0]
    off += 4
    morph_counts: Counter[str] = Counter()
    morph_max: dict[str, int] = {}
    for _ in range(n_morph):
        name = raw[off : off + 15].split(b"\0", 1)[0].decode("cp932", "replace")
        frame, _weight = struct.unpack_from("<If", raw, off + 15)
        off += 23
        morph_counts[name] += 1
        morph_max[name] = max(morph_max.get(name, 0), frame)
        last_frame = max(last_frame, frame)
        first_frame = frame if first_frame is None else min(first_frame, frame)

    n_cam = struct.unpack_from("<I", raw, off)[0]
    off += 4
    n_light = struct.unpack_from("<I", raw, off + n_cam * 61)[0]
    off += n_cam * 61 + 4
    n_shadow = struct.unpack_from("<I", raw, off + n_light * 28)[0]
    off += n_light * 28 + 4 + n_shadow * 9
    n_ik = struct.unpack_from("<I", raw, off)[0]
    return {
        "file": str(path),
        "bytes": len(raw),
        "model_name": model_name,
        "declared": {
            "bone": n_bone,
            "morph": n_morph,
            "camera": n_cam,
            "light": n_light,
            "shadow": n_shadow,
            "ik": n_ik,
        },
        "first_keyframe": first_frame if first_frame is not None else 0,
        "last_keyframe": last_frame,
        "bone_keys": sum(bone_counts.values()),
        "morph_keys": sum(morph_counts.values()),
        "bone_names": sorted(bone_counts),
        "bone_key_counts": dict(bone_counts.most_common()),
        "bone_last_frames": dict(sorted(bone_frames.items(), key=lambda kv: (-kv[1], kv[0]))),
        "morph_names": sorted(morph_counts),
    }


if __name__ == "__main__":
    paths = [Path(a) for a in sys.argv[1:]]
    result = [read_vmd(p) for p in paths]
    print(json.dumps(result, ensure_ascii=False, indent=2))
