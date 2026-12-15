"""Emit game-native triggers, effects and a France-only on_daily hook."""

from textwrap import indent

from plan import (
    FAST,
    FOCI,
    GATES,
    RESEARCH,
    ROUTE,
)


def seq(*s):
    return "\n".join(z.strip() for z in s if z and z.strip())


def block(name, *s):
    return name + " = {\n" + indent(seq(*s), "\t") + "\n}"


def cond(test, *body, kind="if"):
    return block(kind, block("limit", test), *body)


def cases(pairs):
    return seq(*(cond(t, b, kind="else_if" if i else "if") for i, (t, b) in enumerate(pairs)))


def oneof(lines):
    return lines[0] if len(lines) == 1 else block("OR", *lines)


def neg(c):
    return "NOT = { " + c + " }"


def eq(n, v):
    return f"check_variable = {{ fcb_{n} = {v} }}"


def add(n, v=1):
    return f"add_to_variable = {{ fcb_{n} = {v} }}"


def setv(n, v=0):
    return f"set_variable = {{ fcb_{n} = {v} }}"


def tm(n, v=0):
    return f"set_temp_variable = {{ fcb_{n} = {v} }}"


def flag(x):
    return "has_country_flag = fcb_" + x


def on(x):
    return "set_country_flag = fcb_" + x


def off(x):
    return "clr_country_flag = fcb_" + x


def cool(x, days):
    return f"set_country_flag = {{ flag = fcb_{x} value = 1 days = {days} }}"


def msg(text):
    return 'log = "FCB | ' + text + '"'


def fdone(x):
    return "has_completed_focus = " + x


def tech_done(x):
    return "has_tech = " + x


def researching(x):
    return "is_researching_technology = " + x


def mod_active(x):
    return neg(flag("off_" + x))


def call(x):
    return "fcb_" + x + " = yes"


ELIGIBLE = """tag = FRA
original_tag = FRA
is_ai = no
has_government = democratic
has_focus_tree = french_focus
has_capitulated = no
has_civil_war = no
is_subject = no
is_government_in_exile = no"""
ROUTE_GUARD = seq(
    *(
        neg(fdone("FRA_" + k))
        for k in [
            "revive_the_national_bloc",
            "invite_communist_ministers",
            "utilize_the_leagues",
            "confirm_eastern_commitments",
            "aggressive_focus",
            "firepower_kills",
            "france_leads",
        ]
    )
)


def daily():
    return block(
        "on_actions",
        block(
            "on_daily_FRA",
            block(
                "effect",
                cond(
                    flag("running"),
                    cond("fcb_eligible = yes", call("run_day")),
                    block(
                        "else",
                        call("agency_release"),
                        off("running"),
                        msg("Automatic stop. Country no longer eligible."),
                    ),
                ),
            ),
        ),
    )


def core():
    return seq(
        block(
            "fcb_init",
            cond(
                neg(flag("initialized")),
                on("initialized"),
                *(
                    setv(k)
                    for k in [
                        "work",
                        "days",
                        "spent_days",
                        "fcount",
                        "rcount",
                        "labs",
                        "orders",
                        "lines",
                        "batch",
                        "paid",
                        "flight",
                        "heartbeat",
                        "manual_labs",
                        "current_status",
                        "last_action",
                    ]
                ),
                *(setv("task" + str(i)) for i in range(1, 6)),
                setv("demand", "num_of_military_factories"),
                # A vanilla French 1936 start has 8 MIL, with 6 initially requested.
                cond(
                    "date < 1936.2.1\nnum_of_military_factories > 7\nnum_of_military_factories < 9",
                    setv("demand", 6),
                ),
            ),
        ),
        block(
            "fcb_run_day",
            add("heartbeat"),
            cond(seq(mod_active("focus"), call("route_ok")), call("focus_day")),
            cond(mod_active("science"), call("research_day")),
            cond(mod_active("politics"), call("politics_day")),
            cond(
                seq(mod_active("build"), neg(flag("construction_cooldown"))),
                call("construction_day"),
            ),
            cond(mod_active("lines"), call("production_day")),
            cond(flag("agency_on"), call("agency_day")),
            cond(eq("heartbeat", 1), msg("First daily tick. Self-check OK.")),
        ),
    )


