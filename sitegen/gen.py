# -*- coding: utf-8 -*-
"""页面内容组装（中/英）。"""
from .content import (FAM, Rand, fmt_v, fmt_i, fam_name, build_products,
                      product_specs, fmt_v_en, fmt_i_en)
from .appnotes import app_note
from .data import (FAMILIES, SUBCATS, INDUSTRIES, ARTICLE_TYPES, CITIES, COMPANY, STANDARDS)

FAM_DESC = {f[0]: f[3] for f in FAMILIES}
FAM_EN = {f[0]: f[2] for f in FAMILIES}
IND = {i[0]: i for i in INDUSTRIES}

def kw_power(p):
    kw = p["v"] * p["i"] / 1000.0
    return ("%.0f kW" % kw) if kw >= 10 else ("%.1f kW" % kw) if kw >= 1 else ("%.0f W" % (kw * 1000))


# ---------- 差异化段落库 ----------
BUILD_LINES = [
 "功率单元与控制板分腔布置，强弱电走线槽物理隔离，柜内温升实测不超过 35 K",
 "铜排按 1.2 倍额定电流选型并镀锡处理，螺栓连接处加装碟形垫圈防止松动",
 "关键回路使用无感叠层母排，回路电感控制在 100 nH 以内，抑制关断过电压",
 "柜体采用 2.0 mm 冷轧钢板折弯成型，内部做镀锌处理，外部静电喷塑",
 "进出线方向可按现场调整，顶部、底部或侧向开孔在订货时确认",
 "所有模拟量采样通道做 2.5 kV 隔离，与控制板之间单点接地",
 "风机选用长寿命滚珠轴承型号，支持在线更换，单只失效不影响运行",
 "柜内配置温湿度控制器与加热器，防止潮湿环境凝露导致爬电",
 "保护定值可通过面板或上位机整定，整定范围与出厂值在调试记录中留档",
 "每台设备做 2 h 满载温升与 1.2 倍过载 10 min 试验，数据随报告交付",
 "配套提供霍尔电流传感器与高压分压板，测量精度 0.2 级",
 "输出端加装 RC 吸收与压敏电阻，抑制负载侧反灌与浪涌",
]
FIELD_LINES = [
 "现场电网电压波动较大时，建议在进线侧加装稳压器或调整变压器分接",
 "若负载电缆较长，应把远端取样线接到负载端，并把取样线与功率线分开走",
 "多柜并联时，各柜输出电缆长度差控制在 10% 以内，避免环流",
 "粉尘较大的车间应每月清理一次滤网，清理周期写进点检表",
 "夏季环境温度超过 40 ℃ 时，应按每升高 1 ℃ 降额 2% 使用",
 "带容性负载启动时，建议启用软启动并把限流点设为额定值的 1.2 倍",
 "接地系统采用单点接地，接地电阻不大于 4 Ω，信号地与功率地分开",
 "调试时应先空载核对给定与回读，再带载验证保护动作值",
 "设备长期停用后重新上电，应先低压运行 30 min 给电容赋能",
 "现场如有变频器、中频炉等干扰源，信号线应采用屏蔽双绞并单端接地",
]
CASE_LINES = [
 "在同类项目中，我们把输出滤波电容由 4700 μF 提升到 6800 μF，纹波下降了约 0.05 个百分点",
 "某客户原用两台小功率设备并联，改单台大功率机型后均流问题消失，故障率明显下降",
 "现场曾出现保护误动作，最终定位为接地不良引入干扰，重做接地后恢复正常",
 "同类工况下，把冷却方式由风冷改为水冷，柜内温度下降 12 ℃，电容寿命延长",
 "有项目因电缆截面偏小导致带载压降 3%，更换电缆后输出精度恢复到 0.1% 以内",
 "调试阶段发现回读偏差 0.3%，校准采样电阻后回到 0.05% 以内",
 "在高湿地区，加装柜内加热除湿器后未再出现爬电告警",
]

