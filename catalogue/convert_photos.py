#!/usr/bin/env python3
"""Convert product photos to the catalogue's WebP format.

Usage: python3 catalogue/convert_photos.py INPUT_DIR OUTPUT_DIR

Name each input like "Sultan Al Oud.jpg" (a 6 ml roller), or with the size,
such as "Sultan 35ml.jpg" or "Selfie 12ml.jpg". The output is
<slug>-<roller|NNml>.webp, for example sultan-35ml.webp, 600 x 800
portrait (3:4), centre-cropped, WebP quality 80. Needs Pillow (pip install pillow).
"""
import os
import re
import sys

from PIL import Image, ImageOps

WIDTH, HEIGHT, QUALITY = 600, 800, 80


def output_name(stem):
    m = re.match(r"(.*?)\s+(\d+)ml$", stem)
    base, kind = (m.group(1), m.group(2) + "ml") if m else (stem, "roller")
    slug = re.sub(r"[^a-z0-9]+", "-", base.lower().replace("&", "and")).strip("-")
    return f"{slug}-{kind}.webp"


def convert(src, dst):
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    w, h = im.size
    target_w = round(h * WIDTH / HEIGHT)
    if w > target_w:
        left = (w - target_w) // 2
        im = im.crop((left, 0, left + target_w, h))
    im.resize((WIDTH, HEIGHT), Image.LANCZOS).save(dst, "WEBP", quality=QUALITY, method=6)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src_dir, out_dir = sys.argv[1:]
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(src_dir)):
        stem, ext = os.path.splitext(name)
        if ext.lower() not in (".jpg", ".jpeg", ".png"):
            continue
        out = output_name(stem)
        convert(os.path.join(src_dir, name), os.path.join(out_dir, out))
        print(f"{name} -> {out}")


if __name__ == "__main__":
    main()
