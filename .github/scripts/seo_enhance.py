# -*- coding: utf-8 -*-
"""发布前 SEO 增强（Claude SEO 审计发现项）：

1. 给 <img> 补 width/height，消除累计布局偏移（CLS）；
2. Product 结构化数据去掉占位的 price "0" 与 priceValidUntil（避免虚假价格标记），
   补 url 与技术参数 additionalProperty；
3. sitemap 的 lastmod 统一为构建日期。
"""
import datetime
import json
import os
import re
import sys

from PIL import Image

TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d")

IMG_RE = re.compile(r"<img\b([^>]*)>", re.I)
SRC_RE = re.compile(r'src="([^"]+)"', re.I)
LDJSON_RE = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)
TABLE_RE = re.compile(r"<table>(.*?)</table>", re.S)
ROW_RE = re.compile(r"<tr>\s*<th>(.*?)</th>\s*<td>(.*?)</td>\s*</tr>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
CANON_RE = re.compile(r'<link rel="canonical" href="([^"]+)"')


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


def fix_product_ld(html):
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
        if not isinstance(data, dict) or data.get("@type") != "Product":
            return m.group(0)
        offers = data.get("offers")
        if isinstance(offers, dict):
            offers.pop("price", None)
            offers.pop("priceValidUntil", None)
            data["offers"] = offers
        if url and "url" not in data:
            data["url"] = url
        if specs and "additionalProperty" not in data:
            data["additionalProperty"] = specs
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
    pages = imgs = lds = 0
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
            html, n_ld = fix_product_ld(html)
            if html != src:
                with open(p, "w", encoding="utf-8") as fh:
                    fh.write(html)
                pages += 1
                imgs += n_img
                lds += n_ld
    sm = bump_sitemap(root)
    print("seo polish: %d pages (img dims %d, product ld %d), sitemaps %d" % (pages, imgs, lds, sm))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