# ---------------- 产品 ----------------
def product_page(p, seed=""):
    r = Rand(p["slug"], "page", seed)
    d = FAM[p["family"]]
    v, i = fmt_v(p["v"]), fmt_i(p["i"])
    power = kw_power(p)
    spec = dict(product_specs(p))
    topo = r.pick(d["topo"]); insul = r.pick(d["insul"]); prot = r.pick(d["prot"])
    feats = r.picks(d["feat"], 6)
    app = p["app"]
    note = app_note(app)

    summary = ("%s（%s）为%s，额定输出 %s / %s，额定功率 %s。采用%s，%s；"
               "具备%s等保护，适用于%s等工况。" % (
                   p["name"], p["model"], p["family_name"], v, i, power, topo, insul, prot, app))

    ov1 = ("%s 是济南能华针对%s工况开发的%s。额定输出电压 %s、额定电流 %s，折算额定功率 %s。"
           "整机由%s构成，%s，可在%s条件下长期连续运行。" % (
               p["model"], app, p["family_name"], v, i, power, topo, insul,
               r.pick(["−10 ℃～+45 ℃ 车间环境", "−20 ℃～+55 ℃ 工业现场", "0～40 ℃、海拔 2000 m 以内", "酸雾与粉尘并存的电镀车间"])))
    ov2 = ("输出指标方面，稳压精度 %s、稳流精度 %s、纹波 %s，负载调整率 %s，整机效率 %s；"
           "%s；%s。" % (spec["稳压精度"], spec["稳流精度"], spec["纹波（rms）"],
                       spec["负载调整率"], spec["效率"], feats[0], feats[1]))
    ov3 = ("控制与保护：%s，标配 %s；保护涵盖%s，故障时输出在毫秒级切断并输出干接点告警，"
           "便于接入产线 PLC 或中控系统。出厂前整机经 48 h 满载老化、绝缘耐压与温升测试，随机提供测试报告、"
           "电气原理图和端子接线图。" % (feats[2] if len(feats) > 2 else "支持本地/远程双模式操作",
                                spec["控制接口"], prot))

    app_par = ("%s。%s 针对这一工况做了三项适配：一是%s；二是%s；三是%s。" % (
        note, p["name"], feats[3], feats[4], r.pick([
            "输出回路设置 %s 的限流与恢复策略，故障排除后自动软启动" % ("1.2 倍额定" if p["family"] != "gaoya" else "打火后 200 ms 重合"),
            "柜内按 %s 设计散热风道，进风口带可拆洗滤网" % ("独立风道 + 顶部排风" if p["family"] != "dadianliu" else "水冷 + 风冷备份"),
            "与上位机的通信周期可压缩到 100 ms，满足产线节拍" ,
            "预留 %s 的功率裕量，覆盖工艺短时冲击" % r.pick(["10%", "15%", "20%"])])))

    # 应用场景
    apps = r.picks(p["apps"], 3)
    app_cards = [(a, app_note(a)) for a in apps]

    # 选型与安装
    sel = [
        ("选型要点", "先确定负载类型（阻性/容性/感性/负阻）与最恶劣工况，再按 %s 的电流峰值与 %s 的电压上限选型；"
                 "连续运行建议留 %s 功率裕量，频繁启停或高温环境建议留 %s。若负载可能反灌能量，应选择带能量回馈或防反灌二极管的机型。"
                 % (v, v, r.pick(["10%–20%", "20%", "15%"]), r.pick(["30%", "25%–30%"]))),
        ("安装环境", "设备应安装在通风良好、无导电粉尘与腐蚀性气体的场所，柜体前后预留 ≥800 mm 维护空间；"
                 "%s；接地电阻 ≤4 Ω，高压输出电缆需按 %s 选择绝缘等级，并与信号线分槽敷设。"
                 % (r.pick(["环境温度超过 40 ℃ 时应按每升高 1 ℃ 降额 2% 使用",
                            "水冷机型需保证进水温度 ≤32 ℃、流量 ≥设计值",
                            "多柜并联时应保证柜间≥600 mm 间距，避免热风回流"]),
                    "1.5 倍额定电压" if p["family"] == "gaoya" else "1.2 倍额定电压")),
        ("调试与维护", "首次上电建议从 %s 额定输出开始，逐步加载并记录电压、电流与温升；每 6 个月清理风道滤网、"
                  "检查铜排与端子紧固力矩，每年做一次绝缘电阻与保护定值校验。长期存放（>6 个月）需每季度通电 30 min，"
                  "防止电解电容钝化。" % r.pick(["10%", "20%", "30%"])),
    ]

    faqs = [
        ("%s 可以长期满载运行吗？" % p["model"],
         "可以。整机按 %s 连续工况设计，出厂前做过 48 h 满载老化；建议环境温度不超过 40 ℃，并保持风道畅通。"
         "若现场粉尘较大，应缩短滤网清洗周期。" % spec["工作环境"]),
        ("输出纹波 %s 能否满足我的测试要求？" % spec["纹波（rms）"],
         "纹波指标在额定输出、阻性负载下测得。若负载对噪声更敏感，可选配后级线性滤波或低纹波型号，"
         "并把测量带宽限制在 20 MHz 以内、使用差分探头，避免引入共模干扰。"),
        ("多台并联时如何保证均流？" % (),
         "并联需使用同型号、同批次设备，输出电缆等长等截面，并通过均流母线或主从控制实现均流，"
         "现场实测均流不平衡度应 ≤%s。" % r.pick(["3%", "5%", "2%"])),
        ("设备支持哪些远程控制方式？" % (),
         "标配 %s；可选以太网、Profibus-DP 或 CAN，协议文档随机提供，并提供寄存器地址表与示例程序。"
         % spec["控制接口"]),
    ]

    extra_build = "制造与交付：%s；%s。整机出厂前完成绝缘耐压、满载老化、保护动作与精度校验四项测试，随机提供测试报告、原理图与端子接线图。" % (
        r.pick(BUILD_LINES), r.pick(BUILD_LINES))
    extra_field = "现场适配建议：%s；%s。" % (r.pick(FIELD_LINES), r.pick(FIELD_LINES))
    extra_case = r.pick(CASE_LINES) + "。"
    pv, pi = p["v"], p["i"]
    comm = r.pick(["RS485（Modbus-RTU）+ 以太网（Modbus-TCP）", "CAN 2.0B + 以太网", "RS485 + 4–20 mA 模拟给定",
                   "以太网 + 光纤隔离接口"])
    cool = r.pick(["强制风冷，前进风后出风", "强制风冷 + 柜内正压防尘", "液冷板 + 风冷辅助", "自然对流 + 温控风扇"])
    size = "%d×%d×%d mm" % (600 + (p["id"] % 5) * 100, 700 + (p["id"] % 4) * 100, 1600 + (p["id"] % 3) * 200)
    extra_io = ("接口与配置：标准配置含 %s、干接点报警、本地急停与钥匙开关；可选 %s、%s。"
                "柜体外形约 %s（不含吊装件），防护等级 IP%d，进出线可选上出线或下出线。"
                "多台并机时预留均流线与同步线端子，现场按等长电缆敷设即可。" % (
                    comm, r.pick(["远端取样补偿", "输出极性反接保护", "绝缘监测继电器"]),
                    r.pick(["双路输入切换", "蓄电池组接口", "水冷接口"]), size,
                    r.pick([21, 32, 42])))
    cable = round(pi * 1.6, 2)
    volt_drop = round(pi * 0.0175 * 2 * 15 / max(cable, 0.5), 2)
    extra_calc = ("选型核算示例：按额定 %s / %s、输出电缆 %d m 铜芯、截面 %s mm² 计算，线路压降约 %s V，"
                  "对应 %s 输出；若按 10%% 功率裕量配置，建议负载长期电流不超过 %s。冲击负载按峰值 %s 校核保护定值，"
                  "并把软启动时间设为 %s s 以避开变压器励磁涌流。" % (
                      fmt_v(pv), fmt_i(pi), r.pick([10, 15, 20, 30]), cable, volt_drop,
                      fmt_v(pv) if pv < 1000 else "%.2f kV" % (pv / 1000.0),
                      fmt_i(pi * 0.9), fmt_i(pi * 1.2), r.pick(["0.5", "1", "2", "3"])))

    return dict(summary=summary, overview=[ov1, ov2, ov3], features=feats, spec=product_specs(p),
                extra_build=extra_build, extra_field=extra_field, extra_case=extra_case, extra_calc=extra_calc,
                extra_io=extra_io,
                app_par=app_par, app_cards=app_cards, selection=sel, faqs=faqs,
                topo=topo, prot=prot, note=note,
                power=spec["额定输出功率"], ripple=spec["纹波（rms）"], eff=spec["效率"],
                cool=spec["冷却方式"], ctrl=spec["控制接口"], env=spec["工作环境"],
                vac=spec["额定输出电压"], iac=spec["额定输出电流"])

