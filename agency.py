"""Generate La Résistance automation with a visible, expiring civilian factory reservation."""

from campaigns import TREES
from engine import (
    add,
    block,
    call,
    cases,
    cond,
    cool,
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
    tech_done,
    tm,
)
from plan import (
    AGENCY_CREATION_COST,
    AGENCY_DAYS,
    AGENCY_OPENING,
    AGENCY_PROJECTS,
    AGENCY_RESERVE,
    AGENCY_STAFF,
)

DLC = 'has_dlc = "La Resistance"'
HELD = "has_dynamic_modifier = fcb_agency_workers"
ACTIVE = flag("agency_on")
PENDING = "check_variable = { fcb_agency_work > 0 }"
CAPACITY = "num_of_civilian_factories_available_for_projects"


def start_job(index, cost):
    duration = setv("agency_duration", AGENCY_DAYS)
    if index != 1:
        # Cache the time modifier when work starts. Fractional days round up on settlement.
        duration = seq(
            setv("agency_duration", 1),
            add("agency_duration", "modifier@agency_upgrade_time"),
            f"multiply_variable = {{ fcb_agency_duration = {AGENCY_DAYS} }}",
            "clamp_variable = { var = fcb_agency_duration min = 1 max = 365 }",
        )
    return seq(
        setv("agency_work", index),
        setv("agency_cost", cost),
        setv("agency_days"),
        setv("agency_at_start", "agency_upgrade_number"),
        duration,
    )


