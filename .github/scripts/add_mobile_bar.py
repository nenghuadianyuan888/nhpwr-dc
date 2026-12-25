# -*- coding: utf-8 -*-
"""发布前注入手机端底部操作条（电话 / 获取选型方案）。

侧边悬浮按钮在手机上容易遮挡正文与产品图，改用底部固定条；
CSS 里 .pdp-bar 默认隐藏，只在 ≤720px 显示。
"""
import os
import sys

ZH = ('<div class="pdp-bar" aria-label="快速联系">'
      '<a class="pb-call" href="tel:+8653168684888">电话咨询</a>'
      '<a class="pb-quote" href="/contact/">获取选型方案</a></div>')
EN = ('<div class="pdp-bar" aria-label="Quick contact">'
      '<a class="pb-call" href="tel:+8653168684888">Call us</a>'
      '<a class="pb-quote" href="/en/contact/">Get a sizing sheet</a></div>')


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    n = 0
    skipped = 0
    for dirpath, _dirs, files in os.walk(root):
        if ".git" in dirpath:
            continue
        for name in files:
            if not name.endswith(".html"):
                continue
            path = os.path.join(dirpath, name)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    html = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            if "pdp-bar" in html or "</body>" not in html:
                skipped += 1
                continue
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            bar = EN if rel.startswith("en/") else ZH
            html = html.replace("</body>", bar + "</body>", 1)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(html)
            n += 1
    print("injected mobile bar into %d pages (skipped %d)" % (n, skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
