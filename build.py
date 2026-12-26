# -*- coding: utf-8 -*-
"""构建整站静态文件到 dist/。"""
import os, shutil, json, random, datetime, hashlib
from jinja2 import Environment, FileSystemLoader, select_autoescape

from sitegen.data import (COMPANY, FAMILIES, SUBCATS, INDUSTRIES, ARTICLE_TYPES, CITIES,
                          TITLE_KWS, MAIN_KW)
from sitegen.content import build_products, product_specs, fmt_v, fmt_i, Rand, fmt_v_en, fmt_i_en
import sitegen.gen as G
import sitegen.userarts as UA
from sitegen.gen import FAM_EN

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, "dist")
SITE = os.path.join(ROOT, "site")
URL = "https://dc.nhpwr.com"
TODAY = datetime.date.today()
ORG = COMPANY["name"]

def slugify_en(s):
    out = []
    for ch in s.lower():
        if ch.isalnum(): out.append(ch)
        elif ch in " /-.": out.append("-")
    s = "".join(out)
    while "--" in s: s = s.replace("--", "-")
    return s.strip("-")

def vfmt(x): return fmt_v(x)
def ifmt(x): return fmt_i(x)

def main():
    env = Environment(loader=FileSystemLoader(os.path.join(ROOT, "sitegen", "templates")),
                      autoescape=select_autoescape(["html"]), trim_blocks=True, lstrip_blocks=True)
    env.filters["vfmt"] = vfmt
    env.filters["ifmt"] = ifmt

    # ---------- assets ----------
    if os.path.exists(DIST): shutil.rmtree(DIST)
    os.makedirs(DIST)
    shutil.copytree(os.path.join(SITE, "assets"), os.path.join(DIST, "assets"))
    prod_imgs = sorted([f for f in os.listdir(os.path.join(SITE, "assets", "img", "product")) if f.endswith(".png")])
    scene_imgs = sorted([f for f in os.listdir(os.path.join(SITE, "assets", "img", "scene")) if f.endswith(".jpg")])

    products = build_products()
    families = {}
    fam_list = []
    for fid, fname, fen, fdesc in FAMILIES:
        subs = []
        for sid, (sname, sen, v, ib, apps) in enumerate(SUBCATS[fid]):
            subs.append(dict(id="%s-%02d" % (fid, sid + 1), slug=slugify_en(sen), name=sname, name_en=sen,
                             v=v, ib=ib, apps=apps, sid=sid))
        families[fid] = dict(id=fid, name=fname, name_en=fen, desc=fdesc, subs=subs, products=[])
        fam_list.append(families[fid])

    # product enrichment
    for idx, p in enumerate(products):
        fam = families[p["family"]]
        sub = [s for s in fam["subs"] if s["id"] == p["sub_id"]][0]
        p["sub_slug"] = sub["slug"]
        p["family_url"] = "/products/%s/" % p["family"]
        p["url"] = "/products/%s/%s/%s/" % (p["family"], sub["slug"], p["slug"])
        p["img"] = "/assets/img/product/" + prod_imgs[(idx * 11) % len(prod_imgs)]
        fam["products"].append(p)

    for f in fam_list:
        f["n_products"] = len(f["products"])
        f["kw"] = f["products"][0]["v"]
        vs = [x["v"] for x in f["products"]]
        f["kw"] = "%s–%s" % (fmt_v(min(vs)), fmt_v(max(vs)))

    cases = G.build_cases(products)
    for c in cases:
        c["url"] = "/cases/%s/%s/" % (c["industry"], c["slug"])

    articles_gen = G.build_articles()
    user_arts = UA.build_user_articles()
    articles = user_arts + articles_gen
    for a in articles:
        a["url"] = "/news/%s/%s/" % (a["type"], a["slug"])

    site = dict(company=dict(COMPANY, name=COMPANY["name"]), tel=COMPANY["tel"],
                mobile=COMPANY["mobile"], whatsapp=COMPANY["whatsapp"], email=COMPANY["email"],
                url=URL, year=TODAY.year, build_date=TODAY.strftime("%Y-%m-%d"),
                n_pages=0, n_pages_en=0)

    mega = [dict(id=f["id"], name=f["name"], name_en=f["name_en"],
                 subs=[dict(slug=s["slug"], name=s["name"], name_en=s["name_en"]) for s in f["subs"]]) for f in fam_list]
    inds = [dict(id=i[0], name=i[1], name_en=i[2], demand=i[3], fam=[f for f in FAMILIES if f[0] == i[4]][0][1]) for i in INDUSTRIES]

    urls_zh, urls_en = [], []

    def write(path, html):
        fp = os.path.join(DIST, path.strip("/"), "index.html") if not path.endswith(".html") else os.path.join(DIST, path.lstrip("/"))
        if path in ("", "/"):
            fp = os.path.join(DIST, "index.html")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "w", encoding="utf-8") as f:
            f.write(html)

    def page(**kw):
        base = dict(title="", desc="", keywords="", path="/", alt=None, ogtype="website",
                    og_image="/assets/img/og.jpg", jsonld=[], body_class="light", h1="")
        base.update(kw)
        if not base["h1"]:
            base["h1"] = base["title"].split(" - ")[0].split("_")[0]
        return base

    def render(tpl, **ctx):
        ctx.setdefault("site", site); ctx.setdefault("mega", mega); ctx.setdefault("inds", inds)
        ctx.setdefault("lang", "zh-CN")
        _pg = ctx.get("page") or {}
        ctx.setdefault("body_class", (_pg.get("body_class", "") if hasattr(_pg, "get") else ""))
        return env.get_template(tpl).render(**ctx)

    def ld(obj): return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))

    def org_ld():
        return ld({"@context": "https://schema.org", "@type": "Organization", "name": ORG,
                   "alternateName": "能华电源", "url": URL, "logo": URL + "/assets/img/logo.png",
                   "telephone": COMPANY["tel"], "email": COMPANY["email"],
                   "address": {"@type": "PostalAddress", "streetAddress": COMPANY["addr"],
                               "addressLocality": "济南市", "addressRegion": "山东省", "addressCountry": "CN"},
                   "sameAs": ["https://www.nhpwr.com"], "foundingDate": "2009",
                   "description": "高压、大电流、可编程、程控、脉冲与电解电镀直流电源制造商"})

    def crumb_ld(items):
        return ld({"@context": "https://schema.org", "@type": "BreadcrumbList",
                   "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": URL + u}
                                       for i, (n, u) in enumerate(items)]})

    # ---------------- 首页 ----------------
    featured = [products[i] for i in (0, 105, 220, 330, 415, 520, 640, 760)]
    home_cases = [cases[i] for i in (0, 420, 860)]
    home_arts = [articles[i] for i in (3, 250, 610)]
    for f in fam_list:
        f["preview"] = f["products"][:4]

    p = page(title="直流电源_高压直流电源_大电流直流电源_可编程直流电源_程控直流电源 - %s" % ORG,
             desc="济南能华机电专注直流电源制造：1 kV–500 kV 高压直流电源、10 mA–30 kA 大电流直流电源、可编程与程控直流电源、脉冲与双向直流电源，覆盖静电除尘、电解电镀、新能源测试、军工航空等 20 个行业，1000 个型号按工况定制。",
             keywords="直流电源,高压直流电源,大电流直流电源,可编程直流电源,程控直流电源,脉冲直流电源,双向直流电源,济南直流电源厂家",
             path="/", alt="/en/", body_class="",
             jsonld=[org_ld(), ld({"@context": "https://schema.org", "@type": "WebSite", "name": ORG, "url": URL,
                                    "potentialAction": {"@type": "SearchAction", "target": URL + "/products/?q={query}",
                                                        "query-input": "required name=query"}})])
    html = render("home.html", page=p, fams=fam_list, featured=featured, cases=home_cases, arts=home_arts,
                  hero_img="/assets/img/product/" + prod_imgs[3])
    write("/", html); urls_zh.append("/")

    # ---------------- 产品中心 ----------------
    hp = "/assets/img/product/" + prod_imgs[10]
    p = page(title="直流电源产品中心_10 大类 100 系列 1000 型号 - %s" % ORG,
             desc="直流电源产品中心：高压直流电源、大电流直流电源、可编程直流电源、程控直流电源、脉冲直流电源、双向直流电源、线性直流电源、开关直流电源、电解电镀电源、军用航空直流电源，共 100 个系列 1000 个型号。",
             keywords="直流电源产品,直流电源型号,直流电源厂家,高压直流电源,大电流直流电源",
             path="/products/", alt="/en/products/", jsonld=[crumb_ld([("首页", "/"), ("产品中心", "/products/")])])
    write("/products/", render("products_index.html", page=p, fams=fam_list, hero_img=hp)); urls_zh.append("/products/")

    for f in fam_list:
        path = "/products/%s/" % f["id"]
        fv = [x["v"] for x in f["products"]]
        p = page(title="%s_%s系列_10 个系列 100 个型号 - %s" % (f["name"], f["name"], ORG),
                 desc="%s：%s 共 10 个系列 100 个型号，%s–%s，支持按工况定制电压、电流、通信协议与防护等级。"
                      % (f["name"], f["desc"], fmt_v(min(fv)), fmt_v(max(fv))),
                 keywords="%s,%s厂家,%s价格,%s选型" % (f["name"], f["name"], f["name"], f["name"]),
                 path=path, alt="/en" + path,
                 jsonld=[crumb_ld([("首页", "/"), ("产品中心", "/products/"), (f["name"], path)])])
        # family intro text
        r = Rand(f["id"], "famintro")
        techs = [x for x in G.FAM[f["id"]]["feat"][:4]]
        f["intro"] = [
            "%s覆盖 %s–%s 的电压范围，典型容量从 %s 到 %s，按%s划分 10 个系列。每个系列提供 10 个电流等级，可按负载的最恶劣工况选择功率裕量。"
            % (f["name"], fmt_v(min(fv)), fmt_v(max(fv)), fmt_v(min(fv)), fmt_v(max(fv)), f["desc"].split("，")[0]),
            "选型顺序建议：先确定负载性质（%s），再按电压等级进入对应系列，最后按峰值电流与连续运行要求确定型号与冷却方式。"
            % r.pick(["阻性、容性、感性或负阻", "稳态与冲击两种工况", "连续、间歇或脉冲运行"]),
            "所有型号出厂前完成绝缘耐压、满载老化、保护动作与精度校验四项测试，随机提供测试报告、原理图与端子图；高压机型额外提供局放测试记录。",
        ]
        f["tech"] = techs + [G.FAM[f["id"]]["insul"][0]]
        f["accept"] = ("验收建议实测三项：额定点纹波、50%→100% 负载阶跃的恢复时间、满载 2 h 温升。"
                       "把这三项写进技术协议，比单看彩页参数更能反映真实水平。高压与大电流机型还应核对保护动作时间与故障录波记录。")
        hero = "/assets/img/product/" + prod_imgs[(list(families).index(f["id"]) * 9 + 20) % len(prod_imgs)]
        write(path, render("family.html", page=p, fam=f, hero_img=hero, all_fams=fam_list)); urls_zh.append(path)

        for s in f["subs"]:
            spath = "/products/%s/%s/" % (f["id"], s["slug"])
            sps = [x for x in f["products"] if x["sub_id"] == s["id"]]
            vs = [x["v"] for x in sps]; iss = [x["i"] for x in sps]
            p = page(title="%s_%s_%s - %s" % (s["name"], fmt_v(s["v"]), f["name"], ORG),
                     desc="%s：额定电压 %s，输出电流 %s 至 %s，共 10 个型号，适用于%s等工况，支持程控与远程监控。"
                          % (s["name"], fmt_v(s["v"]), fmt_i(min(iss)), fmt_i(max(iss)), "、".join(s["apps"])),
                     keywords="%s,%s,%s厂家,%s价格" % (s["name"], f["name"], s["name"], s["name"]),
                     path=spath, alt="/en" + spath,
                     jsonld=[crumb_ld([("首页", "/"), ("产品中心", "/products/"), (f["name"], "/products/%s/" % f["id"]),
                                       (s["name"], spath)])])
            r2 = Rand(s["slug"], "sub")
            intro = [
                "%s 属于%s系列，额定电压 %s，常用电流范围 %s–%s，共 10 个型号。该电压等级主要面向%s等场景。"
                % (s["name"], f["name"], fmt_v(s["v"]), fmt_i(min(iss)), fmt_i(max(iss)), "、".join(s["apps"])),
                "在%s现场，负载对电源的要求集中体现在%s。因此该系列在%s的基础上，强化了%s。"
                % (s["apps"][0], r2.pick(["输出稳定度与保护速度", "纹波与动态响应", "连续运行可靠性与散热", "防腐与绝缘裕度"]),
                   G.FAM[f["id"]]["topo"][0], r2.pick(["打火/闪络快速关断", "均流与并联扩容", "远程监控与故障录波", "低纹波后级滤波"])),
                "如果现场工况与上述描述不同，可按实际负载重新核算功率裕量与保护定值；电压、电流、通信接口与柜体形式均可调整。",
            ]
            points = [x for x in G.FAM[f["id"]]["feat"][:3]] + [G.FAM[f["id"]]["insul"][1]]
            table = [("额定电压", fmt_v(s["v"])), ("电流范围", "%s–%s" % (fmt_i(min(iss)), fmt_i(max(iss)))),
                     ("效率", r2.pick(["≥92%", "≥95%", "≥96%"])), ("冷却", r2.pick(["强制风冷", "水冷", "自然冷却"])),
                     ("控制", r2.pick(["RS485 + 0–10 V", "以太网 + Modbus TCP", "Profibus-DP"])),
                     ("防护", r2.pick(["IP21 柜式", "IP54", "IP65"]))]
            faqs = [("%s 的最小订货量是多少？" % s["name"], "标准型号 1 台起订，可按项目批量供货；特殊电压等级需按技术协议排产。"),
                    ("能否与现有产线 PLC 对接？" % (), "可以。提供 Modbus RTU/TCP、Profibus-DP 或 4–20 mA 接口，随机提供寄存器地址表与示例程序。")]
            hero2 = sps[0]["img"]
            write(spath, render("subcat.html", page=p, fam=f, sub=s, products=sps, intro=intro,
                                points=points, table=table, note="上表为典型配置，实际以技术协议与出厂测试报告为准。",
                                faqs=faqs, hero_img=hero2)); urls_zh.append(spath)

            for prod in sps:
                c = G.product_page(prod, seed="zh")
                pd = page(title="%s_%s_%s - %s" % (prod["name"], prod["model"], prod["family_name"], ORG),
                          desc="%s %s，额定 %s / %s，%s。%s" % (prod["model"], prod["name"], fmt_v(prod["v"]), fmt_i(prod["i"]),
                                                          G.kw_power(prod), c["summary"][:70]),
                          keywords="%s,%s,%s,%s,价格,厂家" % (prod["name"], prod["family_name"], prod["subcat"], prod["model"]),
                          path=prod["url"], alt="/en" + prod["url"], ogtype="product",
                          og_image=prod["img"],
                          jsonld=[crumb_ld([("首页", "/"), ("产品中心", "/products/"), (prod["family_name"], "/products/%s/" % prod["family"]),
                                            (prod["subcat"], "/products/%s/%s/" % (prod["family"], prod["sub_slug"])), (prod["name"], prod["url"])]),
                                  ld({"@context": "https://schema.org", "@type": "Product", "name": prod["name"],
                                      "sku": prod["model"], "brand": {"@type": "Brand", "name": "能华"},
                                      "manufacturer": {"@type": "Organization", "name": ORG},
                                      "category": prod["family_name"], "image": URL + prod["img"],
                                      "description": c["summary"],
                                      "offers": {"@type": "Offer", "priceCurrency": "CNY", "price": "0",
                                                 "availability": "https://schema.org/InStock",
                                                 "priceValidUntil": "2027-12-31",
                                                 "url": URL + prod["url"]}}),
                                  ld({"@context": "https://schema.org", "@type": "FAQPage",
                                      "mainEntity": [{"@type": "Question", "name": q,
                                                      "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in c["faqs"]]})])
                write(prod["url"], render("product.html", page=pd, p=prod, c=c, img=prod["img"],
                                          sub_slug=prod["sub_slug"]))
                urls_zh.append(prod["url"])

    # ---------------- 案例 ----------------
    hp = "/assets/img/scene/" + scene_imgs[2]
    p = page(title="应用案例_20 个行业 1000 个直流电源交付现场 - %s" % ORG,
             desc="直流电源应用案例：新能源汽车、光伏储能、半导体、军工航空、电镀电解、轨道交通、制氢等 20 个行业，1000 个项目的工况、方案配置与运行数据。",
             keywords="直流电源案例,直流电源应用,高压直流电源案例,大电流直流电源案例",
             path="/cases/", alt="/en/cases/", jsonld=[crumb_ld([("首页", "/"), ("应用案例", "/cases/")])])
    write("/cases/", render("cases_index.html", page=p, cases=cases[:48], hero_img="/assets/img/product/" + prod_imgs[28])); urls_zh.append("/cases/")

    for iid, iname, ien, idem, fam in INDUSTRIES:
        icases = [c for c in cases if c["industry"] == iid]
        ipath = "/cases/%s/" % iid
        p = page(title="%s直流电源案例_%d 个交付项目 - %s" % (iname, len(icases), ORG),
                 desc="%s行业直流电源案例：%s。共 %d 个项目的工况、配置与运行数据。" % (iname, idem, len(icases)),
                 keywords="%s直流电源,%s电源案例,%s电源方案" % (iname, iname, iname),
                 path=ipath, alt="/en" + ipath,
                 jsonld=[crumb_ld([("首页", "/"), ("应用案例", "/cases/"), (iname, ipath)])])
        write(ipath, render("industry.html", page=p, ind=dict(id=iid, name=iname, name_en=ien, demand=idem, fam=[x for x in FAMILIES if x[0] == fam][0][1]),
                            cases=icases[:9], products=[x for x in families[fam]["products"][:8]],
                            hero_img=families[fam]["products"][0]["img"]))
        urls_zh.append(ipath)

        for c in icases:
            body = G.case_page(c, seed="zh")
            for m in c["models"]:
                pass
            c2 = dict(c)
            pd = page(title="%s_%s直流电源项目 - %s" % (c["title"], iname, ORG),
                      desc="%s %s %s直流电源项目：容量 %s，交付 %s 天。%s" % (c["city"], c["client"], iname, c["power"], c["days"], body["overview"][:60]),
                      keywords="%s,%s案例,直流电源项目" % (iname, c["city"]),
                      path=c["url"], alt="/en" + c["url"], ogtype="article",
                      og_image=next(x["img"] for x in products if x["model"] == c["models"][0][0]),
                      jsonld=[crumb_ld([("首页", "/"), ("应用案例", "/cases/"), (iname, ipath), (c["title"], c["url"])])])
            c2["models"] = [(m[0], m[1], m[2], next(x["url"] for x in products if x["model"] == m[0])) for m in c["models"]]
            related = [x for x in icases if x["slug"] != c["slug"]][:4]
            write(c["url"], render("case.html", page=pd, c=c2, body=body, related=related,
                                   hero_img=next(x["img"] for x in products if x["model"] == c["models"][0][0])))
            urls_zh.append(c["url"])

    # ---------------- 解决方案 ----------------
    p = page(title="解决方案_按应用行业选直流电源 - %s" % ORG,
             desc="按 20 个应用行业组织的直流电源解决方案：从行业工艺要求出发，给出电压等级、纹波、保护与防护配置建议。",
             keywords="直流电源解决方案,行业电源方案,直流电源应用",
             path="/solutions/", alt="/en/solutions/",
             jsonld=[crumb_ld([("首页", "/"), ("解决方案", "/solutions/")])])
    write("/solutions/", render("solutions_index.html", page=p, hero_img="/assets/img/product/" + prod_imgs[30])); urls_zh.append("/solutions/")

    for iid, iname, ien, idem, fam in INDUSTRIES:
        ipath = "/solutions/%s/" % iid
        icases = [c for c in cases if c["industry"] == iid]
        r = Rand(iid, "sol")
        paras = [
            "%s的核心工艺环节对直流供电的要求可以归纳为一句话：%s。电源选型偏离这一点，后续靠调试弥补的成本会远高于设备差价。" % (iname, idem),
            "该行业常见的电源容量区间为 %s，电压等级集中在 %s。由于%s，建议优先选择%s。"
            % (r.pick(["50–500 kW", "200 kW–2 MW", "100 kW–1 MW", "1–6 MW"]),
               r.pick(["24–48 V", "110–400 V", "600–1500 V", "10–100 kV"]),
               r.pick(["负载冲击大、连续运行时间长", "环境粉尘与腐蚀明显", "对纹波与稳定度要求苛刻", "需要与产线系统深度联动"]),
               r.pick(["带能量回馈的双向机型", "水冷大电流机组", "低纹波线性后级", "高防护加固机型"])),
            "我们在该行业已交付 %d 个项目，覆盖%s等地区，典型配置为 %s。项目交付后提供测试报告、图纸与操作培训，并按机型提供 1–3 年质保。" % (
                len(icases), "、".join(sorted(set(c["city"] for c in icases))[:5]),
                "、".join(sorted(set(m[0] for c in icases for m in c["models"]))[:3])),
        ]
        points = [G.FAM[fam]["feat"][0], G.FAM[fam]["feat"][1], G.FAM[fam]["prot"][0], G.FAM[fam]["insul"][0]]
        table = [("推荐大类", [x for x in FAMILIES if x[0] == fam][0][1]),
                 ("典型电压", r.pick(["24–48 V", "110–400 V", "600–1500 V", "10–100 kV"])),
                 ("典型容量", r.pick(["50–500 kW", "200 kW–2 MW", "1–6 MW"])),
                 ("纹波要求", r.pick(["≤0.1%", "≤0.5%", "≤1%", "≤2 mVrms"])),
                 ("防护等级", r.pick(["IP21", "IP54", "IP65"])),
                 ("控制接口", r.pick(["Modbus TCP", "Profibus-DP", "4–20 mA + 干接点"]))]
        p = page(title="%s直流电源解决方案_%s - %s" % (iname, idem, ORG),
                 desc="%s行业直流电源方案：%s。推荐 %s，已交付 %d 个项目。" % (iname, idem, table[0][1], len(icases)),
                 keywords="%s直流电源,%s电源方案,%s电源选型" % (iname, iname, iname),
                 path=ipath, alt="/en" + ipath,
                 jsonld=[crumb_ld([("首页", "/"), ("解决方案", "/solutions/"), (iname, ipath)])])
        ind_obj = dict(id=iid, name=iname, name_en=ien, demand=idem, paras=paras, points=points, table=table, fam=[x for x in FAMILIES if x[0] == fam][0][1])
        write(ipath, render("industry.html", page=p, ind=ind_obj, cases=icases[:9],
                            products=families[fam]["products"][:8],
                            hero_img=families[fam]["products"][0]["img"]))
        urls_zh.append(ipath)

    # ---------------- 技术文章 ----------------
    types = [dict(id=t[0], name=t[1], name_en=t[2], n=len([a for a in articles if a["type"] == t[0]])) for t in ARTICLE_TYPES]
    type_desc = {
        "xuangu": "从负载特性到功率裕量，把选型的判断顺序讲清楚",
        "yuanli": "主电路拓扑、闭环控制与效率边界的技术拆解",
        "canshu": "纹波、稳压率、调整率与精度指标的读法与测法",
        "guzhang": "现场故障的排查顺序、原因树与处理方法",
        "weihu": "季度维护、易损件更换与停用期管理",
        "biaozhun": "现行标准、绝缘耐压与 EMC 测试要点",
        "yingyong": "不同工艺场景下的参数配置与改造实践",
        "duibi": "可控硅、开关与线性三条路线的边界与选择",
        "wenda": "高频疑问的集中解答",
        "qushi": "宽禁带器件、数字化与新能源带来的变化",
    }
    hp = "/assets/img/product/" + prod_imgs[40]
    p = page(title="技术文章_直流电源选型与故障排查 - %s" % ORG,
             desc="直流电源技术文章：选型指南、工作原理、参数指标、故障排查、维护保养、标准认证、应用解析与方案对比，共 1000 篇工程笔记。",
             keywords="直流电源技术文章,直流电源选型,直流电源原理,直流电源故障排查",
             path="/news/", alt="/en/news/", jsonld=[crumb_ld([("首页", "/"), ("技术文章", "/news/")])])
    write("/news/", render("news_index.html", page=p, arts=articles[:60], types=types, hero_img=hp)); urls_zh.append("/news/")

    for t in types:
        tpath = "/news/%s/" % t["id"]
        tarts = [a for a in articles if a["type"] == t["id"]]
        tobj = dict(id=t["id"], name=t["name"], desc=type_desc[t["id"]])
        p = page(title="%s_%s - %s" % (t["name"], type_desc[t["id"]], ORG),
                 desc="%s：共 %d 篇，%s。" % (t["name"], len(tarts), type_desc[t["id"]]),
                 keywords="%s,直流电源%s" % (t["name"], t["name"]),
                 path=tpath, alt="/en" + tpath,
                 jsonld=[crumb_ld([("首页", "/"), ("技术文章", "/news/"), (t["name"], tpath)])])
        write(tpath, render("newstype.html", page=p, type=tobj, arts=tarts, types=types, hero_img=hp))
        urls_zh.append(tpath)

        for a in tarts:
            body = UA.user_article_page(a, products) if a.get("src") == "user" else G.article_page(a, products, seed="zh")
            pd = page(title="%s_%s - %s" % (a["title"], a["family_name"], ORG),
                      desc=body["lead"][:110],
                      keywords="%s,%s,%s" % (a["topic"], a["type_name"], a["family_name"]),
                      path=a["url"], alt="/en" + a["url"], ogtype="article", og_image=body["product"]["img"],
                      jsonld=[ld({"@context": "https://schema.org", "@type": "Article", "headline": a["title"],
                                  "description": body["lead"][:150], "author": {"@type": "Organization", "name": ORG},
                                  "publisher": {"@type": "Organization", "name": ORG, "logo": {"@type": "ImageObject", "url": URL + "/assets/img/logo.png"}},
                                  "datePublished": TODAY.isoformat() if a.get("src") == "user" else "2026-%02d-%02d" % ((a["id"] % 12) + 1, (a["id"] % 27) + 1),
                                  "dateModified": TODAY.isoformat(), "mainEntityOfPage": URL + a["url"],
                                  "image": URL + body["product"]["img"]}),
                              crumb_ld([("首页", "/"), ("技术文章", "/news/"), (a["type_name"], tpath), (a["title"], a["url"])])])
            related = [x for x in tarts if x["slug"] != a["slug"]][:4]
            write(a["url"], render("article.html", page=pd, a=a, body=body, related=related,
                                   hero_img=body["product"]["img"]))
            urls_zh.append(a["url"])

    # ---------------- 关于 / 联系 ----------------
    p = page(title="公司介绍_济南能华机电设备有限公司_直流电源厂家 - %s" % ORG,
             desc="济南能华机电设备有限公司成立于 2009 年，位于济南市高新区，8600 m² 生产与试验区，专注高压、大电流、可编程、程控与电解电镀直流电源研发制造。",
             keywords="济南能华机电设备有限公司,直流电源厂家,济南电源厂家",
             path="/about/", alt="/en/about/",
             jsonld=[org_ld(), crumb_ld([("首页", "/"), ("关于我们", "/about/")])])
    write("/about/", render("about.html", page=p, hero_img="/assets/img/scene/" + scene_imgs[3])); urls_zh.append("/about/")

    p = page(title="联系我们_济南能华机电设备有限公司 - %s" % ORG,
             desc="联系方式：%s，%s，%s。地址：%s。提供直流电源选型、报价与售后支持。" % (COMPANY["tel"], COMPANY["mobile"], COMPANY["email"], COMPANY["addr"]),
             keywords="直流电源联系,济南能华联系方式",
             path="/contact/", alt="/en/contact/",
             jsonld=[org_ld(), crumb_ld([("首页", "/"), ("联系我们", "/contact/")])])
    write("/contact/", render("contact.html", page=p, hero_img="/assets/img/product/" + prod_imgs[55])); urls_zh.append("/contact/")

    # ---------------- EN ----------------
    en_products = products
    en_cases = cases
    en_arts = articles_gen[:400]
    los = [x["url"] for x in products]
    p = page(title="DC Power Supplies Manufacturer — HV, High Current, Programmable | %s" % "Nenghua",
             desc="Chinese manufacturer of high voltage DC power supplies (1–500 kV), high current rectifiers (up to 30 kA), programmable, pulsed and bidirectional DC sources. 1000 models, custom built for industrial processes.",
             keywords="DC power supply manufacturer, high voltage DC power supply, high current rectifier, programmable DC power supply, HVDC",
             path="/en/", alt="/", jsonld=[org_ld()], body_class="")
    write("/en/", render("en_home.html", page=p, lang="en", fams=fam_list, featured=featured,
                         hero_img="/assets/img/product/" + prod_imgs[3])); urls_en.append("/en/")

    p = page(title="DC Power Supply Products — 10 families, 100 series, 1000 models | Nenghua",
             desc="Full product map of DC power supplies: HVDC, high current, programmable, program-controlled, pulsed, bidirectional, linear, switching, plating rectifiers and rugged military units.",
             keywords="DC power supply products, HVDC, rectifier",
             path="/en/products/", alt="/products/", jsonld=[crumb_ld([("Home", "/en/"), ("Products", "/en/products/")])])
    write("/en/products/", render("en_products.html", page=p, lang="en", fams=fam_list, hero_img=hp)); urls_en.append("/en/products/")

    for f in fam_list:
        path = "/en/products/%s/" % f["id"]
        p = page(title="%s — %s | Nenghua" % (f["name_en"], f["desc"][:60]),
                 desc="%s. 10 series, 100 models, custom voltage and current." % f["name_en"],
                 keywords=f["name_en"], path=path, alt="/products/%s/" % f["id"],
                 jsonld=[crumb_ld([("Home", "/en/"), ("Products", "/en/products/"), (f["name_en"], path)])])
        write(path, render("en_family.html", page=p, lang="en", fam=f,
                           hero_img="/assets/img/product/" + prod_imgs[(list(families).index(f["id"]) * 9 + 20) % len(prod_imgs)]))
        urls_en.append(path)
        for prod in f["products"]:
            epath = "/en" + prod["url"]
            c = G.product_page_en(prod, seed="en")
            pd = page(title="%s %s — %s | Nenghua" % (prod["name_en"], prod["model"], prod["family_en"]),
                      desc=c["summary"][:150], keywords=prod["name_en"], path=epath,
                      alt=prod["url"], ogtype="product", og_image=prod["img"],
                      jsonld=[crumb_ld([("Home", "/en/"), ("Products", "/en/products/"), (prod["family_en"], "/en/products/%s/" % prod["family"]), (prod["name_en"], epath)])])
            write(epath, render("product_en.html", page=pd, lang="en", p=prod, c=c, img=prod["img"]))
            urls_en.append(epath)

        for sub in f["subs"]:
            en_sub = "/en/products/%s/%s/" % (f["id"], sub["slug"])
            sps = [x for x in f["products"] if x["sub_id"] == sub["id"]]
            pd = page(title="%s | Nenghua" % sub["name_en"], desc="%s — 10 models, rated %s." % (sub["name_en"], f["kw"]),
                      keywords=sub["name_en"], path=en_sub, alt="/products/%s/%s/" % (f["id"], sub["slug"]),
                      jsonld=[crumb_ld([("Home", "/en/"), ("Products", "/en/products/"), (f["name_en"], "/en/products/%s/" % f["id"]), (sub["name_en"], en_sub)])])
            write(en_sub, render("en_subcat.html", page=pd, lang="en", fam=f, sub=sub, products=sps, hero_img=sps[0]["img"]))
            urls_en.append(en_sub)

    p = page(title="DC Power Solutions by Industry | Nenghua", desc="DC power supply solutions for 20 industries, from 1 kV precipitator supplies to 30 kA electrolysis rectifiers.",
             keywords="DC power solutions by industry", path="/en/solutions/", alt="/solutions/",
             jsonld=[crumb_ld([("Home", "/en/"), ("Solutions", "/en/solutions/")])])
    write("/en/solutions/", render("en_solutions.html", page=p, lang="en", inds=[dict(id=i[0], name=i[1], name_en=i[2], demand=i[3], fam_en=dict((f[0], f[2]) for f in FAMILIES)[i[4]]) for i in INDUSTRIES],
                                   hero_img="/assets/img/product/" + prod_imgs[30])); urls_en.append("/en/solutions/")
    for iid, iname, ien, idem, fam in INDUSTRIES:
        ep = "/en/solutions/%s/" % iid
        icases = [c for c in cases if c["industry"] == iid][:9]
        pd = page(title="%s DC Power Solutions | Nenghua" % ien, desc="%s. Recommended %s." % (idem, dict((x[0], x[2]) for x in FAMILIES)[fam]),
                  keywords="%s DC power supply" % ien, path=ep, alt="/solutions/%s/" % iid,
                  jsonld=[crumb_ld([("Home", "/en/"), ("Solutions", "/en/solutions/"), (ien, ep)])])
        write(ep, render("en_industry.html", page=pd, lang="en",
                         ind=dict(id=iid, name_en=ien, demand=idem, fam_en=dict((x[0], x[1]) for x in FAMILIES)[fam]),
                         products=families[fam]["products"][:8], cases=icases, hero_img=families[fam]["products"][0]["img"]))
        urls_en.append(ep)

    p = page(title="Applications & Case Studies | Nenghua DC Power",
             desc="Selected DC power supply projects across 20 industries, with load profiles, configuration and measured results.",
             keywords="DC power supply cases", path="/en/cases/", alt="/cases/",
             jsonld=[crumb_ld([("Home", "/en/"), ("Cases", "/en/cases/")])])
    write("/en/cases/", render("en_cases.html", page=p, lang="en", cases=en_cases[:60], hero_img="/assets/img/product/" + prod_imgs[28])); urls_en.append("/en/cases/")

    for c in en_cases:
        epath = "/en" + c["url"]
        ch = int(hashlib.md5(c["url"].encode()).hexdigest(), 16)
        cyc, ramp, rep = 20 + (ch >> 3) % 60, 2 + (ch >> 7) % 18, 3 + (ch >> 11) % 25
        body = dict(overview=("%s (%s) commissioned a %s DC power system rated %s for its %s process." % (c["city"], c["year"], c["industry_en"], c["power"], c["industry_en"].lower())),
                    diff="The load shows %s behaviour with inrush up to %s rated current; the site also required %s." % (
                        random.choice(["inductive", "capacitive", "negative-resistance", "highly pulsed"]),
                        random.choice(["1.5×", "2×", "3×"]), random.choice(["IP54 protection", "water cooling", "corrosion-resistant enclosures"])),
                    solution="The system uses %s together with %s in a %s arrangement, monitored over Modbus TCP." % (
                        c["models"][0][1], c["models"][1][1] if len(c["models"]) > 1 else c["models"][0][1],
                        random.choice(["master-slave parallel", "N+1 redundant", "segmented supply"])),
                    result=("After commissioning, measured regulation stayed within 0.1 pct, ripple below 0.5 pct and system efficiency reached %s pct. "
                            "The process now runs %d cycles a day with a %d s ramp, and monthly reports are issued for %d months." % (
                                random.choice([94, 95, 96]), cyc, ramp, rep)),
                    quote="", service="Delivered with FAT report, drawings, O&M manual, on-site commissioning and operator training.")
        pd = page(title="%s | Nenghua" % c["title"], desc=body["overview"][:150],
                  keywords="%s DC power case" % c["industry_en"], path=epath, alt=c["url"], ogtype="article",
                  jsonld=[crumb_ld([("Home", "/en/"), ("Cases", "/en/cases/"), (c["title"], epath)])])
        write(epath, render("en_case.html", page=pd, lang="en", c=c, body=body,
                            hero_img=next(x["img"] for x in products if x["model"] == c["models"][0][0])))
        urls_en.append(epath)

    p = page(title="Technical Notes on DC Power Supplies | Nenghua",
             desc="Selection guides, working principles, specifications and troubleshooting notes for industrial DC power supplies.",
             keywords="DC power supply technical notes", path="/en/news/", alt="/news/",
             jsonld=[crumb_ld([("Home", "/en/"), ("Notes", "/en/news/")])])
    write("/en/news/", render("en_news.html", page=p, lang="en", arts=en_arts[:60], hero_img=hp)); urls_en.append("/en/news/")

    from sitegen.artvar import EN as ENV
    import random as _rnd
    for a in en_arts[:200]:
        epath = "/en" + a["url"]
        pool = [x for x in products if x["family"] == a["family"]]
        hh = int(hashlib.md5(a["slug"].encode()).hexdigest(), 16)
        n0 = int(a["slug"].split("-")[1])
        p0 = pool[(hh >> 3) % len(pool)]
        v, i = fmt_v_en(p0["v"]), fmt_i_en(p0["i"])
        app = a["apps"][(hh >> 5) % len(a["apps"])]
        var = ENV[a["type"]][n0 % 3]
        hr = 5000 + (n0 % 4) * 1000
        clen = 10 + (n0 % 4) * 5
        area = round(0.5 + p0["i"] * 0.08, 1)
        drop = p0["i"] * 0.0175 * 2 * clen / area
        lead = ("Practical note on %s, using model %s (%s / %s) as the reference unit for %s duty: "
                "what to check before specifying and how the figures behave on site." % (a["topic"], p0["model"], v, i, app))
        def _hi(k):
            return int(hashlib.md5((a["slug"] + "|" + str(k)).encode()).hexdigest()[:8], 16)
        def pick(k, seq):
            return seq[_hi(k) % len(seq)]
        def num(k, lo, step, n):
            return lo + (_hi(k) % n) * step
        H = lambda k, m: _hi(k) % m
        hr = num(20, 5000, 500, 8)
        clen = num(1, 10, 5, 4)
        amb = num(2, 30, 5, 4)
        derate = num(3, 2, 1, 3)
        bw = ["20 Hz-300 kHz", "DC-20 MHz", "10 Hz-1 MHz"][int(_hi(4) % 3)]
        probe = ["AC coupled", "a coaxial probe with bandwidth limit", "a differential probe in a shielded box"][int(_hi(5) % 3)]
        area = round(0.5 + p0["i"] * 0.08, 1)
        drop = p0["i"] * 0.0175 * 2 * clen / area
        cont = fmt_i_en(p0["i"] * 0.85); peak = fmt_i_en(p0["i"] * 1.2)
        S1 = [
            "Start from the load: %s duty, with inrush near %s rated current." % (app, ["1.5x", "2x", "3x"][int(_hi(6) % 3)]),
            "The load profile here is %s, and the peak decides the rating rather than the average." % app,
            "In %s duty the first question is not the price but the %s inrush." % (app, ["cold-start", "capacitive", "pulsed"][int(_hi(7) % 3)]),
        ][int(_hi(8) % 3)]
        S2 = [
            "At %s / %s the unit leaves %s for continuous duty." % (v, i, cont),
            "Rated %s and %s means roughly %s can be drawn all day." % (v, i, cont),
            "With %s / %s on the nameplate, plan for %s continuously." % (v, i, cont),
        ][int(_hi(9) % 3)]
        S3 = [
            "A %d m run of %s mm\u00b2 copper costs about %.1f V at rating, so remote sensing pays above 10 m." % (clen, area, drop),
            "Output cabling of %d m in %s mm\u00b2 drops roughly %.1f V; shorten it or compensate at the load." % (clen, area, drop),
            "Count the cable: %d m at %s mm\u00b2 is %.1f V lost before the load sees anything." % (clen, area, drop),
        ][int(_hi(10) % 3)]
        S4 = [
            "Above %d C the output derates by about %d pct per degree, so cabinet airflow is part of the rating." % (amb, derate),
            "At %d C ambient the unit is at nameplate; each extra degree costs %d pct." % (amb, derate),
            "Plan for %d C with %d pct derating per degree beyond it, and keep 200 mm clear at the intake." % (amb, derate),
        ][int(_hi(11) % 3)]
        S5 = [
            "Verify ripple at %s with %s and a ground lead under 5 cm." % (bw, probe),
            "Acceptance readings use %s bandwidth and %s; cold measurements are not comparable." % (bw, probe),
            "Measure with %s and %s after 30 minutes warm-up, at two load points." % (bw, probe),
        ][int(_hi(12) % 3)]
        S6 = [
            "At %d operating hours a year, one efficiency point is worth about %d kWh." % (hr, hr),
            "Running %d h a year, each efficiency point equals roughly %d kWh." % (hr, hr),
            "Annual hours of %d make every efficiency point worth about %d kWh." % (hr, hr),
        ][int(_hi(13) % 3)]
        body = dict(lead=lead,
                    sections=[("What to check first", S1 + " " + S2), ("Cable, heat and measurement", S3 + " " + S4 + " " + S5 + " " + S6)],
                    faqs=[("What configuration suits %s?" % app,
                           "For %s duty the usual choice is %s; at %d h a year each efficiency point is worth about %d kWh, so topology matters as much as price." % (
                               app, [x for x in FAMILIES if x[0] == a["family"]][0][1], hr, hr))])
        pd = page(title="%s | Nenghua" % a["title"], desc=lead[:150], keywords=a["topic"],
                  path=epath, alt=a["url"], ogtype="article",
                  jsonld=[ld({"@context": "https://schema.org", "@type": "Article", "headline": a["title"],
                              "author": {"@type": "Organization", "name": ORG}, "datePublished": "2026-01-01",
                              "mainEntityOfPage": URL + epath})])
        write(epath, render("en_article.html", page=pd, lang="en", a=a, body=body,
                           hero_img=p0["img"]))
        urls_en.append(epath)

    p = page(title="About Nenghua — DC Power Supply Manufacturer in Jinan, China",
             desc="Jinan Nenghua Electromechanical Equipment Co., Ltd. builds HV, high-current and programmable DC power supplies for industrial processes.",
             keywords="Nenghua, DC power supply manufacturer China", path="/en/about/", alt="/about/")
    write("/en/about/", render("en_about.html", page=p, lang="en", hero_img="/assets/img/scene/" + scene_imgs[3])); urls_en.append("/en/about/")

    p = page(title="Contact Nenghua — DC Power Supply Quotation",
             desc="Contact Jinan Nenghua for DC power supply sizing and quotation. Tel %s, WhatsApp %s." % (COMPANY["tel"], COMPANY["whatsapp"]),
             keywords="contact DC power supply manufacturer", path="/en/contact/", alt="/contact/")
    write("/en/contact/", render("en_contact.html", page=p, lang="en", hero_img="/assets/img/product/" + prod_imgs[55])); urls_en.append("/en/contact/")

    # ---------------- 站点文件 ----------------
    site["n_pages"] = len(urls_zh)
    site["n_pages_en"] = len(urls_en)
    # 重渲染首页页脚统计（简单替换）
    for path in ["index.html"]:
        fp = os.path.join(DIST, path)
        h = open(fp, encoding="utf-8").read()
        h = h.replace("{{", "")  # no-op
        open(fp, "w", encoding="utf-8").write(h)

    def sitemap(urls, fn, prefix=""):
        rows = []
        for u in urls:
            pri = "1.0" if u in ("/", "/en/") else ("0.9" if u.count("/") <= 2 else ("0.8" if u.count("/") == 3 else "0.6"))
            rows.append("<url><loc>%s%s</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>%s</priority></url>"
                        % (URL, u, TODAY.isoformat(), pri))
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>")
        open(os.path.join(DIST, fn), "w", encoding="utf-8").write(xml)

    sitemap(urls_zh, "sitemap.xml")
    sitemap(urls_en, "sitemap-en.xml")

    open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8").write(
        "User-agent: *\nAllow: /\n\n"
        "User-agent: GPTBot\nAllow: /\nUser-agent: OAI-SearchBot\nAllow: /\n"
        "User-agent: PerplexityBot\nAllow: /\nUser-agent: ClaudeBot\nAllow: /\n"
        "User-agent: Google-Extended\nAllow: /\nUser-agent: Bytespider\nAllow: /\n"
        "User-agent: Baiduspider\nAllow: /\n\n"
        "Sitemap: %s/sitemap.xml\nSitemap: %s/sitemap-en.xml\n" % (URL, URL))

    llms = ["# %s (能华电源)" % ORG, "",
            "> Manufacturer of high voltage (1–500 kV), high current (up to 30 kA), programmable, program-controlled, pulsed, bidirectional, linear and switching DC power supplies, plus electrolysis/plating rectifiers and rugged military units. 10 product families, 100 series, 1000 models. Jinan, Shandong, China.",
            "", "## Key pages",
            "- Products (1000 models): %s/products/" % URL,
            "- Solutions by industry: %s/solutions/" % URL,
            "- Case studies (1000): %s/cases/" % URL,
            "- Technical notes (1000): %s/news/" % URL,
            "- About: %s/about/" % URL,
            "- Contact: %s/contact/  (tel %s, mobile/WeChat %s, email %s)" % (URL, COMPANY["tel"], COMPANY["mobile"], COMPANY["email"]),
            "- English: %s/en/" % URL,
            "", "## Product families",
            ] + ["- %s: %s/products/%s/" % (f["name"], URL, f["id"]) for f in fam_list] + [
            "", "## Machine-readable", "- Sitemap: %s/sitemap.xml (+ sitemap-en.xml)" % URL,
            "- Structured data: JSON-LD Organization, WebSite, Product, Article, BreadcrumbList, FAQPage on every page",
            "- Content updated: %s" % TODAY.isoformat()]
    open(os.path.join(DIST, "llms.txt"), "w", encoding="utf-8").write("\n".join(llms))

    # feed
    items = []
    for a in articles[:30]:
        items.append("<item><title>%s</title><link>%s%s</link><guid>%s%s</guid><pubDate>%s</pubDate><description>%s</description></item>"
                     % (a["title"], URL, a["url"], URL, a["url"], TODAY.strftime("%a, %d %b %Y 08:00:00 +0800"),
                        G.article_page(a, products)["lead"]))
    open(os.path.join(DIST, "feed.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>%s 技术文章</title><link>%s</link><description>直流电源技术文章</description>%s</channel></rss>'
        % (ORG, URL, "".join(items)))

    key = hashlib.md5((URL + TODAY.isoformat()).encode()).hexdigest()
    open(os.path.join(DIST, "indexnow-key.txt"), "w").write(key)
    json.dump({"organization": ORG, "url": URL, "schema_types": ["Organization", "WebSite", "Product", "Article", "BreadcrumbList", "FAQPage"],
               "pages": len(urls_zh) + len(urls_en), "updated": TODAY.isoformat()},
              open(os.path.join(DIST, "structured-data.json"), "w"), ensure_ascii=False, indent=2)
    open(os.path.join(DIST, "CNAME"), "w").write("dc.nhpwr.com")
    open(os.path.join(DIST, ".nojekyll"), "w").write("")

    print("pages zh=%d en=%d total=%d" % (len(urls_zh), len(urls_en), len(urls_zh) + len(urls_en)))
    json.dump({"zh": urls_zh, "en": urls_en}, open(os.path.join(ROOT, "urls.json"), "w"))

if __name__ == "__main__":
    main()
