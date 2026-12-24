"""Simple guardrail on native renders: colored silhouette area and frame spikes."""
from PIL import Image
import numpy as np
import pathlib
import sys


def scan(d):
    fs = sorted(pathlib.Path(d).glob("*.png"))
    areas = []
    bad = []
    edge = []
    last_a = None
    for p in fs:
        a = np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
        # colored, non-white pixels: excludes gray grid and soft gray ground shadow
        mask = (a.max(axis=2) - a.min(axis=2) > 28) & (a.min(axis=2) < 235)
        yy, xx = np.where(mask)
        areas.append(len(xx))
        last_a = a.shape[:2]
        if len(xx) == 0:
            bad.append(p.name)
            continue
        bbox = (int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max()))
        if bbox[0] <= 1 or bbox[2] >= a.shape[1] - 2 or bbox[3] >= a.shape[0] - 2:
            edge.append((p.stem, bbox))
    arr = np.array(areas, dtype=float)
    jumps = np.abs(np.diff(arr)) if len(arr) > 1 else np.array([0])
    print(
        "/".join(pathlib.Path(d).parts[-4:]),
        "n", len(fs),
        "empty", len(bad),
        "area_percent_mean", round(float(arr.mean() / (last_a[0] * last_a[1]) * 100), 2),
        "min_pixels", int(arr.min()),
        "max_pixels", int(arr.max()),
        "max_step_percent_of_max", round(float(jumps.max() / arr.max() * 100), 1),
        "edge_touch_frames", len(edge),
        edge[:6],
    )


root = pathlib.Path(__file__).resolve().parent.parent
for m in ("IRISOUT_M", "HoldOnTight", "PhutHon"):
    scan(root / "01_基线证据" / m / "frames")
for m in ("IRISOUT_M", "HoldOnTight", "PhutHon"):
    p = root / "02_隔离候选" / "C01_衣摆补全双臂碰撞" / "native_test" / m / "frames"
    if p.is_dir():
        scan(p)
