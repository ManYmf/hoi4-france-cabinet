"""Bilingual decisions and status readout for the historical cabinets."""

from campaigns import TREES
from diplomacy import SPONSORS
from engine import block, cond, eq, flag, mod_active, neg, off, on, oneof, seq, setv
from national import h
from panel import agency_buttons
from research import CATALOGUE, SLOTS, labels
from world import CONTROLS

ROUTES = {
    "USA": ("美国 · 新政与战时工业", "United States · New Deal and mobilization"),
    "SOV": ("苏联 · 五年计划与卫国战争", "Soviet Union · Five-year plans and defense"),
    "CHI": ("国民政府 · 整军、内迁与援华", "Nationalist China · Reform and inland industry"),
    "PRC": ("中共 · 陕北建设与联合抗战", "Communist China · Base development and the united front"),
    "JAP": ("日本 · 内阁更替与南进", "Japan · Cabinet changes and the southern route"),
    "ENG": ("英国 · 本土防御与英联邦", "Britain · Home defense and the Commonwealth"),
}
TEXT = {
    "CHI_the_soviet_volunteer_group": "CHI_the_soviet_volunteer_group_focus",
    "uk_industrial_focus": "industrial_effort",
    "uk_extra_tech_slot": "extra_tech_slot",
}
# First matching row wins. The calendar is descriptive. The shared day
# handler uses the actual diplomatic situation, even outside these phases.
OUTLOOK = {
    "USA": [
        (
            "has_war = yes",
            "战时工业与两洋补给。保留原有产线，优先利用新增军工。",
            "Wartime industry and two-ocean supply. Existing lines stay in place.",
        ),
        (
            "NOT = { date < 1940.6.1 }",
            "推动动员、两洋海军和援助法案。参战还要看菲律宾与英国的战况和盟约。",
            "Mobilization, the two-ocean navy and aid legislation. War entry depends on the Philippines, Britain and existing ties.",
        ),
        (
            "",
            "以新政和科研为先，国会支持不足时尝试游说。孤立法案须由原版国策或事件解除。",
            "New Deal and research first. Lobby for congressional support. Native focuses or events must lift isolation.",
        ),
    ],
    "SOV": [
        (
            "has_war_with = GER",
            "优先战时动员和恢复项目，东部核心区继续安排工业。",
            "Prioritize wartime mobilization and recovery. Continue building on eastern cores.",
        ),
        (
            "NOT = { date < 1940.3.13 }",
            "推进工业与军改。对德战争取决于局势，内阁不会主动对德宣战。",
            "Industry and reforms. The cabinet does not initiate war with Germany.",
        ),
        (
            "NOT = { date < 1939.8.23 }",
            "优先处理边境交涉。1939 年 11 月底起，芬兰交涉失败且目标有效时可能开战。",
            "Border negotiations. From late November 1939 a valid goal after failed negotiations can lead to war with Finland.",
        ),
        (
            "",
            "中央路线与五年计划并行安排。清洗事件仍需你做选择。",
            "Balance the Centre path and five-year plans. You decide how to respond to purge events.",
        ),
    ],
    "CHI": [
        (
            "has_war_with = JAP",
            "优先抗战、工业内迁与外援。整军国策落地后，每轮原版整军决议需 75 陆军经验。",
            "Prioritize resistance, relocation and aid. After Army Reform each reform decision costs 75 army XP.",
        ),
        (
            "",
            "先扩科研、整军和准备联合抗战。不会为赶时间主动对日宣战。",
            "Expand research, reform and prepare the united front. The timetable alone never starts war with Japan.",
        ),
    ],
    "PRC": [
        (
            "NOT = { date < 1942.1.1 }",
            "筹备整风与后期建设。核心州饱和时，建设与政治同时开启可尝试扩槽。",
            "Rectification and development. Enable both construction and politics to seek extra slots on full cores.",
        ),
        (
            "has_war_with = JAP",
            "优先抗战和军委路线。1940 年 6 月起检查百团大战国策条件。",
            "Prioritize resistance and the commission path. Check the Hundred Regiments focus from June 1940.",
        ),
        (
            "",
            "建设陕北，准备联合抗战。只有盟友在遭受进攻时才考虑支援参战。",
            "Develop the base area and prepare for united resistance. War entry requires an ally under attack.",
        ),
    ],
    "JAP": [
        (
            "has_war_with = USA",
            "优先战时体制和海运。现有舰艇订单与舰队调动留给你。",
            "Prioritize wartime organization and shipping. You handle existing ship orders and fleet movements.",
        ),
        (
            "NOT = { date < 1943.1.1 }",
            "继续工业和海运。南进的额外自动宣战窗口已结束。",
            "Continue industry and shipping. The additional automatic declaration window has closed.",
        ),
        (
            "NOT = { date < 1940.8.1 }",
            "检查印度支那、暹罗和南进条件。南进国策需要海军派达到「有影响力」，参战另需有效目标。",
            "Check Indochina, Siam and the southern route. The naval faction must be influential. A declaration also requires a valid goal.",
        ),
        (
            "has_war_with = CHI",
            "准备南进。理研需 35 座民厂，目前 [?num_of_civilian_factories|0] 座。1938 年起可为此追加最多 3 座民厂。内阁与派系事件由你选择。",
            "RIKEN requires 35 civilian factories. Current total [?num_of_civilian_factories|0]. Up to 3 extra orders from 1938. You handle cabinet and faction events.",
        ),
        (
            "",
            "先整顿内阁，1937 年春后检查华北国策。二二六事件请沿史实处理。",
            "Cabinet reform and the North China focus from spring 1937. Follow the historical February incident outcome.",
        ),
    ],
    "ENG": [
        (
            "has_war = yes",
            "优先本土防御、空军工业和护航，后续转向英联邦与海外建设。",
            "Home defense, air industry and escorts first, followed by Commonwealth and overseas projects.",
        ),
        (
            "NOT = { date < 1939.1.1 }",
            "推进重整军备。若波兰遭德国进攻，参战需有保障或同盟关系。",
            "Rearmament. Responding to a German attack on Poland requires a guarantee or alliance.",
        ),
        (
            "",
            "先安排工业和额外科研槽，保留民主路线。退位危机等原版事件由你决定。",
            "Industry and the extra research slot first. Stay democratic and handle the abdication crisis.",
        ),
    ],
}
DESC = {
    "focus": (
        "国策",
        "National focuses",
        "按国策原始天数计时，每天支付 1 政治点，完成后调用原版奖励。手动国策有进度时托管等待。",
        "Pay 1 PP per eligible day. Native rewards fire after the required duration. Manual focus progress takes priority.",
    ),
    "science": (
        "科研",
        "Research",
        "只使用未被手动研究占用的槽位。进度按科技分别记录，不会出现在原版科研栏。",
        "Uses slots left by manual projects. Each project has a separate clock outside the vanilla research screen.",
    ),
    "build": (
        "建设",
        "Construction",
        "在核心地区排队，战时优先军工。国共用完槽位后，若政治托管也已开启，可升基建并按原版决议增加槽位。",
        "Append factories on cores. Wartime favors military factories. Both Chinese programs can develop infrastructure and unlock building slots when politics is enabled.",
    ),
    "lines": (
        "军工生产",
        "Military production",
        "为新增空闲军工补充产线，早期有合适机型时才安排飞机。手调的旧产线保持原样。",
        "Open lines on spare new capacity. Use validated early aircraft. Existing lines stay intact.",
    ),
    "docks": (
        "船坞补单",
        "Naval orders",
        "只用空闲船坞。已申请运输船 [?fcb_convoys|0] 批，每批 10 艘。美英日苏有合适开局设计时可追加驱逐舰，每批 3 艘，已申请 [?fcb_escorts|0] 批。暂停不撤销订单。重开可重试未确认的订单。",
        "Use idle yards only. Requested [?fcb_convoys|0] convoy batches of 10. The US, UK, Japan and USSR may order destroyers in batches of 3 using starting models. Requested [?fcb_escorts|0] batches. Pausing keeps orders. Re-enable to resume after an unconfirmed request.",
    ),
    "politics": (
        "政治与决议",
        "Cabinet and decisions",
        "处理经济法、顾问和首期战争债券。战时人力不足会逐级上调征兵，最高到广泛征兵。美国游说按日花费政治点，国民政府整军每次花费 75 陆军经验。",
        "Handles economic laws, advisers and the first war bond issue. Wartime shortages can raise recruitment up to Extensive Conscription. US lobbying uses daily PP. Each Chinese army reform consumes 75 army XP.",
    ),
    "foreign": (
        "关键外交与参战",
        "Major diplomacy and war entry",
        "可推进卢沟桥、南进、芬兰交涉等国策，有对应目标或盟约时可能自动参战。关闭后停止此类新操作，已触发的事件仍由原版继续处理。",
        "Allows historical escalations and conditional war entry. Turning this off blocks new actions of this kind. Events and wars already triggered continue.",
    ),
    "contacts": (
        "外援联络",
        "Foreign aid outreach",
        "当前联络  [ROOT.GetHcbSponsor]　共启动 [?fcb_visits|0] 次。按国策需要向苏、英、美改善关系，每次启动花费 10 政治点，另按原版扣日费。每次最多 45 天，不签约、不参战。手动改善关系前请暂停本项。",
        "Current contact   [ROOT.GetHcbSponsor]   Starts [?fcb_visits|0]. Improve relations with the USSR, UK or US for aid focuses. Each launch costs 10 PP plus native daily upkeep for up to 45 days. No treaties or war entry. Pause before improving relations manually.",
    ),
}


