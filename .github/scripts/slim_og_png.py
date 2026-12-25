#!/usr/bin/env python3
"""压缩产品图 PNG（og:image 用）：超过 1200px 的缩小，统一转 256 色调色板 PNG。
webp 版本已由 webp_images.py 生成并用于正文，此处只为社交预览保留轻量 PNG。"""
from pathlib import Path
from PIL import Image

n = 0
for p in sorted(Path("assets/img/product").glob("*.png")):
    if not p.with_suffix(".webp").exists():
        continue
    im = Image.open(p).convert("RGB")
    if max(im.size) > 1200:
        im.thumbnail((1200, 1200), Image.LANCZOS)
    im.quantize(colors=256).save(p, optimize=True)
    n += 1
print(f"og png slimmed: {n}")