def product_page_en(p, seed=""):
    r = Rand(p["slug"], "en", seed)
    d = FAM[p["family"]]
    feats = r.picks(d["feat"], 4)
    v, i = fmt_v_en(p["v"]), fmt_i_en(p["i"])
    return dict(
        summary=("%s (%s) is a %s rated %s / %s, %s. Built around a %s, it is designed for %s." % (
            p["name_en"], p["model"], FAM_EN[p["family"]], v, i, kw_power(p), r.pick(d["topo"]), p["app"])),
        overview=[
            "%s delivers %s at up to %s with %s output power. The converter uses %s and %s, keeping the unit stable under continuous duty." % (
                p["model"], v, i, kw_power(p), r.pick(d["topo"]), r.pick(d["insul"])),
            "Key specifications include %s load regulation, %s line regulation and %s ripple (rms); %s." % (
                r.pick(["0.05%", "0.1%", "0.2%"]), r.pick(["0.01%", "0.05%"]), r.pick(["0.05%", "0.1%", "0.5%"]), feats[0]),
            "Control is available over %s. Protection covers %s, with dry-contact alarms for integration into PLC and SCADA systems." % (
                r.pick(["RS485 Modbus RTU and 0-10 V analogue", "Ethernet, USB and SCPI", "Profibus-DP and 4-20 mA"]), r.pick(d["prot"])),
        ],
        features=feats,
        spec=product_specs(p),
        power=dict(product_specs(p))["额定输出功率"], ripple=dict(product_specs(p))["纹波（rms）"],
        cool=dict(product_specs(p))["冷却方式"],
        app_cards=[(a, "") for a in r.picks(p["apps"], 3)],
        extra_build="Fabricated in a segregated power/control enclosure; busbars sized at 1.2× rated current and tin-plated; every unit passes dielectric, burn-in, protection and accuracy tests before shipment.",
        extra_dim="Cabinet approx. %d×%d×%d mm, IP%d, %d kg net; cable entry from top or bottom, lifting eyes on four corners." % (
            600 + (p["id"] % 5) * 100, 700 + (p["id"] % 4) * 100, 1600 + (p["id"] % 3) * 200,
            21 + 10 * (p["id"] % 2), 180 + (p["id"] % 9) * 45),
        extra_io="Interfaces: RS485 (Modbus-RTU) and Ethernet (Modbus-TCP) as standard, with dry-contact alarm and local E-stop; options include remote sensing, reverse-polarity protection and an insulation monitoring relay.",
        extra_field="For long output cables use remote sensing and keep signal wiring separated from power cables; allow 15–20% headroom for continuous duty.",
        faqs=[("What is the lead time?", "Standard models ship in 15-25 working days; custom voltage or enclosure options take 30-45 days."),
              ("Do you provide test reports?", "Yes. Each unit ships with a factory test report, schematic and terminal wiring diagram.")],
    )