def focus_code(focus, shared):
    guard = [
        block("AND", neg(fdone(k)), f"focus_progress = {{ focus = {k} progress > 0 }}")
        for k in list(focus) + shared
    ]
    tests = [block("fcb_manual_focus", block("OR", *guard))]
    effects = []
    ready = []
    finish = []
    for i, k in enumerate(ROUTE, 1):
        name = FOCI[k]
        raw = focus[name]
        assert int(raw.get("cost")) * 7 == 70
        requirements = [
            oneof([fdone(parent) for parent in p.all("focus")])
            for p in raw.all("prerequisite")
            if p.all("focus")
        ]
        exclusions = [
            neg(fdone(parent)) for p in raw.all("mutually_exclusive") for parent in p.all("focus")
        ]
        tests.append(
            block(
                "fcb_ready_" + str(i),
                neg(fdone(name)),
                *requirements,
                *exclusions,
                GATES.get(k, ""),
            )
        )
        ready.append(block("AND", eq("work", i), call("ready_" + str(i))))
        finish.append(
            (
                eq("work", i),
                seq(
                    "complete_national_focus = " + name,
                    cond(fdone(name), add("fcount"), msg("Focus completed " + name)),
                    block(
                        "else",
                        on("off_focus"),
                        on("focus_error"),
                        msg("Focus was not granted. Module stopped: " + name),
                    ),
                    setv("work"),
                    setv("days"),
                ),
            )
        )
    tests.append(block("fcb_valid_work", block("OR", *ready)))
    for mode, route in [("normal", ROUTE), ("fast", FAST)]:
        effects.append(
            block(
                "fcb_choose_" + mode,
                cases(
                    [
                        (call("ready_" + str(ROUTE.index(k) + 1)), setv("work", ROUTE.index(k) + 1))
                        for k in route
                    ]
                ),
            )
        )
    effects.append(block("fcb_finish_focus", cases(finish)))
    effects.append(
        block(
            "fcb_advance_focus",
            cond(
                seq("check_variable = { fcb_work > 0 }", "fcb_valid_work = no"),
                setv("work"),
                setv("days"),
            ),
            cond(
                eq("work", 0),
                cond(flag("fast"), call("choose_fast")),
                block("else", call("choose_normal")),
            ),
            cond(
                "check_variable = { fcb_work > 0 }",
                # The response to the Rhineland event can remove 150 PP. Keep charging
                # the real daily cost if today's income can cover it, even in deficit.
                # A balance below one is insufficient if the income is below one too.
                cond(
                    oneof(["has_political_power > 0.999", "political_power_daily > 0.999"]),
                    cond("has_political_power < 1", setv("current_status", 5)),
                    block("else", setv("current_status", 1)),
                    "add_political_power = -1",
                    add("spent_days"),
                    add("days"),
                    cond("check_variable = { fcb_days > 69 }", call("finish_focus")),
                ),
                block("else", setv("current_status", 2)),
            ),
            block("else", setv("current_status", 3)),
        )
    )
    effects.append(
        block(
            "fcb_focus_day",
            cond("fcb_manual_focus = yes", setv("current_status", 4)),
            block("else", call("advance_focus")),
        )
    )
    return seq(*tests), seq(*effects)


def science_code(tech):
    # Count current human projects, without ever taking a slot away from the player.
    scan = [tm("free", "amount_research_slots")]
    for tid, t in sorted(tech.items()):
        if t.get("folder"):
            scan.append(
                "if = { limit = { "
                + researching(tid)
                + " } subtract_from_temp_variable = { fcb_free = 1 } }"
            )
    scan += [
        setv("manual_labs", "amount_research_slots"),
        "subtract_from_variable = { fcb_manual_labs = fcb_free }",
    ]
    jobs = []
    rules = []
    caps = []
    for i, tid in enumerate(RESEARCH, 1):
        rule = tech[tid]
        assert rule.get("folder") and float(rule.get("research_cost")) > 0
        year = int(rule.get("start_year", 1936))
        opt = [neg(tech_done(tid)), neg(researching(tid))]
        if year > 1936:
            opt.append(f"date > {year - 1}.12.31")
        parents = [
            k for k, v in tech.items() if any(p.get("leads_to_tech") == tid for p in v.all("path"))
        ]
        if parents:
            opt.append(oneof([tech_done(p) for p in parents]))
        for dep in rule.get("dependencies", []):
            opt.append(tech_done(dep.key))
        for x in rule.get("XOR", []):
            opt.extend([neg(tech_done(x.key)), neg(researching(x.key))])
        opt.append("can_research = " + tid)
        rules.append(block("fcb_can_study_" + str(i), *opt))
        required = float(rule.get("research_cost")) * 110
        caps.append(required)
        # Don't bank unused days and don't carry progress between techs.
        jobs.append(
            cond(
                seq("check_variable = { fcb_free > 0 }", call("can_study_" + str(i))),
                "subtract_from_temp_variable = { fcb_free = 1 }",
                add("labs"),
                tm("choice", i),
                call("remember_tech"),
                add("t" + str(i), "fcb_rate"),
                cond(
                    f"check_variable = {{ var = fcb_t{i} value = {required:g} compare = greater_than_or_equals }}",
                    f"set_technology = {{ {tid} = 1 popup = no }}",
                    cond(
                        tech_done(tid),
                        add("rcount"),
                        setv("t" + str(i)),
                        msg("Technology completed " + tid),
                    ),
                    block(
                        "else",
                        on("off_science"),
                        on("science_error"),
                        tm("free", 0),
                        msg("Technology could not be granted. Module stopped: " + tid),
                    ),
                ),
            )
        )
    effects = [
        block("fcb_count_slots", *scan),
        block(
            "fcb_remember_tech",
            cases([(eq("labs", i), setv("task" + str(i), "fcb_choice")) for i in range(1, 6)]),
        ),
        block(
            "fcb_research_day",
            call("count_slots"),
            setv("labs"),
            *(setv("task" + str(i)) for i in range(1, 6)),
            tm("rate", 1),
            "add_to_temp_variable = { fcb_rate = modifier@research_speed_factor }",
            "clamp_temp_variable = { var = fcb_rate min = 0.1 max = 2 }",
            *jobs,
        ),
    ]
    return seq(*rules), seq(*effects)
