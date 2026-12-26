#!/usr/bin/env python3
"""把 /news/<type>/u####/ 标题文章的 <title> 与 OG/Twitter 标题恢复为 h1 原文。

seo_fix.py 会把中文标题压到 34 字以内，导致表内标题被截断；
这些文章要求标题逐字采用，故在其后强制回写。
"""
import html
import re
import sys
from pathlib import Path

T = re.compile(r"<title>(.*?)</title>", re.S)
H = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
OG = re.compile(r'(<meta property="og:title" content=")(.*?)(")', re.S)
TW = re.compile(r'(<meta name="twitter:title" content=")(.*?)(")', re.S)
TAG = re.compile(r"<[^>]+>")


def plain(s):
    return html.unescape(TAG.sub("", s)).strip()


def main(root):
    root = Path(root)
    n = 0
    for p in root.rglob("index.html"):
        if len(p.parts) < 3 or not re.fullmatch(r"u\d{4}", p.parts[-2]):
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        m = H.search(t)
        if not m:
            continue
        title = plain(m.group(1))
        if not title:
            continue
        esc = html.escape(title, quote=False)
        cur = T.search(t)
        if not cur:
            continue
        if cur.group(1).strip() == esc:
            continue
        t = T.sub(lambda _: "<title>%s</title>" % esc, t, count=1)
        t = OG.sub(lambda mm: mm.group(1) + esc + mm.group(3), t, count=1)
        t = TW.sub(lambda mm: mm.group(1) + esc + mm.group(3), t, count=1)
        p.write_text(t, encoding="utf-8")
        n += 1
    print("article titles restored:", n)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
