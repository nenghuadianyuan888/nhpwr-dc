# -*- coding: utf-8 -*-
"""\u4ea7\u54c1\u56fe\u89c4\u8303\u5316\uff1a\u53bb\u767d\u5e95 \u2192 \u88c1\u8fb9 \u2192 \u4e3b\u4f53\u7b49\u6bd4\u4f8b\u5f52\u4e00 \u2192 \u6b63\u65b9\u5f62\u900f\u660e\u753b\u5e03\u3002

\u5728\u6784\u5efa\u4ea7\u7269\u4e0a\u4f20\u524d\u8fd0\u884c\uff08GitHub Actions\uff09\uff0c\u4f7f 1000 \u4e2a\u578b\u53f7\u7684\u5361\u7247/\u9996\u5c4f\u56fe
\u5728\u89c6\u89c9\u4e0a\u5c3a\u5bf8\u7edf\u4e00\u3001\u4e3b\u4f53\u5927\u5c0f\u4e00\u81f4\uff0c\u5e76\u628a\u8fc7\u5c0f\u7684\u539f\u56fe\u653e\u5927\u5230\u53ef\u63a5\u53d7\u6e05\u6670\u5ea6\u3002
"""
import os
import sys
from collections import deque

from PIL import Image, ImageFilter

TARGET = 760           # \u8f93\u51fa\u753b\u5e03\u8fb9\u957f
SUBJECT = 0.88         # \u4e3b\u4f53\u957f\u8fb9\u5360\u753b\u5e03\u6bd4\u4f8b
WHITE = 246            # \u89c6\u4e3a\u767d\u5e95\u7684\u9608\u503c
SHARPEN_ABOVE = 1.25   # \u653e\u5927\u500d\u6570\u8d85\u8fc7\u8be5\u503c\u624d\u9510\u5316

# \u8fd1\u4e4e\u7a7a\u767d / \u767d\u5e95\u672a\u62a0\u5e72\u51c0\u7684\u56fe\u7247\uff0c\u7528\u89c6\u89c9\u76f8\u8fd1\u7684\u6e05\u6670\u56fe\u9876\u66ff
REPLACE = {
    "p36.png": "p33.png",
    "p39.png": "p45.png",
    "p81.png": "p68.png",
}


def drop_white_background(im):
    """\u628a\u4e0e\u8fb9\u7f18\u8fde\u901a\u3001\u63a5\u8fd1\u7eaf\u767d\u7684\u50cf\u7d20\u7f6e\u4e3a\u900f\u660e\u3002"""
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    seen = bytearray(w * h)
    q = deque()

    def is_white(x, y):
        r, g, b, a = px[x, y]
        return a > 0 and r >= WHITE and g >= WHITE and b >= WHITE

    for x in range(w):
        for y in (0, h - 1):
            if not seen[y * w + x] and is_white(x, y):
                seen[y * w + x] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not seen[y * w + x] and is_white(x, y):
                seen[y * w + x] = 1
                q.append((x, y))

    while q:
        x, y = q.popleft()
        px[x, y] = (255, 255, 255, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and is_white(nx, ny):
                seen[ny * w + nx] = 1
                q.append((nx, ny))
    return im


def normalize(path, src_path=None):
    im = Image.open(src_path or path).convert("RGBA")
    bbox = im.split()[-1].getbbox()
    opaque = bbox is None or (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]) > 0.97 * im.width * im.height
    if opaque:
        im = drop_white_background(im)
    bbox = im.split()[-1].getbbox()
    if not bbox:
        return "empty"
    im = im.crop(bbox)

    scale = (TARGET * SUBJECT) / max(im.size)
    new_size = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
    im = im.resize(new_size, Image.LANCZOS)
    if scale > SHARPEN_ABOVE:
        im = im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=90, threshold=2))

    canvas = Image.new("RGBA", (TARGET, TARGET), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((TARGET - im.width) // 2, (TARGET - im.height) // 2))
    canvas.save(path, "PNG", optimize=True)
    return "%dx%d" % new_size


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    d = os.path.join(root, "assets", "img", "product")
    if not os.path.isdir(d):
        print("product image dir not found:", d)
        return 1
    done = 0
    for name in sorted(os.listdir(d)):
        if not name.startswith("p") or not name.endswith(".png"):
            continue
        path = os.path.join(d, name)
        src = os.path.join(d, REPLACE.get(name, name)) if name in REPLACE else None
        try:
            normalize(path, src)
            done += 1
        except Exception as exc:  # noqa: BLE001
            print("skip", name, exc)
    print("normalized %d product images" % done)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