def agency_code():
    # Vanilla exposes completion effects but no enqueue or native progress API.
    # A positive opt-in flag ensures that old saves never start spending automatically.
    create = "has_intelligence_agency = no"
    projects = [(create, start_job(1, AGENCY_CREATION_COST))]
    valid = [block("AND", eq("agency_work", 1), create)]
    finish = [
        (
            eq("agency_work", 1),
            seq(
                "create_intelligence_agency = yes",
                cond(
                    "has_intelligence_agency = yes", on("agency_confirmed"), msg("Agency created")
                ),
            ),
        )
    ]
    for i, (key, cost, levels, prerequisite, tech) in enumerate(AGENCY_PROJECTS, 2):
        ready = seq(
            "has_intelligence_agency = yes",
            neg("has_done_agency_upgrade = " + key),
            "has_done_agency_upgrade = " + prerequisite if prerequisite else "",
            tech_done(tech) if tech else "",
        )
        projects.append((ready, start_job(i, cost)))
        valid.append(
            block("AND", eq("agency_work", i), ready, "agency_upgrade_number = fcb_agency_at_start")
        )
        confirmed = seq(
            "agency_upgrade_number > fcb_agency_at_start",
            "has_done_agency_upgrade = " + key if levels == 1 else "",
        )
        finish.append(
            (
                eq("agency_work", i),
                seq(
                    "upgrade_intelligence_agency = " + key,
                    cond(confirmed, on("agency_confirmed"), msg("Agency upgrade " + key)),
                ),
            )
        )

    triggers = seq(
        block(
            "fcb_agency_needed",
            oneof(
                [
                    create,
                    f"agency_upgrade_number < {AGENCY_OPENING}",
                    flag("agency_deep"),
                ]
            ),
        ),
        block("fcb_agency_valid", oneof(valid)),
    )
    modifier = block(
        "fcb_agency_workers",
        "enable = { always = yes }",
        "icon = GFX_idea_generic_spy_intel",
        "civilian_factory_use = fcb_agency_cost",
    )
    # Refresh a short lease. If the country is annexed or loses the daily hook,
    # the reservation cannot remain indefinitely.
    hold = "add_dynamic_modifier = { modifier = fcb_agency_workers days = 3 }"
    stop = seq(
        off("agency_on"),
        on("agency_error"),
        call("agency_reset"),
        msg("Agency effect not confirmed. Module paused."),
    )
    release = block(
        "fcb_agency_release",
        cond(
            HELD,
            "remove_dynamic_modifier = { modifier = fcb_agency_workers }",
        ),
    )
    reset = block(
        "fcb_agency_reset",
        call("agency_release"),
        *(
            setv(k)
            for k in (
                "agency_work",
                "agency_days",
                "agency_cost",
                "agency_duration",
                "agency_at_start",
            )
        ),
    )
    enable = block(
        "fcb_agency_enable",
        cond(neg(flag("agency_initialized")), on("agency_initialized"), call("agency_reset")),
        cond(seq(PENDING, "fcb_agency_valid = no"), call("agency_reset")),
        off("agency_external"),
        off("agency_error"),
        on("agency_on"),
    )
    settle = block(
        "fcb_agency_finish",
        call("agency_release"),
        off("agency_confirmed"),
        cases(finish),
        cond(flag("agency_confirmed"), off("agency_confirmed"), call("agency_reset")),
        block("else", stop),
    )
    # No credit on the day of the first reservation. On the next tick, count
    # one full paid interval only if all factories are still committed.
    advance = block(
        "fcb_agency_advance",
        cond(
            f"{CAPACITY} > {AGENCY_RESERVE - 1}",
            add("agency_days"),
            cond(
                "check_variable = { var = fcb_agency_days value = fcb_agency_duration compare = greater_than_or_equals }",
                call("agency_finish"),
            ),
            block("else", hold),
        ),
        block("else", call("agency_release")),
    )
    reserve = block(
        "fcb_agency_reserve",
        tm("agency_left", CAPACITY),
        "subtract_from_temp_variable = { fcb_agency_left = fcb_agency_cost }",
        cond(
            f"check_variable = {{ fcb_agency_left > {AGENCY_RESERVE - 1} }}",
            # Adding a modifier also refreshes industrial totals. Check the change in
            # assigned factories directly, since a factory may have just completed.
            tm("agency_expected_use", "modifier@civilian_factory_use"),
            "add_to_temp_variable = { fcb_agency_expected_use = fcb_agency_cost }",
            hold,
            cond(
                oneof([neg(HELD), neg(eq("agency_expected_use", "modifier@civilian_factory_use"))]),
                stop,
            ),
            cond(seq(HELD, neg(f"{CAPACITY} > {AGENCY_RESERVE - 1}")), call("agency_release")),
        ),
    )
    # Any completed external project while a reservation is active invalidates
    # this timer. Yield to the player instead of granting a second project.
    manage = block(
        "fcb_agency_manage",
        cond(
            seq(PENDING, "fcb_agency_valid = no"),
            cond(
                HELD,
                on("agency_external"),
                off("agency_on"),
                msg("External agency change. Module paused."),
            ),
            call("agency_reset"),
        ),
        cond(seq(ACTIVE, HELD), call("agency_advance")),
        cond(
            ACTIVE,
            cond(
                call("agency_needed"),
                cond(eq("agency_work", 0), cases(projects)),
                cond(seq(PENDING, neg(HELD)), call("agency_reserve")),
            ),
            block("else", cond(PENDING, call("agency_reset"))),
            cond(seq(ACTIVE, mod_active("recruit")), call("agency_recruit")),
        ),
    )
    recruit = block(
        "fcb_agency_recruit",
        cond(
            seq(
                "has_intelligence_agency = yes",
                "num_free_operative_slots > 0",
                f"num_of_operatives < {AGENCY_STAFF}",
                "num_of_operatives < num_operative_slots",
                neg(flag("agency_recruit_delay")),
            ),
            tm("agents_before", "num_of_operatives"),
            cases(
                [
                    (
                        "tag = " + t,
                        "create_operative_leader = { bypass_recruitment = yes nationalities = { "
                        + t
                        + " } }",
                    )
                    for t in ("FRA", *TREES)
                ]
            ),
            cond(
                "num_of_operatives > fcb_agents_before",
                cool("agency_recruit_delay", 30),
                msg("Operative recruited into an available slot"),
            ),
            block(
                "else",
                on("off_recruit"),
                on("recruit_error"),
                msg("Recruitment not confirmed. Automatic recruitment paused."),
            ),
        ),
    )
    daily = block(
        "fcb_agency_day",
        cond(DLC, call("agency_manage")),
        block("else", call("agency_release"), off("agency_on")),
    )
    return (
        triggers,
        seq(release, reset, enable, settle, advance, reserve, manage, recruit, daily),
        modifier,
    )
