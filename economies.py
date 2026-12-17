"""Bounded construction and production plans. Jobs go to the back of real queues."""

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
    neg,
    off,
    on,
    oneof,
    seq,
    setv,
    tech_done,
    tm,
)
from national import h, note
from plan import EQUIPMENT

# Order matters, especially for the inland Chinese and eastern Soviet candidates.
SITES = {
    "USA": """261 359 358 357 360 361 395 393 394 396 391 362 816 368 373 369 392 375
    378 386 371 364 363 365 367 385 370 374 383 384 366 387 372 376 377 380 381 382 390 388 389""",
    "SOV": """651 252 249 251 572 653 582 398 217 219 248 253 254 255 250 256 258 652
    259 829 351 400 568 571 399 401 402 403 407 405 586 564 567 569 563 408 234
    205 247 260 257 220 224 240 242 228 218 195 221 227 202""",
    "CHI": """1037 1041 744 605 620 602 750 1036 603 748 751 752 600 607 749 606 595
    596 1035 1034 598 613 597 1038 614 743 608 1039 622 1032 1046 325 747 594 593 592""",
    "PRC": """1046 622 1032 615 616 746 621 1045 283 1044 753 744 1037 1041 605 620 607 1036 750 602 603 748 749 606
    596 598 1035 1034 613 608 614 597 1038 743 1039 325 747 594 593 592""",
    "JAP": "532 529 531 282 528 534 535 533 1019 1020 530 536 1018 537 526",
    "ENG": "126 128 130 132 121 338 129 133 127 123 125 122 931 136 131 119 120",
}
CIV_END = {
    "USA": "1938.7.1",
    "SOV": "1938.5.1",
    "JAP": "1937.1.1",
    "ENG": "1937.4.1",
}
# A reserve queue in each eligible area, not an unlimited order for each factory.
MAX_PARALLEL = {"USA": 15, "SOV": 13, "CHI": 5, "PRC": 3, "JAP": 8, "ENG": 9}
# The 1936 designs are used only to establish early lines. Only the autonomous
# line is requested; no template or existing production line is changed.
OPEN_AIR = {
    "USA": ("basic_small_airframe", "small_plane_airframe_1", "P-36A"),
    "SOV": ("basic_small_airframe", "small_plane_airframe_1", "I-16"),
    "ENG": ("iw_small_airframe", "small_plane_airframe_0", "Gloster Gladiator"),
    "JAP": ("iw_small_airframe", "small_plane_airframe_0", "Ki-10"),
}
OPEN_LINES = {
    "USA": "air3 sup2 inf3 mot2 art2 aa2 rail1",
    "SOV": "inf4 air4 sup2 art2 mot2 aa2 rail1",
    "CHI": "inf4 sup1 inf2 art2 inf2 aa1",
    "PRC": "inf1 inf1 sup1 inf2 art1",
    "JAP": "inf2 air2 sup1 art2 mot1 rail1 aa1",
    "ENG": "air2 inf2 sup2 art1 aa2 mot1 rail1",
}
REPEAT = {
    "USA": "mot3 inf4 sup2 art3 aa2 inf3 rail1 sup2",
    "SOV": "inf5 sup2 art3 mot2 aa2 inf5 rail1 art2",
    "CHI": "inf3 sup1 art1 inf2 aa1 inf2 mot1",
    "PRC": "inf2 sup1 inf2 art1 inf2 aa1",
    "JAP": "inf3 art2 sup2 mot1 inf3 aa1 rail1",
    "ENG": "inf3 sup2 mot2 aa2 art2 inf3 rail1",
}


def civ_guard():
    return block(
        "hcb_civ_here",
        "is_owned_by = ROOT",
        "is_fully_controlled_by = ROOT",
        "is_core_of = ROOT",
        "can_construct_building = industrial_complex",
        "free_building_slots = { building = industrial_complex size > 0 include_constructions = yes }",
        "fcb_queued_in_state = no",
    )


