"""Budgeted advisory/law/decision actions and bounded queue additions."""

from engine import (
    add,
    block,
    call,
    cases,
    cond,
    cool,
    eq,
    fdone,
    flag,
    msg,
    neg,
    on,
    oneof,
    seq,
    setv,
    tech_done,
    tm,
)
from plan import (
    ADVISORS,
    AVIATION,
    EQUIPMENT,
    FOCI,
    LATER_PRODUCTION,
    LAWS,
    PRODUCTION,
    STATES,
)


def purchase(action, ok, price, index, name, after=""):
    # Effects that spend their own PP must not be charged twice.
    allow = oneof(
        [
            f"has_political_power > {price + 149}.999",
            block("AND", neg(flag("reserve")), f"has_political_power > {price - 1}.999"),
        ]
    )
    # has_political_power compares whole PP in the live engine. Use a pair of
    # fixed-point variables so e.g. 502.84 and 502.34 stay distinguishable.
    success = seq(
        tm("balance_now", "political_power"),
        cond(
            "check_variable = { fcb_balance_now > fcb_before_cutoff }",
            f"add_political_power = -{price}",
        ),
        "subtract_from_temp_variable = { fcb_debit = political_power }",
        add("paid", "fcb_debit"),
        setv("last_action", index),
        after,
        msg(f"Policy {name} | cost {price}"),
    )
    return cond(
        allow,
        tm("debit", "political_power"),
        tm("before_cutoff", "political_power"),
        "subtract_from_temp_variable = { fcb_before_cutoff = 0.5 }",
        action,
        cond(ok, success),
        block(
            "else",
            on("off_politics"),
            on("policy_error"),
            msg("No confirmation for " + name + " | political spending paused"),
        ),
    )


def politics_code():
    items = []
    mat = "FRA_matignon_agreements"
    items.append(
        (
            seq("date > 1938.1.1", "has_idea = " + mat, neg("communism > 0.25")),
            purchase(
                "activate_decision = FRA_revoke_the_matignon_agreements",
                neg("has_idea = " + mat),
                50,
                1,
                "Matignon",
            ),
        )
    )
    limit = ["", "", "", ""]
    limit[3] = (
        "has_war_support > 0.50\nhas_war = yes\nany_enemy_country = { ic_ratio = { tag = ROOT ratio > 0.4 } }"
    )
    limit[2] = "has_war_support > 0.25"
    limit[1] = "has_war_support > 0.15"
    for rank in (3, 2, 1):
        new = LAWS[rank]
        prior = LAWS[:rank]
        eligible = seq(oneof(["has_idea = " + x for x in prior]), limit[rank])
        action = cases(
            [
                ("has_idea = " + x, block("swap_ideas", "remove_idea = " + x, "add_idea = " + new))
                for x in prior
            ]
        )

        def buy(price):
            return purchase(action, "has_idea = " + new, price, rank + 1, new)

        items.append(
            (eligible, seq(cond("has_idea = FRA_dirigisme", buy(75)), block("else", buy(150))))
        )

    def hire(i):
        who = ADVISORS[i]
        permitted = seq(
            "amount_taken_ideas = { amount < 3 slots = { political_advisor } }",
            "has_character = " + who,
            neg("has_idea = " + who),
            who + " = { is_hired_as_advisor = no }",
            neg(flag("hired_" + str(i))),
            fdone(FOCI["P"]) if i == 1 else "",
        )
        ok = oneof(["has_idea = " + who, who + " = { is_hired_as_advisor = yes }"])
        return (
            permitted,
            purchase("activate_advisor = " + who, ok, 150, 5 + i, who, on("hired_" + str(i))),
        )

    items.extend((hire(0), hire(1)))
    for i, (region, short, states) in enumerate(AVIATION):
        d = "FRA_reorganize_aviation_industry_" + region
        done = "has_country_flag = FRA_" + short + "_formed"
        owns = block(
            "any_owned_state",
            oneof(["state = " + str(s) for s in states]),
            "is_fully_controlled_by = ROOT",
            "free_building_slots = { building = arms_factory size > 0 include_locked = yes }",
        )
        test = seq(
            fdone(FOCI["A"]),
            neg(flag("sent_" + short)),
            neg(done),
            neg("has_decision = " + d),
            owns,
        )
        items.append(
            (
                test,
                purchase(
                    "activate_decision = " + d,
                    oneof(["has_decision = " + d, done]),
                    50,
                    8 + i,
                    short,
                    seq(on("sent_" + short), add("flight")),
                ),
            )
        )
    items.append(hire(2))
    return block("fcb_politics_day", cases(items))


