# -*- coding: utf-8 -*-
"""产品图规范化 v2：去白底 → 裁边 → 主体等比例归一 → 正方形透明画布。

v2 变更：
1. 增加主体密度裁边，解决白底照片里主体偏小、留白过大的问题；
2. 扩充不可用图（夜间拍摄/几乎全黑/严重模糊）的替换表；
3. 替换源统一取自原图快照，避免处理顺序导致的二次缩放。
"""
import os
import shutil
import sys
import tempfile
from collections import deque

from PIL import Image, ImageFilter

TARGET = 760           # 输出画布边长
SUBJECT = 0.9          # 主体长边占画布比例
WHITE = 246            # 视为白底的阈值
SHARPEN_ABOVE = 1.2    # 放大倍数超过该值才锐化

# 不可用图（夜间拍摄、几乎全黑、严重模糊）用视觉相近的清晰图顶替
REPLACE = {
    "p21.png": "p16.png",
    "p25.png": "p13.png",
    "p26.png": "p30.png",
    "p36.png": "p33.png",
    "p39.png": "p45.png",
    "p44.png": "p51.png",
    "p60.png": "p63.png",
    "p80.png": "p75.png",
    "p81.png": "p68.png",
}


def drop_white_background(im):
    """把与边缘连通、接近纯白的像素置为透明。"""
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


def dense_bbox(im, ratio=0.004):
    """按行/列不透明像素密度裁边，忽略极细的阴影与噪点。"""
    a = im.split()[-1]
    w, h = a.size
    ap = a.load()
    col_hits = [0] * w
    row_hits = [0] * h
    for y in range(h):
        for x in range(w):
            if ap[x, y] > 40:
                col_hits[x] += 1
                row_hits[y] += 1
    minx, maxx, miny, maxy = 0, w - 1, 0, h - 1
    thr_c = max(1, int(h * ratio))
    thr_r = max(1, int(w * ratio))
    while minx < maxx and col_hits[minx] < thr_c:
        minx += 1
    while maxx > minx and col_hits[maxx] < thr_c:
        maxx -= 1
    while miny < maxy and row_hits[miny] < thr_r:
        miny += 1
    while maxy > miny and row_hits[maxy] < thr_r:
        maxy -= 1
    return (minx, miny, maxx + 1, maxy + 1)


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

    # 主体占比过小时，按密度再裁一次，避免卡片里主体显得很小
    area_ratio = (im.width * im.height) / float(TARGET * TARGET)
    if area_ratio > 1.6 or max(im.size) < TARGET * 0.75:
        tight = dense_bbox(im)
        if tight[2] - tight[0] > 20 and tight[3] - tight[1] > 20:
            im = im.crop(tight)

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
    # 先把原始图拷到临时目录，替换/归一都从原图取，避免二次处理与顺序依赖
    tmp = tempfile.mkdtemp(prefix="prodimg-")
    try:
        for name in os.listdir(d):
            if name.startswith("p") and name.endswith(".png"):
                shutil.copy2(os.path.join(d, name), os.path.join(tmp, name))
        done = 0
        for name in sorted(os.listdir(d)):
            if not name.startswith("p") or not name.endswith(".png"):
                continue
            path = os.path.join(d, name)
            src = os.path.join(tmp, REPLACE.get(name, name))
            if not os.path.exists(src):
                src = None
            try:
                normalize(path, src)
                done += 1
            except Exception as exc:  # noqa: BLE001
                print("skip", name, exc)
        print("normalized %d product images" % done)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