def building(t):
    sites = SITES[t].split()
    code = t.lower() + "_"
    counts = [
        cond(
            block(
                s, "is_owned_by = ROOT", "is_fully_controlled_by = ROOT", call("queued_in_state")
            ),
            "add_to_temp_variable = { fcb_busy = 1 }",
        )
        for s in sites
    ]

    def place(civilian):
        kind = "industrial_complex" if civilian else "arms_factory"
        rule = h("civ_here") if civilian else call("build_here")
        action = f"add_building_construction = {{ type = {kind} level = 1 instant_build = no }}"
        # Mark confirmed insertions. A rejected order never inflates the counter.
        return cases(
            [
                (
                    block(s, rule),
                    seq(
                        block(s, action),
                        cond(
                            block(s, call("queued_in_state")),
                            add("orders"),
                            add("civs" if civilian else "mils"),
                            note("Queued " + kind + " in " + s),
                        ),
                    ),
                )
                for s in sites
            ]
        )

    jobs = [block("hcb_" + code + "mil", place(False))]
    order = h(code + "mil")
    if t in CIV_END:
        jobs.append(block("hcb_" + code + "civ", place(True)))
        choices = [(seq("has_war = no", "date < " + CIV_END[t]), h(code + "civ"))]
        if t == "JAP":
            # RIKEN needs 35 civilian factories throughout. Trade changes
            # around the Pacific war can take a narrow margin away.
            choices.append(
                (
                    seq(
                        neg("date < 1938.1.1"),
                        "date < 1940.6.1",
                        neg("has_war_with = USA"),
                        neg("has_war_with = ENG"),
                        neg(fdone("JAP_fund_the_riken_institute")),
                        "num_of_civilian_factories < 37",
                        "check_variable = { fcb_riken_civs < 3 }",
                        neg(flag("riken_review")),
                    ),
                    seq(
                        tm("civs_before", "fcb_civs"),
                        h(code + "civ"),
                        cond(
                            "check_variable = { fcb_civs > fcb_civs_before }",
                            add("riken_civs"),
                            cool("riken_review", 45),
                        ),
                        block("else", order),
                    ),
                )
            )
        order = seq(cases(choices), block("else", order))
    # Count current projects in the candidate states, including player jobs.
    # Keep one job in reserve above the number of independent 15-factory teams.
    room = [
        block(
            "AND",
            f"check_variable = {{ fcb_busy < {i + 2} }}",
            f"num_of_civilian_factories_available_for_projects > {15 * i}",
        )
        for i in range(MAX_PARALLEL[t] - 1)
    ]
    jobs.append(
        block(
            "hcb_" + code + "build",
            tm("busy"),
            *counts,
            cond(oneof(room), order),
            site_extension(t) if t in ("CHI", "PRC") else "",
            cond("check_variable = { fcb_orders > 2 }", cool("construction_cooldown", 5)),
        )
    )
    return seq(*jobs)


def init_capacity():
    return seq(
        setv("demand", "num_of_military_factories"),
        "subtract_from_variable = { fcb_demand = num_of_available_military_factories }",
        "clamp_variable = { var = fcb_demand min = 0 max = 9999 }",
    )


def line(t, family, size):
    def request(equip, variant=""):
        name = f' version_name = "{variant}"' if variant else ""
        return seq(
            block(
                "add_equipment_production",
                f'equipment = {{ type = {equip} creator = "{t}"{name} }}',
                f"requested_factories = {size}",
            ),
            add("demand", size),
            add("lines"),
            note(f"Requested {equip} x{size}"),
        )

    if family == "air":
        tech, equip, variant = OPEN_AIR[t]
        return cond(
            "date < 1939.1.1",
            cases(
                [
                    (seq('has_dlc = "By Blood Alone"', tech_done(tech)), request(equip, variant)),
                    (
                        seq(neg('has_dlc = "By Blood Alone"'), tech_done("fighter1")),
                        request("fighter_equipment_1"),
                    ),
                    (
                        seq(neg('has_dlc = "By Blood Alone"'), tech_done("early_fighter")),
                        request("fighter_equipment_0"),
                    ),
                ]
            ),
        )
    options = list(EQUIPMENT[family])
    if family == "inf":
        options.append(("infantry_weapons", "infantry_equipment_0"))
    if family == "mot":
        options.append(("tech_trucks", "motorized_equipment_0"))
    return cases([(tech_done(tech), request(equip)) for tech, equip in options])


