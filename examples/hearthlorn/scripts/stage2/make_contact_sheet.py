"""Make labeled contact sheets from native MMD renders for visual frame review."""
from __future__ import annotations

import argparse
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def font(size):
    for p in (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--pattern", default="*.png")
    ap.add_argument("--out", required=True)
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--rows", type=int, default=4)
    ap.add_argument("--tw", type=int, default=360)
    ap.add_argument("--th", type=int, default=405)
    ap.add_argument("--crop", default="480,0,1440,1080")
    ap.add_argument("--start", type=int, default=0)
    args = ap.parse_args()
    x0, y0, x1, y1 = [int(v) for v in args.crop.split(",")]
    files = sorted(Path(args.dir).glob(args.pattern))
    if args.start:
        files = files[args.start:]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    per = args.cols * args.rows
    label_h = 26
    fnt = font(20)
    for page, a in enumerate(range(0, len(files), per)):
        chunk = files[a:a + per]
        sheet = Image.new("RGB", (args.cols * args.tw, args.rows * (args.th + label_h)), (242, 242, 242))
        d = ImageDraw.Draw(sheet)
        for k, p in enumerate(chunk):
            c, r = k % args.cols, k // args.cols
            im = Image.open(p).convert("RGB")
            sx, sy = im.width / 1920.0, im.height / 1080.0
            im = im.crop((int(x0 * sx), int(y0 * sy), min(int(x1 * sx), im.width), min(int(y1 * sy), im.height)))
            im.thumbnail((args.tw, args.th), Image.Resampling.LANCZOS)
            px = c * args.tw + (args.tw - im.width) // 2
            py = r * (args.th + label_h) + label_h
            sheet.paste(im, (px, py))
            d.text((c * args.tw + 6, r * (args.th + label_h) + 2), p.stem, fill=(0, 0, 0), font=fnt)
            d.rectangle([c * args.tw, r * (args.th + label_h), (c + 1) * args.tw - 1, (r + 1) * (args.th + label_h) - 1], outline=(185, 185, 185), width=1)
        dest = out / f"sheet_{page + 1:02d}.jpg"
        sheet.save(dest, quality=92)
        print(dest)


if __name__ == "__main__":
    main()
