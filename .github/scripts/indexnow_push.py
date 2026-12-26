#!/usr/bin/env python3
"""向 IndexNow 各端点推送 URL，结果写入 indexnow-report.txt。

用法：
  python3 indexnow_push.py                 # 从线上两个 sitemap 收集全站 URL 推送
  python3 indexnow_push.py --from x.json   # 只推送 x.json 里 {"urls": [...]} 的 URL（每日增量）
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request

HOST = "dc.nhpwr.com"
KEY = "aa2c6b7dcb465763ef8ba8d425665d5d"
KEY_LOCATION = "https://%s/indexnow-key.txt" % HOST
SITEMAPS = ["https://%s/sitemap.xml" % HOST, "https://%s/sitemap-en.xml" % HOST]
ENDPOINTS = ["www.bing.com", "api.indexnow.org", "yandex.com", "searchadvisor.naver.com"]
BATCH = 1000


def fetch(url, retries=5):
    for _ in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode("utf-8", "ignore")
        except Exception as exc:  # noqa: BLE001
            print("fetch retry %s: %s" % (url, exc))
            time.sleep(8)
    return ""


def collect_urls():
    urls = set()
    for sm in SITEMAPS:
        urls.update(re.findall(r"<loc>([^<]+)</loc>", fetch(sm)))
    return sorted(urls)


def load_from(path):
    with open(path, encoding="utf-8") as fp:
        data = json.load(fp)
    return sorted(set(data.get("urls") or []))


def push(host, batch):
    payload = {
        "host": HOST,
        "key": KEY,
        "keyLocation": KEY_LOCATION,
        "urlList": batch,
    }
    req = urllib.request.Request(
        "https://%s/indexnow" % host,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return str(resp.status)
    except urllib.error.HTTPError as exc:
        return "%d %s" % (exc.code, exc.read()[:160].decode("utf-8", "ignore"))
    except Exception as exc:  # noqa: BLE001
        return "ERR %s" % exc


def main(argv):
    src = None
    if "--from" in argv:
        src = argv[argv.index("--from") + 1]
    urls = load_from(src) if src else collect_urls()
    print("urls: %d%s" % (len(urls), " (from %s)" % src if src else ""))
    report = ["urls_total: %d" % len(urls), "keycheck: %s" % fetch(KEY_LOCATION)[:40]]
    if not urls:
        print("nothing to push")
        return 0
    for host in ENDPOINTS:
        codes = []
        for i in range(0, len(urls), BATCH):
            codes.append(push(host, urls[i:i + BATCH]))
            time.sleep(3)
        report.append("%s: %s" % (host, " | ".join(codes)))
        print(host, codes, flush=True)
    with open("indexnow-report.txt", "w", encoding="utf-8") as fp:
        fp.write("\n".join(report) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
