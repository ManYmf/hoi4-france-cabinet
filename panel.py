"""A decision category is the only interface. No replacement of vanilla GUI."""

from engine import (
    block,
    call,
    cond,
    eq,
    flag,
    mod_active,
    msg,
    neg,
    off,
    on,
    oneof,
    seq,
    setv,
)
from plan import FOCI, RESEARCH, ROUTE, TECH_LABELS

CATEGORY = "fcb_cabinet"
VISIBLE = seq("original_tag = FRA", "tag = FRA", "is_ai = no", "has_focus_tree = french_focus")


def panel():
    strings = {"simp_chinese": {}, "english": {}}
    texts = []
    btn = []

    def loc(key, cn, en):
        for lang, s in zip(strings, (cn, en), strict=True):
            assert '"' not in s and key not in strings[lang], key
            strings[lang][key] = s.replace("\n", "\\n")

    def selector(key, parts, fallback):
        texts.append(
            block(
                "defined_text",
                "name = GetFcb" + key,
                *(
                    block("text", block("trigger", test), "localization_key = " + lk)
                    for test, lk in parts
                ),
                block("text", "localization_key = " + fallback),
            )
        )

    def button(name, priority, icon, visible, action, title, desc, gate="always = yes"):
        key = "fcb_" + name
        loc(key, *title)
        loc(key + "_desc", *desc)
        btn.append(
            block(
                key,
                "icon = generic_" + icon,
                "cost = 0",
                "priority = " + str(priority),
                "fire_only_once = no",
                "allowed = { original_tag = FRA }",
                block("visible", visible),
                block("available", gate),
                block(
                    "complete_effect",
                    block("hidden_effect", action),
                    "custom_effect_tooltip = " + key + "_desc",
                ),
                "ai_will_do = { factor = 0 }",
            )
        )

    loc(CATEGORY, "法国内政托管", "France Cabinet")
    loc(CATEGORY + "_desc", "[ROOT.GetFcbSummary]", "[ROOT.GetFcbSummary]")
    loc(
        "fcb_intro",
        "§Y1936 · 民主法国§!   选择下方一种模式。托管只在时间流动时工作。贸易请在原版贸易页开启“自动进口”，建议起步预算 2 座民工。\\n§g国策与科研使用独立计时。原版可能仍有空闲提醒。请使用非铁人单人新档。§!",
        "§Y1936 · Democratic France§!  Choose a mode below and unpause. Turn on Automatic Importing in Trade separately. Start with a budget of 2 civilian factories.\\n§gScripted focus and research timers do not fill vanilla slots. Use a non-Ironman single-player save.§!",
    )
    loc(
        "fcb_idle",
        "§Y托管已暂停§!   已运行 [?fcb_heartbeat|0] 天。重新启动可保留进度，原版队列会继续。",
        "§YPaused§!  [?fcb_heartbeat|0] days run. Progress is retained. Existing vanilla queues keep running.",
    )
    loc(
        "fcb_running_summary",
        "§G运行中§!  第 [?fcb_heartbeat|0] 天    [ROOT.GetFcbStatus]\\n国策   §Y[ROOT.GetFcbFocus]§!   [?fcb_days|0]/70 天    已完成 [?fcb_fcount|0] 项\\n科研   托管 [?fcb_labs|0] 槽   手动 [?fcb_manual_labs|0] 槽   已完成 [?fcb_rcount|0] 项\\n建设下单 [?fcb_orders|0] 次    新增产线 [?fcb_lines|0] 条    航空决议 [?fcb_flight|0]/5\\n政策支出 [?fcb_paid|0] 点    国策支出 [?fcb_spent_days|0] 点\\n§g在下方展开分项设置可暂停单项或查看科研。贸易页请开启自动进口。§!",
        "§GRunning§!  Day [?fcb_heartbeat|0]    [ROOT.GetFcbStatus]\\nFocus   §Y[ROOT.GetFcbFocus]§!   [?fcb_days|0]/70 days   [?fcb_fcount|0] done\\nResearch   [?fcb_labs|0] managed   [?fcb_manual_labs|0] manual   [?fcb_rcount|0] done\\nOrders [?fcb_orders|0]   New lines [?fcb_lines|0]   Aviation [?fcb_flight|0]/5\\nPolicies [?fcb_paid|0] PP   Focus [?fcb_spent_days|0] PP\\n§gExpand settings to manage modules and view research. Enable Automatic Importing in Trade.§!",
    )
    selector(
        "Summary",
        [(flag("running"), "fcb_running_summary"), (flag("initialized"), "fcb_idle")],
        "fcb_intro",
    )
    loc("fcb_none", "—", "—")
    selector("Focus", [(eq("work", i), FOCI[k]) for i, k in enumerate(ROUTE, 1)], "fcb_none")
    for i in range(1, 6):
        selector(
            "Lab" + str(i),
            [(eq("task" + str(i), j), TECH_LABELS.get(t, t)) for j, t in enumerate(RESEARCH, 1)],
            "fcb_none",
        )
    status = [
        (
            oneof([flag(k + "_error") for k in ("policy", "focus", "science")]),
            "§R有模块未确认结果，已停该项§!",
            "§RUnconfirmed effect. Module paused.§!",
        ),
        (flag("off_focus"), "国策由你管理", "Manual focus"),
        ("fcb_route_ok = no", "路线冲突，国策已让权", "Incompatible focus branch"),
        (eq("current_status", 4), "等待手动国策", "Waiting for manual focus"),
        (eq("current_status", 2), "等待政治点", "Waiting for PP"),
        (eq("current_status", 3), "路线完毕或待解锁", "Plan complete or blocked"),
        (eq("current_status", 5), "国策日费由当日收入支付", "Daily income covers focus cost"),
        (flag("fast"), "军改优先", "Early reform"),
    ]
    entries = []
    for i, (trigger, cn, en) in enumerate(status):
        lk = "fcb_state_" + str(i)
        loc(lk, cn, en)
        entries.append((trigger, lk))
    loc("fcb_normal", "均衡路线", "Balanced route")
    selector("Status", entries, "fcb_normal")
    fulltip = (
        "按人民阵线和英法合作路线，托管国策、科研、政治、建设和新增产线。国策每计时一天扣 1 政治点，每项 70 天。科研按未手选的槽位独立计时。分项设置可禁用对英结盟。战斗、征兵和事件由你决定。",
        "Enables focus, research, politics, construction and new lines. Follows the Popular Front and Britain. Each focus takes 70 days at 1 PP per day. Research uses idle capacity. You can disable the British alignment focus. You keep command, recruitment and events.",
    )
    limitedtip = (
        "只管顾问、动员、经济决议、军工建设和新增产线。国策和科研完全交给你。你还可以分别关闭其余模块。",
        "Manages advisors, mobilization, economic decisions, factory orders and new lines. Leaves all focuses and research to you. Each module can be paused.",
    )
    first = neg(flag("initialized"))
    start = seq(call("init"), on("running"), msg("Cabinet started"))
    button(
        "start",
        110,
        "civil_support",
        first,
        start,
        ("一键托管 · 法国史实", "Start historical cabinet"),
        fulltip,
        seq(call("eligible"), call("route_ok")),
    )
    button(
        "light",
        109,
        "industry",
        first,
        seq(start, on("off_science"), on("off_focus")),
        ("只托管经济与生产", "Economy and production only"),
        limitedtip,
        call("eligible"),
    )
    # Don't turn a long pause into a wave of requests for capacity the player may have used.
    rebase = cond(
        "num_of_military_factories > fcb_demand", setv("demand", "num_of_military_factories")
    )
    button(
        "resume",
        108,
        "civil_support",
        seq(flag("initialized"), neg(flag("running"))),
        seq(rebase, on("running"), msg("Cabinet resumed")),
        ("恢复上次的托管设置", "Resume previous settings"),
        (
            "继续已开启的模块。已完成的国策、已下单的生产阶段和计时进度都会保留。",
            "Continue enabled modules, preserving timers, milestones and completed focuses.",
        ),
        call("eligible"),
    )
    button(
        "pause",
        108,
        "civil_support",
        flag("running"),
        seq(off("running"), off("expanded"), msg("Cabinet paused")),
        ("暂停全部托管", "Pause cabinet"),
        (
            "立即停止新增支出、下单和计时。已提交给游戏的建造、生产和决议不撤销。",
            "Stop new spending, orders and timers. Existing construction, lines and decisions remain in the game.",
        ),
    )
    for expanded in (False, True):
        button(
            "fold" if expanded else "expand",
            107,
            "construction",
            seq(flag("running"), flag("expanded") if expanded else neg(flag("expanded"))),
            off("expanded") if expanded else on("expanded"),
            ("收起分项设置", "Hide settings")
            if expanded
            else ("分项设置与科研明细", "Settings and research details"),
            (
                "查看或隐藏五个模块、政治点预留、对英结盟和国策顺序设置。",
                "Show or hide module switches, PP reserve, British alignment and focus order.",
            ),
        )
    options = [
        (
            "focus",
            "civil_support",
            "国策",
            "Focus",
            "余额或日收入够 1 点就支付当天国策费用。事件导致负点时仍会用日收入推进。手选普通国策时会等待。持续性国策请先暂停此项。",
            "Charges 1 PP if the balance or daily income covers it, including during event deficits. Waits for ordinary manual focuses. Pause before using a continuous focus.",
        ),
        (
            "science",
            "research",
            "科研",
            "Research",
            "每个空槽每天只分给一个项目。你可以正常手选研究。优先当年工业、电子和陆军通用科技，进度保存在托管中。",
            "Each idle slot gets one project per day. Manual research takes priority. Industrial, electronics and army technologies follow their historical years.",
        ),
        (
            "politics",
            "civil_support",
            "政治点支出",
            "Political purchases",
            "任用三名经济顾问，按战支持续检查动员法案。1938 年后且共产党支持率不超过 25% 才会废约。五区航空决议每项 50 点。国策日费单独计算。",
            "Hires up to three advisors. Upgrades mobilization when eligible. Revokes Matignon from 1938 if communist support is at most 25%. Regional decisions cost 50 PP each. Focus costs are separate.",
        ),
        (
            "build",
            "construction",
            "军工建设",
            "Construction",
            "优先在完全控制的高基建本土州建军工，正常消耗民工。你可以随时调整原版队列。",
            "Queues military factories in controlled French cores, favoring high infrastructure. Uses regular construction. You can reorder the queue.",
        ),
        (
            "lines",
            "industry",
            "新增产线",
            "New production lines",
            "按军工增量分批新建基础生产线，保留现有生产。已提交的工厂需求可能等到后续军工建成。手动换装和精细分配由你决定。",
            "Orders basic lines as capacity grows. Existing lines stay. Some requests may wait for future capacity. You control upgrades and fine allocation.",
        ),
    ]
    extra = "\\n" + "  /  ".join("[ROOT.GetFcbLab" + str(i) + "]" for i in range(1, 6))
    visible = seq(flag("running"), flag("expanded"))
    for priority, (k, icon, cn, en, cn2, en2) in enumerate(options):
        for pause in (True, False):
            action = on("off_" + k) if pause else off("off_" + k)
            if not pause and k in ("focus", "politics", "science"):
                action = seq(action, off(("policy" if k == "politics" else k) + "_error"))
            if k == "science" and pause:
                action = seq(
                    action,
                    setv("labs"),
                    setv("manual_labs"),
                    *(setv("task" + str(n)) for n in range(1, 6)),
                )
            if k == "lines" and not pause:
                action = seq(action, rebase)
            tag = ("disable_" if pause else "enable_") + k
            helptext = (cn2 + extra, en2 + extra) if k == "science" else (cn2, en2)
            button(
                tag,
                99 - priority,
                icon,
                seq(visible, mod_active(k) if pause else flag("off_" + k)),
                action,
                ("§G开§!   暂停" + cn, "§GON§!   Pause " + en)
                if pause
                else ("§g关§!   启用" + cn, "§gOFF§!   Enable " + en),
                helptext,
            )
    for pri, (key, ontext, offtext, tip) in enumerate(
        [
            (
                "reserve",
                ("为自己预留 150 政治点", "Reserve 150 PP"),
                ("取消 150 政治点预留", "Release 150 PP reserve"),
                (
                    "只限制顾问、法案和决议支出，不影响国策日费。",
                    "Applies to advisors, laws and decisions. Focus costs remain separate.",
                ),
            ),
            (
                "fast",
                ("切换为军改优先", "Prioritize reform"),
                ("切回均衡路线", "Return to balanced route"),
                (
                    "下一项起调整顺序。军改优先会把法郎贬值和开发本土排在军改之后。",
                    "Takes effect at the next selection. Schedules the franc and metropolitan investment after the reform.",
                ),
            ),
            (
                "no_uk",
                ("对英结盟由我决定", "Leave British alignment to me"),
                ("允许托管跟进英国", "Allow Go with Britain"),
                (
                    "限制“跟进英国”国策。若已推进此项，将放弃该项未完成进度。已加入的阵营不会改变。",
                    "Controls Go with Britain. Disabling it drops progress on that unfinished item. Existing membership does not change.",
                ),
            ),
        ]
    ):
        for enable in (True, False):
            button(
                ("set_" if enable else "unset_") + key,
                90 - pri,
                "civil_support",
                seq(visible, neg(flag(key)) if enable else flag(key)),
                on(key) if enable else off(key),
                ontext if enable else offtext,
                tip,
            )
    cat = block(
        CATEGORY,
        "icon = generic_political_actions",
        "priority = 100",
        "allowed = { original_tag = FRA }",
        block("visible", VISIBLE),
    )
    translations = {
        lang: "l_" + lang + ":\n" + "".join(" " + k + ':0 "' + v + '"\n' for k, v in kv.items())
        for lang, kv in strings.items()
    }
    return cat, block(CATEGORY, *btn), seq(*texts), translations
