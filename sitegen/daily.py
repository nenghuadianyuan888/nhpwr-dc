# -*- coding: utf-8 -*-
"""每日增量文章队列：按日期确定性生成，每天 10 篇，接在 user_titles.json 的 2000 篇之后。

设计要点：
- 不依赖任何外部状态文件，同一天反复构建结果完全一致（GitHub Actions 每天定时部署，无需回写仓库）。
- 每篇 = (主关键词, 应用场景, 写作角度) 唯一组合，(组合顺序按 md5 打散)，可连续跑 1900+ 天不重复。
- 电压/电流按工艺分组取值，功率由二者相乘得出，避免出现电镀槽 6000 V 之类不合理参数。
- 标题 26–34 字、主关键词在前、不含任何联系方式。
"""
import datetime
import hashlib

START = datetime.date(2026, 12, 26)   # 第一条的发布日期
PER_DAY = 10
NO_BASE = 2000                        # 前 2000 篇为标题表文章（u0001–u2000）

SCENES_ELEC = ["电解制氯", "阳极氧化", "线材镀锌", "硬质氧化", "电解铜", "铝型材氧化", "电泳涂装",
               "PCB电镀", "电解铝", "电镀锌", "电镀镍", "污水电解处理", "硬铬电镀", "铜箔电解",
               "电渗析", "电解水制氢", "锌电解", "电解抛光", "塑料电镀", "氯碱电解", "五金挂镀", "稀土电解"]
SCENES_OTHER = ["臭氧发生", "实验室试验台", "碳化硅生长", "电池测试", "蓄电池充电", "电加热",
                "真空镀膜", "单晶硅生长", "海水淡化", "金刚石合成", "电容老化", "石墨化炉", "叉车充电"]
SCENES = SCENES_ELEC + SCENES_OTHER

KWS_DADIAN = ["水冷整流电源", "整流电源柜", "大功率恒流电源", "大功率整流器", "大功率整流装置",
              "大功率直流整流器", "工业整流电源", "大功率直流电源", "大功率整流电源"]
KWS_KAIGUAN = ["高频整流电源", "大功率开关电源", "IGBT整流电源"]
KWS_PHASE = ["相控整流电源", "可控硅整流电源"]
KWS_ELEC = ["电镀整流器", "电解整流电源"]

TOPO_BY_KW = {
    "dadian": ["十二脉波", "双反星形", "同相逆并联", "大电流水冷", "可控硅相控"],
    "kaiguan": ["高频开关", "软开关", "IGBT高频", "模块化"],
    "phase": ["可控硅相控", "十二脉波", "二十四脉波"],
    "电镀整流器": ["IGBT高频", "脉冲输出", "可控硅相控"],
    "电解整流电源": ["十二脉波", "二十四脉波", "同相逆并联", "双反星形"],
}

ANGLE_LIST = ["选型要点", "负载匹配", "成本核算", "功率因数校正", "原理", "参数整定", "纹波抑制",
              "稳流精度", "动态响应", "均流设计", "故障诊断", "保护定值", "寿命管理", "日常维护",
              "散热设计", "温升控制", "水冷改造", "冗余配置", "电磁兼容", "防护等级", "绝缘配合",
              "谐波治理", "节能改造", "效率提升", "通信组网", "智能监控", "并联扩容", "能量回馈",
              "调试步骤", "防腐处理", "软启动设置"]

# 电压/电流按工艺分组：(电压池, 电流池)
SET_PLATING = {"电解制氯", "电解铜", "电解铝", "锌电解", "氯碱电解", "稀土电解", "铜箔电解",
               "线材镀锌", "电镀锌", "电镀镍", "硬铬电镀", "五金挂镀", "塑料电镀", "PCB电镀",
               "电泳涂装", "污水电解处理", "电解水制氢", "电渗析"}
SET_OXID = {"阳极氧化", "硬质氧化", "铝型材氧化", "电解抛光"}
VI_PLATING = ([12, 18, 24, 36, 48], [1000, 2000, 3000, 5000, 8000, 10000, 15000, 20000, 25000])
VI_OXID = ([100, 150, 200, 300, 400, 600], [500, 1000, 2000, 3000, 5000, 8000, 10000])
VI_OTHER = ([220, 400, 600, 800, 1000, 1500, 2000, 3000, 6000, 10000], [10, 20, 50, 100, 200, 500, 1000, 2000, 3000])

TITLES = [
    "{kw}在{scene}工况下的{ap}{vi_part}",
    "{kw}用于{scene}：{ap}与{power}kW核算",
    "{scene}选{kw}的{ap}与参数配置{vi_part}",
    "{kw}与{scene}匹配时的{ap}核算方法{vi_part}",
    "{kw}在{scene}现场的{ap}参数边界",
]
AP = {"选型要点": "选型判断"}                     # 避免“要点…要点”这类重复
PADS = ["的现场做法", "的实施路径", "的执行细节", "与验收口径", "的工程经验"]


def _order(*parts):
    return hashlib.md5("|".join(parts).encode("utf-8")).hexdigest()


