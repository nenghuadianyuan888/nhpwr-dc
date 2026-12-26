#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 CI 的 source 检出里为 build.py 打上「每日增量文章」补丁（幂等，锚点缺失即失败退出）。

补丁内容：
1. 引入 sitegen.daily
2. articles = 每日文章 + 标题表 2000 篇 + 原有生成文章
3. 每日文章复用 user_article_page 渲染
4. 每日文章的 datePublished 用其排期日期
5. feed.xml 中每日文章同样用 user_article_page 取摘要
6. indexnow-key.txt 固定为常量键（原逻辑按日期轮换，会让密钥文件隔天变 404）
7. 构建结束写 new_urls.json，供部署后只推送当天新增 URL
"""
import sys

KEY = "aa2c6b7dcb465763ef8ba8d425665d5d"

EDITS = [
    # 1) import
    ('import sitegen.userarts as UA\n',
     'import sitegen.userarts as UA\nimport sitegen.daily as DA\n'),
    # 2) 文章合并
    ('    user_arts = UA.build_user_articles()\n    articles = user_arts + articles_gen\n',
     '    user_arts = UA.build_user_articles()\n'
     '    daily_arts, daily_new_urls = DA.build_daily_articles()\n'
     '    articles = daily_arts + user_arts + articles_gen\n'),
    # 3) 正文渲染
    ('            body = UA.user_article_page(a, products) if a.get("src") == "user" else G.article_page(a, products, seed="zh")\n',
     '            body = UA.user_article_page(a, products) if a.get("src") in ("user", "daily") else G.article_page(a, products, seed="zh")\n'),
    # 4) 发布日期
    ('"datePublished": TODAY.isoformat() if a.get("src") == "user" else "2026-%02d-%02d" % ((a["id"] % 12) + 1, (a["id"] % 27) + 1),',
     '"datePublished": (a.get("pubdate") or TODAY.isoformat()) if a.get("src") == "daily" else (TODAY.isoformat() if a.get("src") == "user" else "2026-%02d-%02d" % ((a["id"] % 12) + 1, (a["id"] % 27) + 1)),'),
    # 5) feed 摘要
    ('                        G.article_page(a, products)["lead"]))',
     '                        (UA.user_article_page(a, products)["lead"] if a.get("src") in ("user", "daily") else G.article_page(a, products)["lead"])))'),
    # 6) 固定 IndexNow 密钥
    ('    key = hashlib.md5((URL + TODAY.isoformat()).encode()).hexdigest()\n'
     '    open(os.path.join(DIST, "indexnow-key.txt"), "w").write(key)',
     '    open(os.path.join(DIST, "indexnow-key.txt"), "w").write("%s")' % KEY),
    # 7) 当天新增 URL
    ('    json.dump({"zh": urls_zh, "en": urls_en}, open(os.path.join(ROOT, "urls.json"), "w"))',
     '    json.dump({"zh": urls_zh, "en": urls_en}, open(os.path.join(ROOT, "urls.json"), "w"))\n'
     '    json.dump({"date": TODAY.isoformat(), "urls": [URL + u for u in daily_new_urls]},\n'
     '              open(os.path.join(ROOT, "new_urls.json"), "w"), ensure_ascii=False, indent=1)\n'
     '    print("daily new urls: %d" % len(daily_new_urls))'),
]


def main(path="build.py"):
    with open(path, encoding="utf-8") as fp:
        src = fp.read()
    if "import sitegen.daily as DA" in src and "daily_new_urls" in src:
        print("already patched")
        return 0
    for old, new in EDITS:
        if old not in src:
            print("ANCHOR NOT FOUND:\n%s" % old[:120], file=sys.stderr)
            return 2
        src = src.replace(old, new, 1)
    with open(path, "w", encoding="utf-8") as fp:
        fp.write(src)
    print("patched %s: %d edits" % (path, len(EDITS)))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
