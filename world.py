"""Wire the six historical programs into tag-local daily hooks without touching France's route."""

from agency import DLC
from campaigns import PROGRAMS, TREES
from diplomacy import contacts, diplomacy, end_contacts
from economies import building, civ_guard, industry, init_capacity, shipping
from engine import (
    add,
    block,
    call,
    cond,
    cool,
    eq,
    flag,
    mod_active,
    neg,
    off,
    on,
    oneof,
    seq,
    setv,
)
from national import compile_focus, h, note, projects, release_selection, trees
from policies import policy
from research import SLOTS, research

CONTROLS = ("focus", "science", "build", "lines", "docks", "politics", "foreign", "contacts")
COUNTERS = """work span days spent_days skips fcount rcount labs manual_labs orders civs mils
lines convoys escorts batch waiting paid heartbeat current_status last_action initiatives entries infra
envoy visits riken_civs""".split()


def init():
    return block(
        "hcb_init",
        cond(
            neg(flag("initialized")),
            on("initialized"),
            *(setv(k) for k in COUNTERS),
            *(setv("task" + str(i)) for i in range(1, SLOTS + 1)),
            init_capacity(),
        ),
    )


def common_effects():
    return seq(
        init(),
        release_selection(),
        end_contacts(),
        block(
            "hcb_pause",
            off("running"),
            call("agency_release"),
            h("release_focus"),
            h("end_contacts"),
            note("Paused"),
        ),
        block(
            "hcb_start",
            h("init"),
            *(off("off_" + k) for k in CONTROLS),
            *(off(k + "_error") for k in ("focus", "policy", "science", "recruit")),
            off("off_recruit"),
            cond(DLC, call("agency_enable")),
            on("running"),
            note("Full cabinet enabled"),
        ),
        block(
            "hcb_light",
            h("init"),
            on("off_foreign"),
            on("off_politics"),
            on("off_lines"),
            on("off_docks"),
            on("off_contacts"),
            off("off_science"),
            off("off_focus"),
            off("off_build"),
            off("agency_on"),
            on("running"),
            note("Domestic planning only"),
        ),
    )


def daily(t):
    code = t.lower() + "_"
    return block(
        "on_daily_" + t,
        block(
            "effect",
            cond(
                flag("running"),
                cond(h("eligible"), h(code + "day")),
                block("else", h("pause"), note("Player, government or route no longer eligible")),
            ),
        ),
    )


def tick(t):
    code = t.lower() + "_"
    return block(
        "hcb_" + code + "day",
        add("heartbeat"),
        cond(mod_active("focus"), h(code + "focus")),
        cond(mod_active("foreign"), h(code + "foreign")),
        cond(mod_active("contacts"), h(code + "contacts")) if t in ("CHI", "PRC") else "",
        cond(mod_active("science"), h("research")),
        cond(
            seq(mod_active("politics"), neg(flag("policy_check"))),
            h(code + "policy"),
            cool("policy_check", 3),
        ),
        cond(flag("agency_on"), call("agency_day")),
        cond(seq(mod_active("build"), neg(flag("construction_cooldown"))), h(code + "build")),
        cond(mod_active("lines"), h(code + "industry")),
        cond(mod_active("docks"), h(code + "shipping")),
        cond(eq("heartbeat", 1), note("First daily tick")),
    )


def common_tests():
    identities, valid = [], []
    for t, (_, tree) in TREES.items():
        identities.append(
            block("AND", f"tag = {t}", f"original_tag = {t}", f"has_focus_tree = {tree}")
        )
        valid.append(
            block(
                "AND",
                f"tag = {t}",
                h(t.lower() + "_route"),
                oneof(["has_government = " + x for x in PROGRAMS[t].government.split()]),
            )
        )
    return seq(
        civ_guard(),
        block("hcb_player", "is_ai = no", oneof(identities)),
        block(
            "hcb_eligible",
            h("player"),
            "has_capitulated = no",
            "has_civil_war = no",
            "is_subject = no",
            "is_government_in_exile = no",
            oneof(valid),
        ),
    )


def world(root, tech):
    files = {}
    agenda = {}
    for tag in TREES:
        tree = trees(root, tag)
        agenda[tag] = projects(tag, tree)
        tests, effects = compile_focus(tag, tree, agenda[tag])
        files["scripted_triggers/hcb_" + tag.lower() + ".txt"] = tests
        files["scripted_effects/hcb_" + tag.lower() + ".txt"] = seq(
            effects,
            diplomacy(tag),
            contacts(tag, agenda[tag]),
            policy(tag),
            building(tag),
            industry(tag),
            shipping(tag),
            tick(tag),
        )
    files["scripted_triggers/hcb_common.txt"] = common_tests()
    files["scripted_effects/hcb_common.txt"] = common_effects()
    files["on_actions/hcb_daily.txt"] = block("on_actions", *(daily(t) for t in TREES))
    files["scripted_triggers/hcb_research.txt"], files["scripted_effects/hcb_research.txt"] = (
        research(tech)
    )
    return {"common/" + k: v for k, v in files.items()}, agenda