def _pairs():
    out = []
    for kw in KWS_DADIAN + KWS_KAIGUAN + KWS_PHASE:
        for sc in SCENES:
            out.append((kw, sc))
    for kw in KWS_ELEC:
        for sc in SCENES_ELEC:
            out.append((kw, sc))
    out.sort(key=lambda p: _order(p[0], p[1]))
    return out


def _combos():
    out = []
    for kw, sc in _pairs():
        for ang in ANGLE_LIST:
            out.append((kw, sc, ang))
    out.sort(key=lambda c: _order(c[0], c[1], c[2]))
    return out


def _vi_opts(group):
    if group == "plating":
        vp, ip = VI_PLATING
    elif group == "oxid":
        vp, ip = VI_OXID
    else:
        vp, ip = VI_OTHER
    opts = [(v, i) for v in vp for i in ip if 30.0 <= v * i / 1000.0 <= 3000.0]
    return sorted(opts, key=lambda x: _order("vi", str(x[0]), str(x[1])))


PAIRS = _pairs()
COMBOS = _combos()
CAPACITY = len(COMBOS)
VI_OPTS = {"plating": _vi_opts("plating"), "oxid": _vi_opts("oxid"), "other": _vi_opts("other")}


def _topo(kw, n):
    if kw in TOPO_BY_KW:
        pool = TOPO_BY_KW[kw]
    elif kw in KWS_KAIGUAN:
        pool = TOPO_BY_KW["kaiguan"]
    elif kw in KWS_PHASE:
        pool = TOPO_BY_KW["phase"]
    else:
        pool = TOPO_BY_KW["dadian"]
    return pool[n % len(pool)]


def _fmt_power(p):
    return "%d" % round(p) if p >= 100 else ("%.1f" % p)


def row(n):
    """第 n 篇（0 起）的标题行。"""
    kw, scene, angle = COMBOS[n % len(COMBOS)]
    group = "plating" if scene in SET_PLATING else ("oxid" if scene in SET_OXID else "other")
    opts = VI_OPTS[group]
    v, i = opts[(n * 7 + 3) % len(opts)]
    power = round(v * i / 1000.0, 1)
    vi = "%dV/%dA" % (v, i)

    ap = AP.get(angle, angle)
    tpl = TITLES[n % len(TITLES)]
    base = tpl.replace("{vi_part}", "").format(kw=kw, scene=scene, ap=ap, power=_fmt_power(power))
    full = tpl.format(kw=kw, scene=scene, ap=ap, power=_fmt_power(power), vi_part="（%s）" % vi)
    # 26–34 字：优先带电压电流，超长则去掉，仍不足再补口径短语
    title = full if 26 <= len(full) <= 34 else base
    tries = 0
    while len(title) < 26 and tries < len(PADS):
        title += PADS[(n + tries) % len(PADS)]
        tries += 1
    if len(title) > 34:
        title = title[:34]
    return dict(no=NO_BASE + n + 1, title=title, kw=kw, scene=scene, vi=vi,
                power=power, topo=_topo(kw, n), angle=angle)


def beijing_today():
    """以北京时间取日期（GitHub Actions 运行在 UTC，直接 date.today() 会差一天）。"""
    return (datetime.datetime.utcnow() + datetime.timedelta(hours=8)).date()


def rows_until(today=None):
    """返回截至 today（含）应上线的全部每日文章行。"""
    today = today or beijing_today()
    days = (today - START).days + 1
    if days <= 0:
        return []
    total = min(days * PER_DAY, CAPACITY)
    return [row(n) for n in range(total)]


def build_daily_articles(today=None):
    """返回 (文章对象列表[新→旧], 今日新增 URL 列表)。"""
    from .userarts import KW_FAMILY, TYPE_NAMES, ANGLE_TYPE, FAM_NAME

    today = today or beijing_today()
    rows = rows_until(today)
    if not rows:
        return [], []
    days = (today - START).days + 1
    first_today = (days - 1) * PER_DAY
    arts = []
    for r in rows:
        n = r["no"] - NO_BASE - 1
        kw = r["kw"]
        fam = KW_FAMILY.get(kw, "dadianliu")
        tid = ANGLE_TYPE.get(r["angle"], "yingyong")
        tname, ten = TYPE_NAMES[tid]
        pub = START + datetime.timedelta(days=n // PER_DAY)
        arts.append(dict(
            id=r["no"], src="daily", type=tid, type_name=tname, type_en=ten,
            topic=kw, family=fam, family_name=FAM_NAME[fam],
            v=r["vi"], apps=[r["scene"]], slug="u%04d" % r["no"], title=r["title"],
            views=300 + (r["no"] * 41) % 2400, scene=r["scene"], vi=r["vi"],
            power=r["power"], topo=r["topo"], angle=r["angle"],
            pubdate=pub.isoformat(),
        ))
    arts.sort(key=lambda a: -a["id"])
    new_urls = ["/news/%s/%s/" % (a["type"], a["slug"]) for a in arts if a["id"] - NO_BASE - 1 >= first_today]
    return arts, sorted(set(new_urls))
