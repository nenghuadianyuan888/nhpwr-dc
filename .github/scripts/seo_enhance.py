# -*- coding: utf-8 -*-
"""发布前 SEO 增强（Claude SEO 审计发现项）：

1. 给 <img> 补 width/height，消除累计布局偏移（CLS）；
2. Product 结构化数据去掉占位的 price "0" 与 priceValidUntil（避免虚假价格标记），
   补 url 与技术参数 additionalProperty；Organization 补 contactPoint；
3. 过长标题（>60 字符）去掉与服务名重复的二级分类段，保留型号与公司名；
4. sitemap 的 lastmod 统一为构建日期；
5. 图片有同名 WebP 版本时把 <img> 的 src 直接换成 .webp（体积约为 PNG 的 1/10），
   原 PNG 保留在仓库作为 og:image / JSON-LD 与老客户端直链的兜底。
"""
import datetime
import json
import os
import re
import sys

from PIL import Image

TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d")

IMG_RE = re.compile(r"<img\b([^>]*)>", re.I)
WRAPPED_RE = re.compile(
    r'<picture><source srcset="[^"]*\.webp" type="image/webp">(<img\b[^>]*>)</picture>',
    re.I,
)
SRC_RE = re.compile(r'src="([^"]+)"', re.I)
LDJSON_RE = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
TABLE_RE = re.compile(r"<table>(.*?)</table>", re.S)
ROW_RE = re.compile(r"<tr>\s*<th>(.*?)</th>\s*<td>(.*?)</td>\s*</tr>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
CANON_RE = re.compile(r'<link rel="canonical" href="([^"]+)"')
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)
TITLE_PAT = re.compile(r"^(.+?)_([A-Za-z0-9\-]+)_([^_\-]+) - (.+)$", re.S)


def _size(root, src):
    if src.startswith("http") or src.startswith("data:"):
        return None
    path = os.path.join(root, src.lstrip("/"))
    if not os.path.exists(path):
        return None
    try:
        with Image.open(path) as im:
            return im.size
    except Exception:  # noqa: BLE001
        return None


def add_img_dims(html, root):
    changed = [0]

    def repl(m):
        attrs = m.group(1)
        if re.search(r"\bwidth=", attrs, re.I) or re.search(r"\bheight=", attrs, re.I):
            return m.group(0)
        s = SRC_RE.search(attrs)
        if not s:
            return m.group(0)
        size = _size(root, s.group(1))
        if not size:
            return m.group(0)
        changed[0] += 1
        return '<img%s width="%d" height="%d">' % (attrs, size[0], size[1])

    return IMG_RE.sub(repl, html), changed[0]


def use_webp(html, root):
    """img 指向的 PNG 有同名 .webp 时，直接把 src 换成 webp。

    不走 <picture> 包裹：站点里大量图片靠 `height:100%` + aspect-ratio 定尺寸，
    多一层 picture 元素会让百分比高度进入循环引用、回退到 HTML height 属性，
    卡片图会被撑到 760px。原图与 webp 像素尺寸一致，直接换 src 布局零变化；
    原 PNG 仍保留在仓库里（og:image / JSON-LD / 老浏览器直链都还能取到）。
    """
    html = WRAPPED_RE.sub(r"\1", html)  # 清掉历史遗留的 picture 包裹，保证可重复执行
    n = [0]

    def repl(m):
        tag = m.group(0)
        if "srcset=" in tag:
            return tag
        s = SRC_RE.search(tag)
        if not s:
            return tag
        src = s.group(1)
        if not src.lower().endswith(".png") or src.startswith(("http", "data:")):
            return tag
        if "qr" in src.lower():
            return tag  # 二维码保持 PNG
        webp = src[:-4] + ".webp"
        if not os.path.exists(os.path.join(root, webp.lstrip("/"))):
            return tag
        n[0] += 1
        return tag.replace('src="%s"' % src, 'src="%s"' % webp, 1)

    return IMG_RE.sub(repl, html), n[0]


def _specs(html):
    out = []
    idx = html.find("技术参数")
    if idx < 0:
        return out
    m = TABLE_RE.search(html, idx)
    if not m:
        return out
    for row in ROW_RE.finditer(m.group(1)):
        name = TAG_RE.sub("", row.group(1)).strip()
        value = TAG_RE.sub("", row.group(2)).strip()
        if name and value:
            out.append({"@type": "PropertyValue", "name": name, "value": value})
    return out[:25]


def trim_title(html):
    """标题超 60 字符时，去掉与服务名重复的分类段。"""
    m = TITLE_RE.search(html)
    if not m:
        return html, 0
    old = m.group(1)
    if len(old) <= 60:
        return html, 0
    p = TITLE_PAT.match(old)
    if not p:
        return html, 0
    head, sku, cat, brand = p.groups()
    if cat.strip() not in head:
        return html, 0
    new = "%s_%s - %s" % (head, sku, brand)
    if len(new) >= len(old):
        return html, 0
    html = html.replace(old, new)
    return html, 1


def fix_ld(html):
    canon = CANON_RE.search(html)
    url = canon.group(1) if canon else None
    specs = _specs(html)
    touched = [0]

    def repl(m):
        head, body, tail = m.group(1), m.group(2), m.group(3)
        try:
            data = json.loads(body)
        except Exception:  # noqa: BLE001
            return m.group(0)
        if not isinstance(data, dict):
            return m.group(0)
        kind = data.get("@type")
        changed = False
        if kind == "Product":
            offers = data.get("offers")
            if isinstance(offers, dict):
                offers.pop("price", None)
                offers.pop("priceValidUntil", None)
                data["offers"] = offers
                changed = True
            if url and "url" not in data:
                data["url"] = url
                changed = True
            if specs and "additionalProperty" not in data:
                data["additionalProperty"] = specs
                changed = True
        elif kind == "Organization":
            if "contactPoint" not in data:
                data["contactPoint"] = {
                    "@type": "ContactPoint",
                    "telephone": "+86-531-68684888",
                    "contactType": "sales",
                    "areaServed": "CN",
                    "availableLanguage": ["zh-CN", "en"],
                    "email": "18766446695@163.com",
                }
                changed = True
        if not changed:
            return m.group(0)
        touched[0] += 1
        return head + json.dumps(data, ensure_ascii=False, indent=1) + tail

    return LDJSON_RE.sub(repl, html), touched[0]


def bump_sitemap(root):
    n = 0
    for fn in ("sitemap.xml", "sitemap-en.xml"):
        p = os.path.join(root, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            src = fh.read()
        out = re.sub(r"<lastmod>[^<]*</lastmod>", "<lastmod>%s</lastmod>" % TODAY, src)
        if out != src:
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(out)
            n += 1
    return n


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    pages = imgs = lds = titles = pics = 0
    for base, dirs, files in os.walk(root):
        if ".git" in base:
            continue
        for f in files:
            if not f.endswith(".html"):
                continue
            p = os.path.join(base, f)
            with open(p, encoding="utf-8") as fh:
                src = fh.read()
            html, n_img = add_img_dims(src, root)
            html, n_pic = use_webp(html, root)
            html, n_ld = fix_ld(html)
            html, n_ti = trim_title(html)
            if html != src:
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(html)
                pages += 1
                imgs += n_img
                pics += n_pic
                lds += n_ld
                titles += n_ti
    sm = bump_sitemap(root)
    print(
        "seo polish: %d pages (img dims %d, webp %d, ld %d, titles %d), sitemaps %d"
        % (pages, imgs, pics, lds, titles, sm)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