def industry(t):
    opening = OPEN_LINES[t].split()
    bands = opening + REPEAT[t].split()
    steps = []
    for i, band in enumerate(bands):
        family, n = band[:-1], int(band[-1])
        step = add("batch") if i + 1 < len(bands) else setv("batch", len(opening))
        # Wait briefly for a batch, then accept a smaller line. Never request
        # more than the actual available capacity reported on this tick.
        sizes = cases(
            [
                (f"num_of_available_military_factories > {qty - 1}", line(t, family, qty))
                for qty in range(n, 0, -1)
            ]
        )
        steps.append(
            (
                eq("batch", i),
                seq(
                    add("waiting"),
                    cond(
                        oneof(
                            [
                                f"num_of_available_military_factories > {n - 1}",
                                "check_variable = { fcb_waiting > 20 }",
                            ]
                        ),
                        sizes,
                        step,
                        setv("waiting"),
                        cool("production_cooldown", 3),
                    ),
                ),
            )
        )
    # A manually freed military line is intentionally left for the player
    # until net new capacity is present.
    return block(
        "hcb_" + t.lower() + "_industry",
        cond(
            seq(
                "num_of_military_factories > fcb_demand",
                "num_of_available_military_factories > 0",
                neg(flag("production_cooldown")),
            ),
            cases(steps),
        ),
    )


# Starting models already on order in each country's 1936 naval history.
# No template creation or reconfiguration. Last item is a lifetime batch cap.
ESCORTS = {
    "USA": ("early_ship_hull_light", "ship_hull_light_1", "Farragut Class", 32),
    "ENG": ("basic_ship_hull_light", "ship_hull_light_2", "E/F/G/H Class", 22),
    "JAP": ("basic_ship_hull_light", "ship_hull_light_2", "Shiratsuyu Class", 18),
    "SOV": ("basic_ship_hull_light", "ship_hull_light_2", "Leningrad & Minsk Class", 8),
}


