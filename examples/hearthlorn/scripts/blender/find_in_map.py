"""Low-memory search of a very large AnimeStudio JSON AssetMap using mmap.

The Star Rail map exported from this installation is ~3.7 GB, so do not load
the whole JSON into memory with json.load().
"""
from __future__ import annotations

import argparse
import json
import mmap
import re
from collections import Counter, defaultdict
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("asset_map", type=Path)
    ap.add_argument("--pattern", action="append", required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--limit", type=int, default=120)
    args = ap.parse_args()

    found: dict[tuple, dict] = {}
    text = args.asset_map.read_bytes() if args.asset_map.stat().st_size < 10_000_000 else None
    with args.asset_map.open("rb") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        if mm[:2] == b"\xff\xfe":
            raise SystemExit("UTF-16 file not supported by this script")
        print(f"Map size: {len(mm):,} bytes")
        for pattern in args.pattern:
            rx = re.compile(pattern.encode("utf-8"), re.IGNORECASE)
            match_offsets = {m.start() for m in rx.finditer(mm)}
            print(f"Pattern {pattern!r}: {len(match_offsets):,} byte matches")
            for pos in sorted(match_offsets):
                start = mm.rfind(b"    {", 0, pos)
                end = mm.find(b"\n    }", pos)
                if start < 0 or end < 0:
                    continue
                chunk = mm[start : end + 6].decode("utf-8", errors="replace")
                chunk = chunk.rstrip().rstrip(",")
                try:
                    item = json.loads(chunk)
                except Exception as exc:
                    print("PARSE ERROR", pattern, pos, exc, repr(chunk[:200]))
                    continue
                key = (item.get("Source"), item.get("PathID"), item.get("Type"), item.get("Name"))
                found[key] = item
        mm.close()

    items = list(found.values())
    print(f"\nUnique matching entries: {len(items):,}")
    by_type = Counter(e["Type"] for e in items)
    print("By type:", dict(by_type.most_common()))
    by_source = Counter(e["Source"] for e in items)
    print("By source:")
    for src, n in by_source.most_common(30):
        print(f"  {n:5d} {src}")
    grouped: dict[str, list[str]] = defaultdict(list)
    for e in items:
        grouped[e["Type"]].append(e["Name"])
    for typ, names in sorted(grouped.items()):
        unique = sorted(set(names))
        print(f"\n[{typ}] {len(unique)} unique names")
        for name in unique[: args.limit]:
            print("  ", name)
        if len(unique) > args.limit:
            print(f"  ... ({len(unique)-args.limit} more)")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        report = {
            "patterns": args.pattern,
            "match_count": len(items),
            "by_type": dict(by_type),
            "by_source": [{"source": k, "count": v} for k, v in by_source.most_common()],
            "entries": sorted(items, key=lambda x: (x["Type"], x["Name"], x["Source"], x["PathID"])),
        }
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nWrote {args.out}")


if __name__ == "__main__":
    main()