def construction_code():
    # The same shared slot count with and without ongoing projects reveals occupied queues.
    # Avoid using num_of_civilian_factories_available_for_projects as a count of idle builders.
    def room(n, used, kind="arms_factory"):
        return f"free_building_slots = {{ building = {kind} size > {n} include_constructions = {used} }}"

    busy = block(
        "fcb_queued_in_state",
        # Only the queried building family is removed from the 'no' count.
        oneof(
            [
                block("AND", room(n, "no", kind), neg(room(n, "yes", kind)))
                for kind in ("arms_factory", "industrial_complex", "dockyard", "infrastructure")
                for n in range(5 if kind == "infrastructure" else 25)
            ]
        ),
    )
    legal = block(
        "fcb_build_here",
        "is_owned_by = ROOT",
        "is_fully_controlled_by = ROOT",
        "is_core_of = ROOT",
        room(0, "yes"),
        "can_construct_building = arms_factory",
        "fcb_queued_in_state = no",
    )
    ready = block(
        "fcb_construction_day",
        tm("busy"),
        # Only count mainland French candidates, not jobs in the colonies.
        *(
            cond(
                block(
                    str(s),
                    "is_owned_by = ROOT",
                    "is_fully_controlled_by = ROOT",
                    "fcb_queued_in_state = yes",
                ),
                "add_to_temp_variable = { fcb_busy = 1 }",
            )
            for s in STATES
        ),
        cond(
            seq(
                "check_variable = { fcb_busy < 3 }",
                "check_variable = { fcb_orders < 80 }",
                "num_of_civilian_factories > 0",
            ),
            call("place_order"),
        ),
        cond("check_variable = { fcb_orders > 2 }", cool("construction_cooldown", 7)),
    )
    # First use infrastructure 4 or higher. Only then try lower levels.
    e = block(
        "fcb_place_order",
        cases(
            [
                (
                    block(str(s), call("build_here"), f"infrastructure > {level - 1}"),
                    seq(
                        block(
                            str(s),
                            "add_building_construction = { type = arms_factory level = 1 instant_build = no }",
                        ),
                        add("orders"),
                        msg("Queue one MIL | state " + str(s)),
                    ),
                )
                for level in (4, 3, 1)
                for s in STATES
            ]
        ),
    )
    return seq(busy, legal), seq(ready, e)


def production_code():
    steps = []
    sequence = PRODUCTION + LATER_PRODUCTION
    for i, (kind, n) in enumerate(sequence):
        picks = []
        for tech, eqp in EQUIPMENT[kind]:
            extra = ""
            check = tech_done(tech)
            if kind == "air":
                if tech == "iw_small_airframe":
                    check += '\nhas_dlc = "By Blood Alone"'
                    extra = ' version_name = "D.510"'
                else:
                    check += '\nNOT = { has_dlc = "By Blood Alone" }'
            line = block(
                "add_equipment_production",
                "equipment = { type = " + eqp + ' creator = "FRA"' + extra + " }",
                "requested_factories = " + str(n),
            )
            picks.append(
                (
                    check,
                    seq(
                        line,
                        add("lines"),
                        add("demand", n),
                        msg(f"New production request | {eqp} x{n}"),
                    ),
                )
            )
        # If a design cannot be verified, skip that band, with no artificial equipment.
        advance = add("batch") if i + 1 < len(sequence) else setv("batch", len(PRODUCTION))
        steps.append((eq("batch", i), seq(cases(picks), advance)))
    spare = seq(
        "num_of_military_factories > fcb_demand",
        "num_of_available_military_factories > 0",
        neg(flag("production_cooldown")),
    )
    return block(
        "fcb_production_day",
        cond(
            seq(f"check_variable = {{ fcb_batch < {len(PRODUCTION)} }}", spare),
            cases(steps[: len(PRODUCTION)]),
            cool("production_cooldown", 3),
        ),
        cond(
            seq(f"check_variable = {{ fcb_batch > {len(PRODUCTION) - 1} }}", spare),
            cases(steps[len(PRODUCTION) :]),
            cool("production_cooldown", 3),
            kind="else_if",
        ),
    )