# ---------------- 案例 ----------------
def build_cases(products):
    by_fam = {}
    for p in products: by_fam.setdefault(p["family"], []).append(p)
    cases = []
    idx = 0
    for iid, iname, ien, idem, fam in INDUSTRIES:
        pool = by_fam[fam]
        for k in range(50):
            idx += 1
            r = Rand("case", iid, k)
            city = CITIES[(k * 7 + [i[0] for i in INDUSTRIES].index(iid) * 3) % len(CITIES)]
            scale = r.pick(["一期", "二期", "技改", "新建", "扩建"])
            client = r.pick(["某", "一家", "当地"]) + iname.replace("与", "")[:6] + r.pick(["企业", "集团", "工厂", "研究院"])
            sel = r.picks(pool, 3)
            cases.append(dict(
                id=idx, industry=iid, industry_name=iname, industry_en=ien,
                slug="%s-%03d" % (iid, k + 1), city=city, client=client, stage=scale,
                models=[(s["model"], s["name"], s["v"], s["i"]) for s in sel],
                year=r.num(2016, 2025),
                title="%s%s%s直流电源配套项目" % (city, iname, scale),
                power=r.pick(["120 kW", "250 kW", "500 kW", "1 MW", "2.4 MW", "6 MW", "800 kW"]),
                days=r.num(25, 120),
            ))
    return cases

