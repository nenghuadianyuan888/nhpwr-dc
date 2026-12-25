# -*- coding: utf-8 -*-
"""产品图规范化 v3：白底还原 → 连通域抠图 → 边缘软化 → 裁边 → 主体归一 → 透明画布。

v3 变更（解决 v2 遗留的两个观感问题）：
1. v2 直接对半透明 PNG 做阈值，导致主体发灰、边缘出现锯齿台阶；
   现先按白底展平还原成不透明照片，再从四边泛洪抠白底，主体恢复实心；
2. alpha 边缘做 1 像素高斯软化，去掉硬台阶；
3. 保留 v2 的不可用图替换表与主体 90% 归一。

注意：本脚本应当对未处理的原图运行（工作流从 source 分支取回 site/assets/img/product）。
"""
import os
import shutil
import sys
import tempfile
from collections import deque

from PIL import Image, ImageFilter

TARGET = 760           # 输出画布边长
SUBJECT = 0.9          # 主体长边占画布比例
WHITE = 250            # 展平/抠图用的白底参考值
TOL = 16               # 白底容差
SOFTEN = 1.1           # alpha 边缘高斯半径
SHARPEN_ABOVE = 1.15   # 放大倍数超过该值才锐化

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


def flatten_on_white(im):
    """把半透明图按白底展平，还原为不透明照片。"""
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (WHITE, WHITE, WHITE))
        bg.paste(im, (0, 0), im)
        return bg
    return im.convert("RGB")


def flood_white(rgb):
    """从四边泛洪，得到与外部连通的白底掩膜（1=背景）。"""
    w, h = rgb.size
    px = rgb.load()
    visited = bytearray(w * h)
    queue = deque()
    lo = WHITE - TOL

    def is_bg(x, y):
        r, g, b = px[x, y]
        return r >= lo and g >= lo and b >= lo

    edges = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)]
    edges += [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)]
    for x, y in edges:
        idx = y * w + x
        if not visited[idx] and is_bg(x, y):
            visited[idx] = 1
            queue.append((x, y))

    while queue:
        x, y = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                idx = ny * w + nx
                if not visited[idx] and is_bg(nx, ny):
                    visited[idx] = 1
                    queue.append((nx, ny))
    return visited, w, h


def matte(im):
    """返回抠好底、边缘软化的 RGBA 图。"""
    rgb = flatten_on_white(im)
    mask, w, h = flood_white(rgb)
    alpha = Image.new("L", (w, h), 255)
    ap = alpha.load()
    for y in range(h):
        row = y * w
        for x in range(w):
            if mask[row + x]:
                ap[x, y] = 0
    alpha = alpha.filter(ImageFilter.GaussianBlur(SOFTEN))
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def normalize(path, src=None):
    im = Image.open(src or path)
    out = matte(im)
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    cw, ch = out.size
    if not cw or not ch:
        raise ValueError("empty subject")
    scale = (TARGET * SUBJECT) / max(cw, ch)
    size = (max(1, round(cw * scale)), max(1, round(ch * scale)))
    out = out.resize(size, Image.LANCZOS)
    if scale > SHARPEN_ABOVE:
        out = out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=70, threshold=3))
    canvas = Image.new("RGBA", (TARGET, TARGET), (255, 255, 255, 0))
    canvas.paste(out, ((TARGET - out.width) // 2, (TARGET - out.height) // 2), out)
    canvas.save(path, optimize=True)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    pdir = os.path.join(root, "assets", "img", "product")
    if not os.path.isdir(pdir):
        print("no product dir:", pdir)
        return 1
    names = sorted(n for n in os.listdir(pdir) if n.lower().endswith(".png"))

    tmp = tempfile.mkdtemp(prefix="norm3-")
    try:
        for n in names:
            shutil.copy2(os.path.join(pdir, n), os.path.join(tmp, n))
        done = 0
        for n in names:
            path = os.path.join(pdir, n)
            src = os.path.join(tmp, REPLACE.get(n, n))
            if not os.path.exists(src):
                src = None
            try:
                normalize(path, src)
                done += 1
            except Exception as exc:  # noqa: BLE001
                print("skip", n, exc)
        print("normalized %d product images (v3 matte)" % done)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