def shipping(t):
    available = "num_of_available_naval_factories"
    convoy = (
        seq(
            f"{available} > 0",
            neg(flag("dock_lock")),
            "check_variable = { fcb_convoys < 16 }",
        ),
        cases(
            [
                (
                    f"{available} > {n - 1}",
                    seq(
                        block(
                            "add_equipment_production",
                            f'equipment = {{ type = convoy_1 creator = "{t}" }}',
                            "amount = 10",
                            f"requested_factories = {n}",
                        ),
                        add("convoys"),
                        cool("dock_lock", 150),
                        note(f"Requested convoy run x10 with {n} yards"),
                    ),
                )
                for n in (3, 2, 1)
            ]
        ),
    )
    name = "hcb_" + t.lower() + "_shipping"
    if t not in ESCORTS:
        return block(name, cases([convoy]))
    tech, hull, label, cap = ESCORTS[t]
    # A batch finishing as the next one starts can mask a real allocation.
    # Capture both readings. Later changes in idle capacity (e.g. a convoy)
    # cannot identify which order used the yards.
    allocated = oneof(
        [
            "check_variable = { fcb_dock_before > fcb_dock_after }",
            f"check_variable = {{ fcb_dock_before > {available} }}",
        ]
    )
    suspend = seq(
        off("dock_review"),
        on("dock_error"),
        note("Unable to confirm yard allocation. Escort runs suspended"),
    )
    # Aggregate output does not identify a particular order. Allow just one
    # more regularly spaced batch until a drop in idle yards is observed.
    produced = "total_equipment_produced_screen_ship"
    verify = seq(
        cond(
            flag("dock_pending"),
            off("dock_pending"),
            cond(allocated, off("dock_retry")),
            cond(flag("dock_retry"), suspend, kind="else_if"),
            block(
                "else",
                setv("dock_output", produced),
                on("dock_review"),
                cool("dock_window", 120),
                note("Idle yards unchanged. Watching screen ship output"),
            ),
        ),
        cond(
            flag("dock_review"),
            cond(
                f"check_variable = {{ fcb_dock_output < {produced} }}",
                off("dock_review"),
                on("dock_retry"),
                cool("dock_gap", 7),
                note("Screen ship output rose. Allow one scheduled follow-up"),
            ),
            cond(neg(flag("dock_window")), suspend, kind="else_if"),
        ),
    )
    escort = (
        seq(
            f"{available} > 4",
            neg(flag("dock_error")),
            neg(flag("dock_review")),
            neg(flag("dock_gap")),
            neg(flag("escort_lock")),
            'has_dlc = "Man the Guns"',
            tech_done(tech),
            f"check_variable = {{ fcb_escorts < {cap} }}",
        ),
        seq(
            setv("dock_before", available),
            on("dock_pending"),
            block(
                "add_equipment_production",
                f'equipment = {{ type = {hull} creator = "{t}" version_name = "{label}" }}',
                "amount = 3",
                "requested_factories = 5",
            ),
            setv("dock_after", available),
            add("escorts"),
            cool("escort_lock", 60),
            note("Requested escort run x3 with 5 yards"),
        ),
    )
    return block(name, verify, cases([convoy, escort]))


def site_extension(t):
    """Use the native industrial integration decision only after exhausting usable sites."""
    from management import purchase

    # Only a totally idle queue can trigger an infrastructure fallback.
    # The state flag proves that a native decision did grant a slot.
    flag_key = "has_state_flag = infrastructure_building_slot_flag"
    locked = "free_building_slots = { building = industrial_complex size > 1 include_locked = yes }"
    full = "free_building_slots = { building = infrastructure size < 1 }"
    room = (
        "free_building_slots = { building = infrastructure size > 0 include_constructions = yes }"
    )
    candidate = seq("is_core_of = ROOT", "is_fully_controlled_by = ROOT", neg(flag_key), locked)

    def survey(key):
        return seq(
            tm(key),
            block(
                "every_owned_state",
                block("limit", flag_key),
                "add_to_temp_variable = { fcb_" + key + " = 1 }",
            ),
        )

    decision = seq(
        survey("survey_before"),
        purchase(
            seq("activate_decision = infrastructure_building_slot", survey("survey_after")),
            "check_variable = { fcb_survey_after > fcb_survey_before }",
            100,
            23,
            "infrastructure_building_slot",
            seq(cool("next_slot", 32), add("initiatives")),
        ),
    )
    sites = cases(
        [
            (
                block(
                    s,
                    "is_owned_by = ROOT",
                    candidate,
                    "infrastructure < 5",
                    room,
                    "can_construct_building = infrastructure",
                ),
                seq(
                    block(
                        s,
                        "add_building_construction = { type = infrastructure level = 1 instant_build = no }",
                    ),
                    cool("infra_review", 30),
                    add("infra"),
                    note("Requested infrastructure in " + s),
                ),
            )
            for s in SITES[t].split()
        ]
    )
    return cond(
        seq(
            neg(flag("off_politics")),
            neg(flag("next_slot")),
            "has_political_power > 249.999",
            "num_of_available_civilian_factories > 0",
            eq("busy", 0),
            neg(
                "any_owned_state = { is_core_of = ROOT is_fully_controlled_by = ROOT free_building_slots = { building = arms_factory size > 0 } }"
            ),
        ),
        cond(block("any_owned_state", candidate, full), decision),
        cond(
            seq(neg(flag("infra_review")), "check_variable = { fcb_infra < 12 }"),
            sites,
            kind="else_if",
        ),
    )
