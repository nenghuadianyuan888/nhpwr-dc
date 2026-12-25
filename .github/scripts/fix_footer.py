# -*- coding: utf-8 -*-
"""构建产物页脚修正：sitemap 条数、版权行与最近构建日期。"""
import datetime
import os
import re
import sys

DIST = sys.argv[1] if len(sys.argv) > 1 else "."
TODAY = (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).strftime("%Y-%m-%d")


def count_urls(fn):
    p = os.path.join(DIST, fn)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fp:
        return fp.read().count("<url>")


n_zh = count_urls("sitemap.xml")
n_en = count_urls("sitemap-en.xml")

pat_copy_zh = re.compile(r"(?:\u00a9|&#169;) (\d{4}) \{&#39;name&#39;: &#39;([^&]*)&#39;[^<]*\} \u00b7 \u9c81ICP\u590700000000\u53f7")
pat_copy_old = re.compile(r"(?:\u00a9|&#169;) (\d{4}) \{&#39;name&#39;: &#39;([^&]*)&#39;[^<]*\}")
pat_sm_zh = re.compile(r'(<a href="/sitemap\.xml">sitemap\.xml</a><span class="dim">)[^<]*(</span>)')
pat_sm_en = re.compile(r'(<a href="/sitemap-en\.xml">sitemap-en\.xml</a><span class="dim">)[^<]*(</span>)')
pat_build = re.compile(r'(last build</span><span class="dim">)[^<]*(</span>)')

patched = 0
for base, _dirs, files in os.walk(DIST):
    for f in files:
        if not f.endswith(".html"):
            continue
        p = os.path.join(base, f)
        src = open(p, encoding="utf-8").read()
        out = src
        rights = "All rights reserved" if (os.sep + "en" + os.sep) in p else "\u4fdd\u7559\u6240\u6709\u6743\u5229"
        out = pat_copy_zh.sub(lambda m: "\u00a9 %s %s \u00b7 %s" % (m.group(1), m.group(2), rights), out)
        out = pat_copy_old.sub(lambda m: "\u00a9 %s %s" % (m.group(1), m.group(2)), out)
        if n_zh:
            out = pat_sm_zh.sub(lambda m: m.group(1) + str(n_zh) + " URLs" + m.group(2), out)
        if n_en:
            out = pat_sm_en.sub(lambda m: m.group(1) + str(n_en) + " URLs" + m.group(2), out)
        out = pat_build.sub(lambda m: m.group(1) + TODAY + m.group(2), out)
        if out != src:
            open(p, "w", encoding="utf-8").write(out)
            patched += 1

print("footer patched: %d files, zh=%s en=%s build=%s" % (patched, n_zh, n_en, TODAY))
