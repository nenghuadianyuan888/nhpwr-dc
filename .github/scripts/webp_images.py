import os
import sys

from PIL import Image

MIN_BYTES = 12 * 1024
SKIP = ("qr",)           # 二维码不转：宁可多 30 KB，也不能让扫码失败
QUALITY = 85
METHOD = 6


def convert(png):
    webp = png[:-4] + ".webp"
    if os.path.exists(webp) and os.path.getmtime(webp) >= os.path.getmtime(png):
        return os.path.getsize(png), os.path.getsize(webp), False
    with Image.open(png) as im:
        im.load()
        has_alpha = im.mode in ("RGBA", "LA") or (
            im.mode == "P" and "transparency" in im.info
        )
        if has_alpha:
            im = im.convert("RGBA")
            im.save(
                webp,
                "WEBP",
                quality=QUALITY,
                method=METHOD,
                alpha_quality=100,
                exact=False,
            )
        else:
            im = im.convert("RGB")
            im.save(webp, "WEBP", quality=QUALITY, method=METHOD)
    a, b = os.path.getsize(png), os.path.getsize(webp)
    if b >= a:  # 极少数图 webp 反而更大，撤回
        os.remove(webp)
        return a, a, False
    return a, b, True


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    base = os.path.join(root, "assets", "img")
    if not os.path.isdir(base):
        print("no img dir:", base)
        return 1
    tot_a = tot_b = n = 0
    for dirpath, _dirs, files in os.walk(base):
        for f in sorted(files):
            if not f.lower().endswith(".png"):
                continue
            p = os.path.join(dirpath, f)
            if os.path.getsize(p) < MIN_BYTES or any(k in f.lower() for k in SKIP):
                continue
            try:
                a, b, ok = convert(p)
            except Exception as exc:  # noqa: BLE001
                print("skip", p, exc)
                continue
            tot_a += a
            tot_b += b
            n += 1 if ok else 0
    if tot_a:
        print(
            "webp: %d image(s) -> %.1f MB => %.1f MB (-%.0f%%)"
            % (n, tot_a / 1048576, tot_b / 1048576, 100 * (1 - tot_b / tot_a))
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
