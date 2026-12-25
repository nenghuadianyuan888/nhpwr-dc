#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""部署期 SEO/GEO 修整（幂等，在 seo_enhance.py 之后运行）。

1) 标题：品牌后缀统一为「- 能华机电」、去重复段、长度收敛（中 34 / 英 60 字符）、全站同题去重
2) description：同题去重，长度收敛到 50-160
3) 产品单品页补 Product、案例详情页补 Article 结构化数据
4) 生成 404.html（noindex）
5) 补 RSS alternate
6) 补全栏目内链（目录子页、新闻全部文章、全部案例），消除孤页
"""
import json
import re
import sys
import html as H
from collections import Counter, defaultdict
from pathlib import Path

BRAND_ZH, BRAND_EN, SHORT_ZH = "济南能华机电设备有限公司", "Nenghua", "能华机电"
MARK = "<!--seo-fix:v1-->"
ZH_LIMIT, EN_LIMIT, DESC_MIN, DESC_MAX = 34, 60, 50, 160
T_RE = re.compile(r"<title>(.*?)</title>", re.S)
D_RE = re.compile(r'(<meta name="description" content=")(.*?)(")', re.S)
OGT_RE = re.compile(r'(<meta property="og:title" content=")(.*?)(")', re.S)
TWT_RE = re.compile(r'(<meta name="twitter:title" content=")(.*?)(")', re.S)
PROD_RE = re.compile(r'"@type"\s*:\s*"Product"')
ART_RE = re.compile(r'"@type"\s*:\s*"(?:Article|NewsArticle|BlogPosting)"')


def url_path(rel):
    if rel == "index.html":
        return "/"
    return "/" + rel[: -len("index.html")] if rel.endswith("index.html") else "/" + rel


def is_en(rel):
    return rel.startswith("en/")


def un(e):
    for _ in range(3):
        n = H.unescape(e)
        if n == e:
            break
        e = n
    return e.strip()


def sq(s):
    return re.sub(r"[\s_\-·]+", "", s).lower()


def split_brand(t, en):
    for b in ((f" | {BRAND_EN}", f" — {BRAND_EN}") if en else (f" - {BRAND_ZH}", f" - {SHORT_ZH}")):
        if t.endswith(b):
            return t[: -len(b)].strip(), b
    return t.strip(), ""


def clean_core(core):
    core = core.replace(BRAND_ZH, "").replace("__", "_").strip("_ ")
    out, seen = [], set()
    for s in [x.strip() for x in core.split("_") if x.strip()]:
        k = sq(s)
        if k in seen:
            continue
        if any(k and k in x for x in seen if len(x) >= 3):
            continue
        if any(x and x in k and len(k) - len(x) <= 2 for x in seen if len(x) >= 4):
            continue
        if any(k[:12] == x[:12] for x in seen if len(k) >= 12):
            continue
        seen.add(k)
        out.append(s)
    return "_".join(out)


def trunc(t, limit, en):
    if len(t) <= limit:
        return t
    if en:
        c = t[:limit]
        return (c[: c.rstrip().rfind(" ")] if " " in c else c).rstrip(" ,;—|-")
    return t[:limit].rstrip("，、,；;|-—· ")


def fit(core, en, brand=True):
    limit = EN_LIMIT if en else ZH_LIMIT
    suf = (f" | {BRAND_EN}" if en else f" - {SHORT_ZH}") if brand else ""
    if len(core) + len(suf) <= limit:
        return core + suf
    if len(core) <= limit:
        return core
    if en:
        return trunc(core, limit, True)
    segs = [x for x in core.split("_") if x]
    while len(segs) > 1:
        segs = segs[:-1]
        if len("_".join(segs)) <= limit:
            return "_".join(segs)
    tail = re.split(r"[，、,·（(—]", core)[0].strip()
    return (tail if len(tail) >= 8 else core)[:limit].rstrip("_，、,·（(— ")


def fields_of(t):
    def grab(rx, grp=1):
        m = rx.search(t)
        return un(m.group(grp)) if m else ""
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
    kw = re.search(r'<meta name="keywords" content="([^"]*)"', t)
    can = re.search(r'<link rel="canonical" href="([^"]+)"', t)
    img = re.search(r'<meta property="og:image" content="([^"]+)"', t)
    h1 = re.sub(r"<[^>]+>", "", H.unescape(h1.group(1))).strip() if h1 else ""
    return {"title": grab(T_RE), "desc": grab(D_RE, 2), "h1": h1,
            "canonical": can.group(1) if can else "", "image": img.group(1) if img else "",
            "primary": un(kw.group(1).split(",")[0]) if kw else h1}


def case_extra(t, en):
    cap = re.search(r"<span>([^<]*\b(?:kW|kVA|MW|MVA)\b)</span>", t)
    day = re.search(r"<span>(\d+)\s*(?:天交付|days?)</span>", t)
    if cap:
        return f" ({cap.group(1)})" if en else f"（{cap.group(1)}）"
    if day:
        return f" ({day.group(1)}-day delivery)" if en else f"（{day.group(1)} 天交付）"
    return ""


def desc_fix(d, en, extra=""):
    d = re.sub(r"\s+", " ", d or "").strip()
    if extra:
        d = (d + extra).strip()
    if d and len(d) < DESC_MIN:
        d = (d + (" Supplied by Nenghua with factory testing and commissioning support." if en
                  else "，由山东济南能华机电提供直流电源系统方案、出厂试验与现场调试支持")).strip()
    if d and len(d) < DESC_MIN:
        d += " Systems are built to project specifications with factory testing." if en else " 产品按项目参数定制，支持出厂试验与现场调试。"
    if len(d) > DESC_MAX:
        c = d[:DESC_MAX]
        for s in ("。", "；", "，", ". ", " "):
            i = c.rfind(s)
            if i >= DESC_MIN:
                return c[: i + len(s)].strip()
        return c.rstrip("，、,；; ")
    return d


def ld(o):
    return '<script type="application/ld+json">%s</script>\n' % json.dumps(o, ensure_ascii=False, separators=(",", ":"))


def main(root):
    root = Path(root).resolve()
    pages = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.html")
                   if ".github" not in p.relative_to(root).parts)
    texts = {r: (root / r).read_text(encoding="utf-8", errors="ignore") for r in pages}
    fields = {r: fields_of(texts[r]) for r in pages}
    st = Counter()
    has_feed = (root / "feed.xml").exists()

    # 1. 标题
    def cands(rel):
        f, en = fields[rel], is_en(rel)
        if rel in ("index.html", "en/index.html"):
            return [f["title"]]
        core, _ = split_brand(f["title"], en)
        if en and " — " in core:
            core = core.split(" — ")[0].strip()
        core = clean_core(core)
        is_case = re.search(r"^/(?:en/)?cases/[^/]+/[^/]+/$", url_path(rel)) is not None
        ex = case_extra(texts[rel], en) if is_case else ""
        code = re.search(r"\b(NH-[A-Z]{1,3}-\d{3,5})\b", texts[rel])
        code = code.group(1) if code else ""
        base = (f["h1"] or core) if is_case else core
        if is_case:
            out = [base + ex, f"{base}{ex} {code}".strip(), f"{base} {code}".strip(), base]
            return list(dict.fromkeys([x.strip() for x in out if x.strip()]))
        out = [core]
        pk = sq(f["primary"])
        if f["primary"] and f["primary"].lower() not in core.lower() and pk[:12] not in sq(core) \
                and not (en and len(re.findall(r"[\u4e00-\u9fff]", core)) >= 6):
            out.insert(0, f"{f['primary']}_{core}")
        return out

    new_t, used = {}, set()
    for rel in pages:
        f, en = fields[rel], is_en(rel)
        if not f["title"]:
            continue
        pick = ""
        for body in cands(rel):
            for c in (fit(body, en), fit(body, en, False)):
                if c and len(c) <= (EN_LIMIT if en else ZH_LIMIT) and c not in used:
                    pick = c
                    break
            if pick:
                break
        if not pick:
            for body in cands(rel):
                slug = rel.split("/")[-2]
                c = fit(body, en, False)
                c2 = f"{c} · {slug[-6:]}" if en else f"{c}·{slug[-4:]}"
                if len(c2) <= (EN_LIMIT if en else ZH_LIMIT) and c2 not in used:
                    pick = c2
                    break
        pick = pick or f["title"]
        if pick in used:
            pick = f["title"]
        used.add(pick)
        new_t[rel] = pick
        st["title_changed" if pick != f["title"] else "title_kept"] += 1

    # 2. description
    new_d = {r: desc_fix(fields[r]["desc"], is_en(r)) for r in pages if fields[r]["desc"]}
    groups = defaultdict(list)
    for r, d in new_d.items():
        groups[d].append(r)
    for d, rs in groups.items():
        if len(rs) > 1:
            st["dup_desc_groups"] += 1
            for r in sorted(rs)[1:]:
                ex = case_extra(texts[r], is_en(r)) or (" A separate delivery project in the same region with a different configuration." if is_en(r)
                                                        else " 该案例为同区域独立交付项目，配置与容量不同。")
                new_d[r] = desc_fix(fields[r]["desc"], is_en(r), ex)
                st["desc_deduped"] += 1

    # 3. 结构化数据 / RSS
    for rel in pages:
        t = texts[rel]
        if MARK in t:
            continue
        en, f = is_en(rel), fields[rel]
        changed = False
        if new_t.get(rel) and new_t[rel] != f["title"]:
            t = T_RE.sub(lambda m: "<title>%s</title>" % H.escape(new_t[rel], quote=False), t, count=1)
            for rx in (OGT_RE, TWT_RE):
                t = rx.sub(lambda m: m.group(1) + H.escape(new_t[rel], quote=False) + m.group(3), t, count=1)
            changed = True
        if new_d.get(rel) and new_d[rel] != f["desc"]:
            t = D_RE.sub(lambda m: m.group(1) + H.escape(new_d[rel], quote=False) + m.group(3), t, count=1)
            t = re.sub(r'(<meta property="og:description" content=")(.*?)(")',
                       lambda m: m.group(1) + H.escape(new_d[rel], quote=False) + m.group(3), t, count=1)
            changed = True
        segs = [x for x in url_path(rel).strip("/").split("/") if x]
        if segs[:1] == ["en"]:
            segs = segs[1:]
        sect, rest = (segs[0] if segs else ""), segs[1:]
        bits = []
        if sect == "products" and len(rest) >= 3 and not PROD_RE.search(t):
            code = re.search(r"\b(NH-[A-Z]{1,3}-\d{3,5})\b", t)
            cat = re.search(r'<a href="/(?:en/)?products/[^"]+/">([^<]+)</a>', t)
            o = {"@context": "https://schema.org", "@type": "Product",
                 "name": f["h1"] or f["title"], "category": cat.group(1).strip() if cat else "",
                 "brand": {"@type": "Brand", "name": BRAND_EN if en else SHORT_ZH},
                 "manufacturer": {"@type": "Organization", "name": BRAND_EN if en else BRAND_ZH,
                                  "url": "https://dc.nhpwr.com/" + ("en/" if en else "")},
                 "url": f["canonical"], "description": f["desc"][:300]}
            if code:
                o["sku"] = o["model"] = code.group(1)
            if f["image"]:
                o["image"] = f["image"]
            bits.append(ld(o))
            st["product_ld"] += 1
        if sect == "cases" and len(rest) >= 2 and not ART_RE.search(t):
            y = re.search(r"<span>((?:19|20)\d{2})</span>", t)
            o = {"@context": "https://schema.org", "@type": "Article", "headline": f["h1"] or f["title"],
                 "description": f["desc"][:300], "inLanguage": "en" if en else "zh-CN",
                 "author": {"@type": "Organization", "name": BRAND_EN if en else BRAND_ZH},
                 "publisher": {"@type": "Organization", "name": BRAND_EN if en else BRAND_ZH},
                 "mainEntityOfPage": {"@type": "WebPage", "@id": f["canonical"]}, "url": f["canonical"]}
            if y:
                o["datePublished"] = f"{y.group(1)}-01-01"
            if f["image"]:
                o["image"] = f["image"]
            bits.append(ld(o))
            st["case_article_ld"] += 1
        if has_feed and "application/rss" not in t:
            bits.append('<link rel="alternate" type="application/rss+xml" title="%s" href="/feed.xml">\n'
                        % ("Nenghua DC Power News" if en else "能华直流电源资讯"))
            st["rss_link"] += 1
        if bits:
            texts[rel] = t.replace("</head>", "".join(bits) + MARK + "\n</head>", 1)
            changed = True
        if changed:
            st["pages_changed"] += 1

    for rel, t in texts.items():
        p = root / rel
        if t != p.read_text(encoding="utf-8", errors="ignore"):
            p.write_text(t, encoding="utf-8")

    def block(mark, head, lis):
        return ('\n%s\n<section class="wrap" style="padding:8px 0 40px">\n  <h2>%s</h2>\n'
                '  <ul class="ticks" style="columns:2;column-gap:32px;line-height:1.9">%s</ul>\n</section>\n'
                % (mark, head, lis))

    def append(idx, mark, head, items):
        t = idx.read_text(encoding="utf-8", errors="ignore")
        if mark in t or not items:
            return 0
        lis = "".join('<li><a href="%s">%s</a></li>' % (u, H.escape(nm, quote=False)) for u, nm in items)
        t = t.replace("</main>", block(mark, head, lis) + "</main>", 1) if "</main>" in t \
            else t.replace("</body>", block(mark, head, lis) + "</body>", 1)
        idx.write_text(t, encoding="utf-8")
        return len(items)

    def title_of(u):
        p = root / (u + "index.html")
        if p.exists():
            m = re.search(r"<h1[^>]*>(.*?)</h1>", p.read_text(encoding="utf-8", errors="ignore"), re.S)
            if m:
                return re.sub(r"<[^>]+>", "", H.unescape(m.group(1))).strip()
        return u.rstrip("/").split("/")[-1].replace("-", " ")

    # 6a. 目录索引页列出下一级全部页面
    for idx in sorted(root.glob("**/index.html")):
        d = idx.parent
        if ".github" in d.relative_to(root).parts:
            continue
        kids = sorted(q for q in d.iterdir() if q.is_dir() and (q / "index.html").exists())
        if not kids or len(kids) > 200:
            continue
        exist = {h.rstrip("/") for h in re.findall(r'href="(/[^"#?]+)"', idx.read_text(encoding="utf-8", errors="ignore"))}
        items = []
        for q in kids:
            u = url_path(q.joinpath("index.html").relative_to(root).as_posix())
            if u.rstrip("/") not in exist:
                items.append((u, title_of(u)))
        st["child_links_added"] += append(idx, "<!--child-links-->",
                                           "More in this section" if is_en(idx.relative_to(root).as_posix()) else "本栏目更多内容",
                                           items)

    # 6b. 新闻列表页列出全部文章
    for base in ("news", "en/news"):
        idx = root / base / "index.html"
        if not idx.exists():
            continue
        exist = {h.rstrip("/") for h in re.findall(r'href="(/[^"#?]+)"', idx.read_text(encoding="utf-8", errors="ignore"))}
        items = [(u, title_of(u)) for u in sorted(url_path(q.relative_to(root).as_posix())
                                                  for q in root.glob(base + "/*/*/index.html"))
                 if u.rstrip("/") not in exist]
        st["news_links_added"] += append(idx, "<!--news-all-->", "All articles" if base.startswith("en/") else "全部技术文章", items)

    # 6c. 英文案例没有分类列表页，全部挂到 /en/cases/ 总目录
    idx = root / "en/cases/index.html"
    if idx.exists():
        exist = {h.rstrip("/") for h in re.findall(r'href="(/[^"#?]+)"', idx.read_text(encoding="utf-8", errors="ignore"))}
        items = [(u, title_of(u)) for u in sorted(url_path(q.relative_to(root).as_posix())
                                                  for q in root.glob("en/cases/*/*/index.html"))
                 if u.rstrip("/") not in exist]
        st["case_links_added"] += append(idx, "<!--all-cases-->", "All delivery cases by industry", items)

    # 7. 404
    f404 = root / "404.html"
    if not f404.exists():
        f404.write_text("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>页面不存在 - 能华机电</title>
<meta name="robots" content="noindex,follow">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/css/site.css">
</head>
<body class="light">
<main class="wrap" id="main" style="padding:96px 0;max-width:760px">
  <p class="mono dim">404</p>
  <h1>页面不存在或已迁移</h1>
  <p class="lede">你访问的地址没有对应内容。可以回到 <a href="/">首页</a>、查看 <a href="/products/">直流电源产品</a> 或 <a href="/cases/">应用案例</a>；也可以直接致电 0531-68684888。</p>
  <p><a class="btn" href="/">返回首页</a> <a class="btn sm" href="/contact/">联系我们</a></p>
</main>
</body>
</html>
""", encoding="utf-8")
        st["404"] = 1

    print("seo_fix: " + " ".join(f"{k}={v}" for k, v in sorted(st.items())))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
