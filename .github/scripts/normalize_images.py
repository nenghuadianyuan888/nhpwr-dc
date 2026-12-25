# -*- coding: utf-8 -*-
"""产品图规范化 v4：白底还原 → 连通域抠图 → 实心化 → 裁边 → 视觉归一 → 透明画布。

v4 相对 v3 的改动（针对“部分图片不完整、发白、大小不一”）：
1. 视觉归一改为按高度 86%、宽度上限 94%：v3 用长边 90%，
   矮宽的机柜被压得很小、窄高的顶满画布，卡片里大小参差；
2. 半透明羽化带实心化：部分素材本身 alpha 偏淡，叠在白卡上就是“幽灵”；
   v4 把 alpha<0.35 判为背景、>0.85 判为实体，中间线性过渡，主体恢复实心；
3. 低对比素材轻度增强（主体亮度标准差 < 25 时 +14% 对比度、-3% 亮度），
   纯白机柜在白卡上还能看出缝隙与轮廓；
4. 不可用素材替换表更新：剔除残影/残缺/拼图素材，改用同系列整机图。

注意：本脚本应当对未处理的原图运行（工作流从 source 分支取回 site/assets/img/product）。
"""
import os
import shutil
import sys
import tempfile
from collections import deque

from PIL import Image, ImageEnhance, ImageFilter

TARGET = 760           # 输出画布边长
H_RATIO = 0.86         # 主体高度占画布比例
W_LIMIT = 0.94         # 主体宽度上限
WHITE = 250            # 展平/抠图用的白底参考值
TOL = 16               # 白底容差
A_LO, A_HI = 0.35, 0.85  # 实心化阈值
SHARPEN_ABOVE = 1.15

# 不可用素材 → 替换素材（残影/残缺/拼图/过曝，改用同系列整机图）
REPLACE = {
    "p21.png": "p33.png",   # 只剩一条门缝的侧视残影
    "p25.png": "p32.png",   # 蓝框空门板，主体几乎全透明
    "p26.png": "p40.png",   # 过曝散热片特写
    "p36.png": "p67.png",   # 白门贴白墙，主体透明度极高
    "p39.png": "p30.png",   # 同上，几乎看不见柜体
    "p44.png": "p12.png",   # 一张图拼两个产品，卡片里很乱
    "p60.png": "p09.png",   # 白色双门柜过曝
    "p80.png": "p56.png",   # 2.8:1 超宽并柜长条，方形卡片里被压成一条
    "p81.png": "p68.png",   # 半透明残影
}


def flatten_on_white(im):
    if im.mode == "RGBA":
        bg = Image.new("RGB", im.size, (WHITE, WHITE, WHITE))
        bg.paste(im, (0, 0), im)
        return bg
    return im.convert("RGB")


def flood_white(rgb):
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
    rgb = flatten_on_white(im)
    mask, w, h = flood_white(rgb)
    alpha = Image.new("L", (w, h), 255)
    ap = alpha.load()
    for y in range(h):
        row = y * w
        for x in range(w):
            if mask[row + x]:
                ap[x, y] = 0
    out = rgb.convert("RGBA")
    out.putalpha(alpha)
    return out


def solidify(im):
    """半透明羽化带实心化，边缘仍保留 1px 过渡。"""
    a = im.getchannel("A")
    lo, hi = int(A_LO * 255), int(A_HI * 255)
    a = a.point(
        lambda v: 0 if v <= lo else (255 if v >= hi else int((v - lo) * 255 / (hi - lo)))
    )
    a = a.filter(ImageFilter.GaussianBlur(0.8))
    im.putalpha(a)
    return im


def measure(im):
    """主体亮度均值与标准差（用于判断是否过曝/低对比）。"""
    a = im.getchannel("A").point(lambda v: 255 if v > 200 else 0)
    if not a.getbbox():
        return None
    small = im.convert("RGB").resize((160, 160))
    sm = a.resize((160, 160))
    px, ap = small.load(), sm.load()
    vals = []
    for y in range(160):
        for x in range(160):
            if ap[x, y]:
                r, g, b = px[x, y]
                vals.append((r + g + b) / 3)
    if len(vals) < 40:
        return None
    mean = sum(vals) / len(vals)
    var = sum((v - mean) ** 2 for v in vals) / len(vals)
    return mean, var ** 0.5


def normalize(path, src=None):
    im = Image.open(src or path)
    out = solidify(matte(im))
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    cw, ch = out.size
    if not cw or not ch:
        raise ValueError("empty subject")
    m = measure(out)
    if m and m[1] < 25:                     # 低对比（白柜贴白底）
        alpha = out.getchannel("A")
        rgb = ImageEnhance.Contrast(out.convert("RGB")).enhance(1.14)
        rgb = ImageEnhance.Brightness(rgb).enhance(0.97)
        out = rgb.convert("RGBA")
        out.putalpha(alpha)
    scale = min((TARGET * H_RATIO) / ch, (TARGET * W_LIMIT) / cw)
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
    tmp = tempfile.mkdtemp(prefix="norm4-")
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
        print("normalized %d product images (v4)" % done)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