# Show the counter that matters to the current country rather than requiring
# players to trace an idle focus back to a particular branch of the tree.
INDICATORS = {
    "USA": (
        "众议院 [?representatives_support|0]/[?representatives_total|0]　参议院 [?senators_support|0]/[?senators_total|0]　战争支持度 [?has_war_support|%0]",
        "House [?representatives_support|0]/[?representatives_total|0]   Senate [?senators_support|0]/[?senators_total|0]   War support [?has_war_support|%0]",
    ),
    "SOV": (
        "[ROOT.GetHcbParanoia]　战争支持度 [?has_war_support|%0]　工厂 [?num_of_factories|0]",
        "[ROOT.GetHcbParanoia]   War support [?has_war_support|%0]   Factories [?num_of_factories|0]",
    ),
    "CHI": (
        "整军所需陆军经验 [?army_experience|0]/75　工厂 [?num_of_factories|0]/75\n对我国好感  苏 [?SOV.opinion@CHI|+0]  英 [?ENG.opinion@CHI|+0]  美 [?USA.opinion@CHI|+0]。外援通常要求 75 或盟约关系。",
        "Army reform XP [?army_experience|0]/75   Factories [?num_of_factories|0]/75\nOpinion of us   USSR [?SOV.opinion@CHI|+0]   UK [?ENG.opinion@CHI|+0]   US [?USA.opinion@CHI|+0]. Support usually needs 75 or a faction tie.",
    ),
    "PRC": (
        "医科大学所需工厂 [?num_of_factories|0]/35　苏联对我国好感 [?SOV.opinion@PRC|+0]\n苏援通常要求好感 75 或盟约关系。等待国策时仍继续科研与建设。",
        "Medical university factories [?num_of_factories|0]/35   Soviet opinion [?SOV.opinion@PRC|+0]\nSoviet support usually needs 75 or a faction tie. Focus waits allow research and construction to continue.",
    ),
    "JAP": (
        "南进的海军派条件  [ROOT.GetHcbNavy]　战争支持度 [?has_war_support|%0]",
        "Naval faction check for the southern route   [ROOT.GetHcbNavy]   War support [?has_war_support|%0]",
    ),
    "ENG": (
        "全球紧张度 [?global.threat|%0]　战争支持度 [?has_war_support|%0]　空闲船坞 [?num_of_available_naval_factories|0]",
        "World tension [?global.threat|%0]   War support [?has_war_support|%0]   Idle dockyards [?num_of_available_naval_factories|0]",
    ),
}


