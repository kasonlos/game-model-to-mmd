"""Compose the five final Blender previews into a labelled overview sheet."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent.parent
PREV = ROOT / "04_preview"
OUT = PREV / "00_预览总览_ContactSheet.png"
W, H = 2000, 1730
BG_TOP = (10, 17, 31)
BG_BOTTOM = (19, 33, 55)


def font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def rounded_paste(canvas: Image.Image, path: Path, x: int, y: int, w: int, h: int):
    im = Image.open(path).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), radius=16, fill=255)
    canvas.paste(im, (x, y), mask)


def main():
    canvas = Image.new("RGB", (W, H), BG_TOP)
    px = canvas.load()
    for y in range(H):
        t = y / (H - 1)
        col = tuple(round(BG_TOP[i] * (1 - t) + BG_BOTTOM[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = col
    draw = ImageDraw.Draw(canvas)
    # Header / thin accent line.
    draw.text((56, 28), "钟表匠 · 失乡客", font=font(62, True), fill=(238, 244, 250))
    draw.text((60, 107), "HEARTHLORN  /  THE WATCHMAKER   ·   BLENDER CHARACTER RIG", font=font(26), fill=(134, 180, 222))
    right = "Blender 3.0  ·  327 骨骼  ·  32,349 顶点  ·  39,645 三角面"
    draw.text((W - 58, 82), right, font=font(28), fill=(202, 216, 230), anchor="ra")
    draw.line((56, 147, W - 56, 147), fill=(64, 103, 143), width=2)

    # Row 1: hero, rig pose, portrait.
    h1 = 760
    items1 = [
        ("01_主视觉_Hero.png", 543, "01  主视觉 · 三分之四视角"),
        ("05_骨骼姿势测试_RigTest.png", 543, "02  骨骼姿势测试 · 抬臂 / 躯干 / 头部变形"),
        ("04_面部特写_Portrait.png", 760, "03  面部、异色瞳与白蓝发辫特写"),
    ]
    gap1 = 28
    total1 = sum(w for _, w, _ in items1) + gap1 * (len(items1) - 1)
    x1 = (W - total1) // 2
    y1 = 170
    for filename, w, caption in items1:
        rounded_paste(canvas, PREV / filename, x1, y1, w, h1)
        draw.text((x1 + w // 2, y1 + h1 + 8), caption, font=font(26), fill=(208, 222, 235), anchor="ma")
        x1 += w + gap1

    # Row 2: front, back.
    h2 = 640
    items2 = [
        ("02_正面_Front.png", 457, "04  正面 · 全身与原始 A 字站姿"),
        ("03_背面_Back.png", 457, "05  背面 · 蓝色内衬、钟表纹章与长辫"),
    ]
    gap2 = 28
    total2 = sum(w for _, w, _ in items2) + gap2 * (len(items2) - 1)
    x2 = (W - total2) // 2
    y2 = 170 + h1 + 54 + 22
    for filename, w, caption in items2:
        rounded_paste(canvas, PREV / filename, x2, y2, w, h2)
        draw.text((x2 + w // 2, y2 + h2 + 8), caption, font=font(26), fill=(208, 222, 235), anchor="ma")
        x2 += w + gap2

    draw.line((56, H - 18, W - 56, H - 18), fill=(45, 77, 110), width=1)
    canvas.save(OUT, optimize=True)
    print("WROTE", OUT, canvas.size, OUT.stat().st_size)


if __name__ == "__main__":
    main()