def case_page(c, seed=""):
    r = Rand(c["slug"], "cp", seed)
    m0 = c["models"][0]
    ov = ("%s%s（%s）在%s建设中，需要为主工艺段配置一套 %s 直流供电系统，总容量约 %s。"
          "现场原有设备存在%s的问题，项目要求在不影响现有产线的前提下完成替换与扩容。" % (
              c["city"], c["client"], c["year"], c["stage"], c["industry_name"], c["power"],
              r.pick(["输出纹波偏大、镀层/工件一致性差", "整流效率低、电费占比高", "保护动作慢，偶发损坏负载",
                      "多柜并联均流差，单柜过载", "远程监控缺失，故障定位靠人工"])))
    diff = ("项目难点集中在三处：一是负载呈%s特性，起动与切换时冲击电流可达额定值的 %s；"
            "二是现场%s，对柜体防护与散热提出额外要求；三是产线不能长时间停机，设备必须在 %s 内完成安装调试。" % (
                r.pick(["强感性", "容性", "负阻", "频繁冲击"]), r.pick(["1.5–2 倍", "2–3 倍", "1.2 倍"]),
                r.pick(["粉尘与潮湿并存", "环境温度常年 40 ℃ 以上", "电网电压波动 ±15%", "空间狭窄、吊装受限"]),
                r.pick(["72 h", "5 天", "48 h"])))
    sol = ("方案采用 %s 作为主供电源，配置 %s 与 %s 组成 %s 结构，%s。"
           "控制层通过 Modbus TCP 接入厂区中控，实现输出电压/电流设定、故障录波与能耗统计；"
           "柜体按 IP%s 设计，进出线采用%s，并预留 %s 的扩容接口。" % (
               m0[1], c["models"][1][1] if len(c["models"]) > 1 else m0[1],
               c["models"][2][1] if len(c["models"]) > 2 else m0[1],
               r.pick(["主从并联", "N+1 冗余", "分段供电", "双柜并联"]),
               r.pick(["均流不平衡度实测 2.1%", "输出电压纹波实测 0.08%", "整机效率实测 95.6%", "功率因数实测 0.96"]),
               r.pick(["54", "42", "65", "21"]), r.pick(["下进上出铜排", "电缆下进下出", "侧进侧出母线槽"]),
               r.pick(["30%", "50%", "一台机位"])))
    result = ("投运后连续运行 %s 个月，%s；按现场电表统计，单位产品电耗下降 %s，年节电约 %s kWh；"
              "保护动作 %s 次，均为负载侧故障引起，电源本体无器件损坏。" % (
                  r.num(8, 36), r.pick(["输出电压稳定度保持在 0.1% 以内", "镀层厚度极差由 12% 降到 4%",
                                        "整流效率由 89% 提升到 95.8%", "产线节拍提升 8%"]),
                  r.pick(["3.2%", "5.1%", "2.6%", "4.4%"]), r.pick(["12 万", "36 万", "85 万", "21 万"]),
                  r.num(2, 9)))
    quote = r.pick([
        "设备到货后按计划完成替换，调试期间反馈问题响应很快，参数一次设定到位。",
        "同样的工艺配方，换用新电源后工件一致性明显改善，后续产线会继续采用。",
        "远程监控接入后，值班人员不用再逐柜巡检，故障定位时间从小时级缩短到分钟级。",
        "运行一年多没有出现停机和器件损坏，维护量比原来低很多。"])
    svc = ("交付包含出厂测试报告、电气图纸、操作与维护手册；现场完成 %s 天安装调试与 %s 课时操作培训，"
           "并提供 %s 年质保与 24 h 响应服务。" % (r.num(3, 7), r.num(2, 6), r.pick(["1", "2", "3"])))
    return dict(overview=ov, diff=diff, solution=sol, result=result, quote=quote, service=svc)