def panel(agenda, tech):
    translations = {"simp_chinese": {}, "english": {}}
    selectors, buttons = [], []
    allowed = block("allowed", oneof(["original_tag = " + t for t in TREES]))

    def loc(key, cn, en):
        for table, value in zip(translations.values(), (cn, en), strict=True):
            if key in table or '"' in value:
                raise ValueError(key)
            table[key] = value.replace("\n", "\\n")

    def selector(name, choices, fallback):
        selectors.append(
            block(
                "defined_text",
                "name = GetHcb" + name,
                *(
                    block("text", block("trigger", test), "localization_key = " + label)
                    for test, label in choices
                ),
                block("text", "localization_key = " + fallback),
            )
        )

    def button(name, priority, icon, visible, action, title, desc, gate="always = yes"):
        key = "hcb_" + name
        loc(key, *title)
        loc(
            key + "_desc",
            *(
                s.replace("普通法国特工", "普通本国特工").replace(
                    "French operatives", "domestic operatives"
                )
                for s in desc
            ),
        )
        buttons.append(
            block(
                key,
                "icon = generic_" + icon,
                "cost = 0",
                f"priority = {priority}",
                "fire_only_once = no",
                allowed,
                block("visible", h("player"), visible),
                block("available", gate),
                block(
                    "complete_effect",
                    block("hidden_effect", action),
                    "custom_effect_tooltip = " + key + "_desc",
                ),
                "ai_will_do = { factor = 0 }",
            )
        )

    loc("hcb_cabinet", "史实内政托管 · 1936–1944", "Historical cabinet · 1936–1944")
    loc(
        "hcb_cabinet_desc",
        "§Y[ROOT.GetHcbRoute]§!\n[ROOT.GetHcbSummary]",
        "§Y[ROOT.GetHcbRoute]§!\n[ROOT.GetHcbSummary]",
    )
    for t, title in ROUTES.items():
        loc("hcb_route_" + t, *title)
    selector("Route", [("tag = " + t, "hcb_route_" + t) for t in TREES], "fcb_none")
    outlook = []
    for t, stages in OUTLOOK.items():
        for index, (condition, cn, en) in enumerate(stages):
            key = f"hcb_outlook_{t}_{index}"
            loc(key, cn, en)
            outlook.append((seq("tag = " + t, condition), key))
    selector("Outlook", outlook, "fcb_none")
    loc("hcb_sponsor_SOV", "苏联", "USSR")
    loc("hcb_sponsor_ENG", "英国", "United Kingdom")
    loc("hcb_sponsor_USA", "美国", "United States")
    selector(
        "Sponsor",
        [(eq("envoy", i), "hcb_sponsor_" + sponsor) for i, sponsor in enumerate(SPONSORS, 1)],
        "fcb_none",
    )
    loc("hcb_navy_ok", "§G已满足§!", "§GMet§!")
    loc("hcb_navy_wait", "§Y尚未满足§!", "§YPending§!")
    selector(
        "Navy",
        [("JAP_naval_faction_is_at_least_influential = yes", "hcb_navy_ok")],
        "hcb_navy_wait",
    )
    loc("hcb_paranoia_on", "偏执度 [?SOV_paranoia|0]", "Paranoia [?SOV_paranoia|0]")
    loc("hcb_paranoia_off", "偏执机制未启用", "Paranoia inactive")
    selector(
        "Paranoia",
        [("has_country_flag = SOV_paranoia_system_active_flag", "hcb_paranoia_on")],
        "hcb_paranoia_off",
    )
    for t, values in INDICATORS.items():
        loc("hcb_indicators_" + t, *values)
    selector("Indicators", [("tag = " + t, "hcb_indicators_" + t) for t in TREES], "fcb_none")
    selector(
        "Focus",
        [
            (seq("tag = " + t, eq("work", entry.index)), TEXT.get(entry.name, entry.name))
            for t, route in agenda.items()
            for entry in route.values()
        ],
        "fcb_none",
    )
    display = labels(tech)
    for i in range(1, SLOTS + 1):
        selector(
            "Lab" + str(i),
            [(eq("task" + str(i), j), display[k]) for j, k in enumerate(CATALOGUE, 1)],
            "fcb_none",
        )

    loc(
        "hcb_intro",
        "选择托管范围。你负责指挥部队、处理原版弹窗和贸易。开启前请先完成正在手动进行的情报项目。",
        "Select a preset. You control units, event choices and trade. Finish any manual agency project before starting.",
    )
    loc(
        "hcb_idle",
        "托管已暂停，已下达的订单继续执行。",
        "Paused. Orders already placed remain in the game.",
    )
    loc(
        "hcb_invalid",
        "当前政体、独立状态或国策路线不符合史实托管条件。",
        "The current government, independence status or political branch is outside this program.",
    )
    loc(
        "hcb_run",
        "§G运行中§!   [ROOT.GetHcbStage]   [ROOT.GetHcbStatus]\n国策  §Y[ROOT.GetHcbFocus]§!  [?fcb_days|0]/[?fcb_span|0] 天  完成 [?fcb_fcount|0] 项\n科研  托管 [?fcb_labs|0] 槽  手动 [?fcb_manual_labs|0] 槽  完成 [?fcb_rcount|0] 项\n建设下单  民厂 [?fcb_civs|0]  军厂 [?fcb_mils|0]  新产线 [?fcb_lines|0]  运输船 [?fcb_convoys|0] 批\n国策支出 [?fcb_spent_days|0] 点   政策支出 [?fcb_paid|0] 点   [ROOT.GetHcbForeign]\n[ROOT.GetFcbAgency]",
        "§GRunning§!   [ROOT.GetHcbStage]   [ROOT.GetHcbStatus]\nFocus  §Y[ROOT.GetHcbFocus]§!  [?fcb_days|0]/[?fcb_span|0] days  [?fcb_fcount|0] done\nResearch  [?fcb_labs|0] managed  [?fcb_manual_labs|0] manual  [?fcb_rcount|0] done\nOrders  [?fcb_civs|0] CIV  [?fcb_mils|0] MIL  [?fcb_lines|0] lines  [?fcb_convoys|0] convoy batches\nFocus [?fcb_spent_days|0] PP   Policies [?fcb_paid|0] PP   [ROOT.GetHcbForeign]\n[ROOT.GetFcbAgency]",
    )
    selector(
        "Summary",
        [
            ("hcb_eligible = no", "hcb_invalid"),
            (flag("running"), "hcb_run"),
            (flag("initialized"), "hcb_idle"),
        ],
        "hcb_intro",
    )
    loc("hcb_war", "战时", "At war")
    loc("hcb_peace", "和平时期", "At peace")
    loc("hcb_late", "后期运营", "Late campaign")
    selector(
        "Stage",
        [("NOT = { date < 1945.1.1 }", "hcb_late"), ("has_war = yes", "hcb_war")],
        "hcb_peace",
    )
    loc("hcb_war_on", "§Y允许史实参战§!", "§YWar entry enabled§!")
    loc("hcb_war_off", "参战由你决定", "Manual war entry")
    selector("Foreign", [(flag("off_foreign"), "hcb_war_off")], "hcb_war_on")
    conditions = [
        (
            oneof(
                [flag(k + "_error") for k in ("focus", "science", "policy", "agency", "recruit")]
            ),
            "§R有模块执行失败，已暂停该项§!",
            "§REffect unconfirmed. A module paused.§!",
        ),
        (
            seq(mod_active("docks"), flag("dock_error")),
            "未确认船坞占用，已暂停驱逐舰补单",
            "Yard allocation unconfirmed. Escort orders paused.",
        ),
        (
            seq(mod_active("docks"), flag("dock_review")),
            "等待屏卫舰交付，暂缓驱逐舰补单",
            "Waiting for screen ship output. Escort orders on hold.",
        ),
        (flag("off_focus"), "国策由你管理", "Manual focuses"),
        (eq("current_status", 4), "手动国策优先", "Manual focus in progress"),
        (eq("current_status", 2), "等待政治点", "Waiting for PP"),
        (eq("current_status", 3), "等待符合条件的国策", "Waiting for an eligible focus"),
    ]
    status = []
    for n, (test, cn, en) in enumerate(conditions):
        key = f"hcb_status_{n}"
        loc(key, cn, en)
        status.append((test, key))
    loc("hcb_ok", "正常推进", "On schedule")
    selector("Status", status, "hcb_ok")
    first = neg(flag("initialized"))
    started = flag("running")
    button(
        "start",
        115,
        "civil_support",
        first,
        h("start"),
        ("一键史实托管 · 含自动参战", "Full cabinet · automatic war entry"),
        (
            "接手国策、科研、建设、生产、政治和情报。§Y允许按条件触发外交事件及战争。§! 原版弹窗仍需你选择，贸易建议开启自动进口。",
            "Manage focuses, research, construction, production, politics and intelligence. §YCan trigger diplomatic events and wars.§! You handle pop-ups and trade.",
        ),
        h("eligible"),
    )
    button(
        "domestic",
        114,
        "industry",
        first,
        seq(h("start"), on("off_foreign")),
        ("内政托管 · 参战由我", "Domestic cabinet · manual war entry"),
        (
            "托管内政和情报，国共另开外援联络。跳过关键外交国策与脚本参战。其他国家、原版事件和已生效的盟约仍可能让你卷入战争。",
            "Manage domestic affairs and intelligence, including Chinese aid outreach. Skip major diplomacy focuses and direct war entry. Other countries, events and existing commitments can still bring you into war.",
        ),
        h("eligible"),
    )
    button(
        "light",
        113,
        "construction",
        first,
        h("light"),
        ("只托管国策、科研和建设", "Focus, research and construction only"),
        (
            "重大外交与参战、政治、生产和情报交给你。可随时展开设置开启其他模块。",
            "Keep major diplomacy, politics, production and intelligence under manual control. Enable more in settings.",
        ),
        h("eligible"),
    )
    button(
        "pause",
        111,
        "civil_support",
        started,
        seq(h("pause"), off("expanded")),
        ("暂停全部托管", "Pause cabinet"),
        (
            "暂停计时、释放情报民厂并保留进度。已生效的决议、订单与战争不会撤销。",
            "Pause timers, release agency factories and retain progress. Existing orders, decisions and wars continue.",
        ),
    )
    rebase = cond(
        "num_of_military_factories > fcb_demand", setv("demand", "num_of_military_factories")
    )
    button(
        "resume",
        111,
        "civil_support",
        seq(flag("initialized"), neg(started)),
        seq(rebase, on("running")),
        ("恢复上次设置", "Resume cabinet"),
        (
            "继续此前的模块设置和项目进度。暂停期间新增的军工留给你分配。",
            "Resume enabled modules and saved clocks. Factories gained while paused remain yours to allocate.",
        ),
        h("eligible"),
    )

    for opened in (False, True):
        button(
            "fold" if opened else "expand",
            110,
            "construction",
            seq(started, flag("expanded") if opened else neg(flag("expanded"))),
            off("expanded") if opened else on("expanded"),
            ("收起设置", "Hide settings")
            if opened
            else ("分项设置与科研明细", "Settings and research details"),
            (
                "控制各项托管、参战权限、政治点预留和情报局。",
                "Adjust modules, war entry, PP reserve and agency.",
            ),
        )
    full = seq(started, flag("expanded"))
    for i, k in enumerate(CONTROLS):
        cn, en, tip, en_tip = DESC[k]
        for enable in (False, True):
            visible = seq(full, flag("off_" + k) if enable else mod_active(k))
            action = off("off_" + k) if enable else on("off_" + k)
            if enable and k in ("science", "politics", "focus"):
                action = seq(action, off(("policy" if k == "politics" else k) + "_error"))
            if k == "focus" and not enable:
                action = seq(action, h("release_focus"))
            if k == "science" and not enable:
                action = seq(
                    action, setv("labs"), *(setv("task" + str(j)) for j in range(1, SLOTS + 1))
                )
            if k == "lines" and enable:
                action = seq(rebase, action)
            if k == "docks":
                action = seq(
                    action,
                    off("dock_error" if enable else "dock_pending"),
                    off("dock_review"),
                    off("dock_retry"),
                )
            if k == "contacts":
                visible = seq(visible, "OR = { tag = CHI tag = PRC }")
                if not enable:
                    action = seq(action, h("end_contacts"))
            title = (
                ("§g关§!   开启" + cn, "§gOFF§!   Enable " + en)
                if enable
                else ("§G开§!   暂停" + cn, "§GON§!   Pause " + en)
            )
            button(
                ("enable_" if enable else "disable_") + k,
                108 - i,
                "civil_support",
                visible,
                action,
                title,
                (tip, en_tip),
            )
    for reserve in (True, False):
        button(
            "reserve" if reserve else "spend",
            100,
            "civil_support",
            seq(full, neg(flag("reserve")) if reserve else flag("reserve")),
            on("reserve") if reserve else off("reserve"),
            ("预留 150 政治点", "Keep 150 PP in reserve")
            if reserve
            else ("取消政治点预留", "Release PP reserve"),
            (
                "约束顾问、经济法及专项决议的启动。国策日耗和已执行的决议不受影响。",
                "Applies to cabinet purchases and starting decisions. Focus days and ongoing decisions keep their existing costs.",
            ),
        )
    agency_buttons(button, full)
    button(
        "roadmap",
        109,
        "civil_support",
        full,
        "hidden_effect = { }",
        ("查看本阶段计划与参战权限", "Current plan and war entry"),
        (
            "§Y[ROOT.GetHcbRoute]§!   [ROOT.GetHcbStage]\n[ROOT.GetHcbOutlook]\n[ROOT.GetHcbIndicators]\n[ROOT.GetHcbForeign]   脚本直接参战 [?fcb_entries|0] 次\n仅供参考，关闭的模块不会运行。原版事件引发的战争不计入次数。",
            "§Y[ROOT.GetHcbRoute]§!   [ROOT.GetHcbStage]\n[ROOT.GetHcbOutlook]\n[ROOT.GetHcbIndicators]\n[ROOT.GetHcbForeign]   Direct entries [?fcb_entries|0]\nGuidance only. Disabled modules stay off. Wars triggered by native events are excluded.",
        ),
        "always = no",
    )
    details = "\n".join(f"{i}    [ROOT.GetHcbLab{i}]" for i in range(1, SLOTS + 1))
    button(
        "research_details",
        90,
        "industry",
        seq(full, mod_active("science")),
        "hidden_effect = { }",
        ("查看托管科研清单", "Inspect research slots"),
        ("当前分配（悬停查看）\n" + details, "Current assignment (hover)\n" + details),
        "always = no",
    )
    cat = block(
        "hcb_cabinet",
        "icon = generic_political_actions",
        "priority = 100",
        allowed,
        block("visible", h("player")),
    )
    text = {
        lang: "".join(" " + k + ':0 "' + v + '"\n' for k, v in table.items())
        for lang, table in translations.items()
    }
    return cat, block("hcb_cabinet", *buttons), seq(*selectors), text