# ---------------- 技术文章 ----------------
ART_TITLE = {
 "xuangu": ["%s怎么选？从负载特性到功率裕量的 6 个判断点", "%s选型：电压、电流与纹波三项指标怎么定",
            "%s采购前必须确认的 8 个参数", "%s选型误区：只看功率不看负载类型"],
 "yuanli": ["%s的工作原理与主电路拓扑拆解", "%s是怎么把交流变成直流的：从整流到闭环",
            "%s的软开关过程与效率边界", "%s内部到底有哪些环节"],
 "canshu": ["%s的纹波、稳压率与调整率分别意味着什么", "%s参数表怎么读：12 项指标逐一解释",
            "%s的精度指标为什么不能只看一个数", "%s的效率曲线与负载率关系"],
 "guzhang": ["%s输出电压异常的排查顺序", "%s频繁跳闸的 7 个原因", "%s纹波突然变大的现场诊断",
             "%s打火/过流保护误动作怎么处理"],
 "weihu": ["%s的季度维护清单", "%s长期运行的保养要点与易损件", "%s除尘、紧固与绝缘检查怎么做",
           "%s存放与停用期间的注意事项"],
 "biaozhun": ["%s涉及的现行标准与检测项目", "%s出口需要满足哪些认证", "%s的绝缘耐压试验怎么做",
              "%s的 EMC 测试要点"],
 "yingyong": ["%s在%s中的应用与参数配置", "%s用于%s时的三个关键点", "%s如何匹配%s工艺",
              "%s在%s产线的改造实践"],
 "duibi": ["%s与%s：两种技术路线怎么选", "%s对比传统方案的效率与成本", "%s与线性方案的选择边界",
           "%s：可控硅、开关与线性三种方案对比"],
 "wenda": ["%s常见问题 10 问", "%s使用答疑：从接线到并联", "%s能不能当充电机用？",
           "%s的十个高频疑问"],
 "qushi": ["%s的技术趋势：宽禁带器件与数字化", "%s行业正在发生的三个变化", "%s与新能源结合的新场景",
           "%s的国产化进展与替代路径"],
}

def article_topics():
    out = []
    for fid, fname, fen, fdesc in FAMILIES:
        for sid, (sname, sen, v, ib, apps) in enumerate(SUBCATS[fid]):
            out.append((fid, fname, sname, v, apps, sid))
    return out

def build_articles():
    topics = article_topics()
    arts = []
    idx = 0
    for ti, (tid, tname, ten) in enumerate(ARTICLE_TYPES):
        for n0, _t in enumerate(topics):
            n = (n0 + ti * 37) % len(topics)
            fid, fname, sname, v, apps, sid = topics[n]
            idx += 1
            r = Rand("art", tid, fid, sid)
            pattern = ART_TITLE[tid][n % len(ART_TITLE[tid])]
            if pattern.count("%s") == 2:
                app = apps[n % len(apps)]
                title = pattern % (sname, app)
            elif pattern.count("%s") == 3:
                other = r.pick(["传统相控方案", "线性方案", "工频方案", "进口机型"])
                title = pattern % (sname, other, r.pick(["效率", "成本", "维护"]))
            else:
                title = pattern % sname
            arts.append(dict(id=idx, type=tid, type_name=tname, type_en=ten,
                             topic=sname, family=fid, family_name=fname, v=v, apps=apps,
                             slug="%s-%03d" % (tid, n0 + 1), title=title,
                             views=r.num(120, 9800)))
    return arts

def article_page(a, products, seed=""):
    r = Rand(a["slug"], "ap", seed)
    d = FAM[a["family"]]
    sname = a["topic"]; app = a["apps"][r.num(0, len(a["apps"]) - 1)]
    spec_pool = [p for p in products if p["family"] == a["family"]][:200]
    p0 = spec_pool[(a["id"] * 7) % len(spec_pool)]
    v, i = fmt_v(p0["v"]), fmt_i(p0["i"])
    lead = ("%s 是%s里的典型品类。本文从工程现场出发，把%s的%s讲清楚，方便选型、验收与故障判断。" % (
        sname, a["family_name"], sname, a["type_name"].replace("指南", "判断依据").replace("解析", "实际表现")))
    from .artvar import V
    var = V[a["type"]]
    vi = r.num(0, len(var) - 1)
    vk1 = r.num(0, 2); vk3 = r.num(0, 2); vk4 = r.num(0, 2); vk5 = r.num(0, 2)
    secs = []
    for h, t in var[vi]:
        if t.count("%s") == 2:
            secs.append((h, t % (sname, app)))
        elif t.count("%s") == 1:
            secs.append((h, t % sname))
        else:
            secs.append((h, t))
    # 本文独有的参数要点（按代表机型）
    paras = []
    for k in ("额定输出电压", "额定输出电流", "额定输出功率", "稳压精度", "纹波（rms）", "效率"):
        paras.append((k, dict(product_specs(p0))[k]))

    # 差异化补充段
    kw_num = a["id"] * 7 + len(sname)
    load = 60 + kw_num % 30
    years = 1 + kw_num % 3
    payback = "%d.%d" % (1 + kw_num % 3, kw_num % 9)
    hrs = 5000 + (kw_num % 40) * 100
    v1 = [
      ("以一个 %s、%s 的 %s 项目做核算：按年运行 %d h、负载率 %d%% 计，效率每提升 1 个百分点，"
       "年节电约 %d kWh；若电价为 0.65 元/kWh，年节省约 %d 元，改造投资回收期约 %s 年。"),
      ("拿 %s（%s）放到 %s 现场估算：年运行 %d h、常用负载 %d%%，效率差 1 个点对应 %d kWh，"
       "折电费约 %d 元；按这个口径，设备差价通常 %s 年内被抹平。"),
      ("%s、%s 的 %s 工况，若年运行 %d h、平均负载率 %d%%，每 1 个效率点约等于 %d kWh/年、%d 元/年；"
       "这也是同类机型报价相差 20%% 时仍可能选贵的原因，回收期约 %s 年。"),
    ]
    extra1 = (v1[vk1]) % (
                  sname, "%s / %s" % (v, i), app, hrs, load,
                  int(hrs * 0.01), int(hrs * 0.01 * 0.65), payback)
    extra2 = ("现场记录：%s 在 %s 项目中，%s。这类问题的处理顺序通常是先看故障代码与录波，再分段测量，最后才动保护定值。" % (
        sname, app, r.pick([
            "投运首月出现过两次打火保护动作，检查为负载侧电极积灰导致，清理后未再复现",
            "带载运行时输出比空载低 1.2%，加装远端取样后恢复到 0.1% 以内",
            "夏季高温时段出现降额告警，增加柜顶排风后消失",
            "多柜并联时均流偏差达到 8%，把输出电缆改为等长等截面后降到 2.4%",
            "现场电网电压偏低 12%，调整变压器分接后输出恢复正常"])))
    t3 = [
      "采购与验收清单：确认额定电压/电流与负载峰值、核对纹波测试条件、索取保护定值表与出厂测试报告、明确通信协议与寄存器表、约定质保期与备件清单。五项写进技术协议，可避免到货后的争议。",
      "下单前把这五项写进协议：①额定值与峰值；②纹波与精度的测试条件；③保护定值表与出厂报告；④通信协议版本与点表；⑤质保期与备件。少写一项，验收时就多一轮扯皮。",
      "验收按五条走：核对铭牌与额定参数、复测纹波与稳压率、检查保护动作值与恢复时间、验证通信点位、清点随机资料与备件。全部合格再签收，比事后追责省事。",
    ]
    extra3 = t3[vk3]
    band = r.pick([("20 Hz–300 kHz", "AC 耦合"), ("DC–20 MHz", "同轴探头 + 带宽限制"), ("10 Hz–1 MHz", "差分探头 + 屏蔽盒")])
    t4 = [
      "测量口径：测纹波时把示波器带宽限制在 %s，用 %s 取点，探头地线不超过 5 cm，在额定输出与 %d%% 负载两个工况各测一次；测稳压率时先固定负载、把输入电压从 −10%% 拉到 +10%%，记录 30 s 内的最大偏移；测稳流率则固定电压、把负载从 %d%% 阶跃到 100%%。三次测量都应在预热 30 min 后进行。",
      "怎么测才算数：带宽设到 %s、探头用 %s、地线压到 5 cm 以内，先做额定点、再做 %d%% 点；随后把输入电压上下各拉 10%% 看稳压率，把负载从 %d%% 跳到满载看恢复时间。冷机数据不作准，预热 30 min 后再记。",
      "测量方法是结论的一半：%s 带宽、%s、短地线，先测额定点再测 %d%% 点；稳压率看输入 ±10%% 的偏移，稳流率看 %d%%→100%% 的阶跃，全部在热机 30 min 后完成。",
    ]
    extra4 = (t4[vk4]) % (band[0], band[1], r.pick([50, 75, 100]), r.pick([50, 60, 80]))
    t5 = [
      "同类对比：同功率段内，%s 的差异主要体现在 %s。若现场 %s，选型时应把这一项写入技术协议，而不是只比较价格与体积；这一项造成的返工成本往往是差价的 2–3 倍。",
      "横向看，%s 与同功率竞品的分水岭在 %s。%s 的现场，恰恰最吃这一项；谈价时先谈验收条款，比先谈折扣划算。",
      "%s 的对比要点不在彩页，而在 %s。%s 时若这一项不达标，后期只能靠外置设备补救，代价更高。",
    ]
    extra5 = (t5[vk5]) % (sname, r.pick(["轻载效率、纹波本底与保护速度", "过载能力、散热余量与防护等级", "通信接口完整度与故障录波能力"]),
                  r.pick(["长期 30% 以下轻载运行", "环境温度常年高于 40 ℃", "存在频繁的负载冲击", "需要接入 MES 做数据追溯"]))

    pj = "；".join("%s %s" % (k, v) for k, v in paras)
    pw = ["%s 的典型参数为：%s。同系列选型可以此为基准上下浮动。",
          "以 %s 为例：%s。参数带条件才可比，脱离负载与温度的数值没有意义。",
          "参考机型 %s：%s。同一系列的差异通常只体现在电流档位与接口配置上。"][r.num(0, 2)] % (p0["model"], pj)
    secs = secs[:1] + [("参数基准", pw),
                       ("现场核算与记录", extra1 + " " + extra2), ("测量与判据", extra4),
                       ("同类产品对比", extra5)] + secs[1:] + [("采购与验收", extra3)]

    faqs = [(("%s 的交货期多久？" % sname), "标准机型 15–25 个工作日，定制电压或防护等级 30–45 个工作日，含出厂测试与资料。"),
            (("%s 可以按现场工况定制吗？" % sname), "可以。提供负载类型、电压电流曲线、环境条件与安装空间，我们出具技术方案与选型计算书。")]
    return dict(lead=lead, sections=secs, faqs=faqs, product=p0)

def article_titles_meta(a):
    return a["title"]
