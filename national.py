"""Compile selected focus dependencies into a player-only parallel timeline.

The game handles rewards, events and decisions. We emit predicates, never the
game's reward scripts. Branch names are validated so a game patch fails at build
time instead of executing a guessed or partially matched focus.
"""

from dataclasses import dataclass

from campaigns import PROGRAMS, TREES
from clause import Block, read
from engine import (
    add,
    block,
    cases,
    cond,
    eq,
    fdone,
    flag,
    mod_active,
    neg,
    off,
    on,
    oneof,
    seq,
    setv,
)


def h(name):
    return "hcb_" + name + " = yes"


def note(s):
    return 'log = "HCB | [ROOT.GetTag] | ' + s + '"'


def trees(root, tag):
    stem, expected = TREES[tag]
    path = root / "common/national_focus"
    tree = read(path / (stem + ".txt")).get("focus_tree")
    if not tree or tree.get("id") != expected:
        raise ValueError(f"The {tag} tree has changed, expected {expected}")
    raw = tree.all("focus")
    for anchor in tree.all("shared_focus"):
        name = {
            "ABDA_abdacom": "abdacom_shared_branch",
            "CHI_invite_foreign_investors": "china_shared",
        }[anchor]
        extra = read(path / (name + ".txt"))
        raw.extend(extra.all("shared_focus") + extra.all("joint_focus"))
    return {f.get("id"): f for f in raw}


def resolve(tag, entries, key):
    for candidate in (f"{tag}_{key}", key):
        if candidate in entries:
            return candidate
    raise ValueError(f"Unknown focus {tag} / {key}")


def predicate(nodes):
    """Reduce tooltip-only wrappers and repeated checks, retaining nested trigger scopes."""
    lines = []
    for key, op, val in nodes:
        if key.lower() in ("tooltip", "custom_tooltip", "localization_key"):
            continue
        if isinstance(val, Block):
            body = predicate(val)
            if key.lower() in ("custom_trigger_tooltip", "hidden_trigger"):
                if not body:
                    continue
                entry = "AND = { " + body + " }"
            else:
                entry = f"{key} {op} {{ {body} }}"
        elif not op:
            entry = key
        else:
            entry = f"{key} {op} {val}"
        if not lines or lines[-1] != entry or key.lower() in ("if", "else_if", "else"):
            lines.append(entry)
    return " ".join(lines)


@dataclass(frozen=True)
class Project:
    index: int
    key: str
    name: str
    days: int
    base: str
    gate: str
    bypass: str
    opening: str
    selection: str
    foreign: bool
    continuous_check: bool


def projects(tag, tree):
    p = PROGRAMS[tag]
    for key in p.incompatible.split():
        if tree[resolve(tag, tree, key)].get("bypass"):
            raise ValueError(f"An automatic bypass could stop {tag}: {key}")
    keys = p.priorities.split()
    selected = {resolve(tag, tree, key) for key in keys}
    if tag == "JAP":
        # The historical response to the February incident grants this zero-day focus.
        selected.add("JAP_sea_purge_the_kodoha_faction")
    if len(keys) != len(set(keys)) or not set(
        p.emergencies.split() + p.foreign.split() + list(p.gates)
    ) <= set(keys):
        raise ValueError(f"Duplicate or missing priority in {tag}")
    output = {}
    for i, k in enumerate(keys, 1):
        name = resolve(tag, tree, k)
        raw = tree[name]
        parents, excludes = [], []
        for group in raw.all("prerequisite"):
            ids = group.all("focus")
            if ids:
                if not selected.intersection(ids):
                    raise ValueError(f"{name} has no scheduled parent in {ids}")
                parents.append(oneof([fdone(a) for a in ids]))
        for group in raw.all("mutually_exclusive"):
            ids = group.all("focus")
            if selected.intersection(ids):
                raise ValueError(f"Conflicting branches: {name} and {ids}")
            excludes.extend(neg(fdone(a)) for a in ids)
        days = int(raw.get("cost")) * 7
        if days <= 0 or raw.get("daily_cost_modifiers"):
            raise ValueError(f"Unsupported cost for {name}")
        selection = predicate(raw.get("select_effect", []))
        if selection and selection not in (TRIAL, REORGANIZE):
            raise ValueError(f"Unreviewed selection effect in {name}")
        foreign = k in p.foreign.split()
        base = seq(
            neg(fdone(name)),
            *parents,
            *excludes,
            mod_active("foreign") if foreign else "",
            *(predicate(b) for b in raw.all("allow_branch")),
            *(neg(predicate(b)) for b in raw.all("cancel") if b),
        )
        output[k] = Project(
            i,
            k,
            name,
            days,
            base,
            seq(*(predicate(b) for b in raw.all("available"))),
            seq(*(predicate(b) for b in raw.all("bypass"))),
            p.gates.get(k, ""),
            selection,
            foreign,
            raw.get("continue_if_invalid") != "yes",
        )
    return output


TRIAL = "set_country_flag = SOV_paranoia_do_not_cancel_focus_flag"
REORGANIZE = "add_ideas = SOV_military_reorganization_ns"


def release_selection():
    return block(
        "hcb_release_focus",
        cond(
            flag("trial_lock"),
            "clr_country_flag = SOV_paranoia_do_not_cancel_focus_flag",
            off("trial_lock"),
        ),
        cond(
            flag("reorg_lock"), "remove_ideas = SOV_military_reorganization_ns", off("reorg_lock")
        ),
    )


def start_selection(action):
    if action == TRIAL:
        return cond(
            neg("has_country_flag = SOV_paranoia_do_not_cancel_focus_flag"),
            action,
            on("trial_lock"),
        )
    if action == REORGANIZE:
        return cond(neg("has_idea = SOV_military_reorganization_ns"), action, on("reorg_lock"))
    return ""


def clear_work():
    return seq(h("release_focus"), setv("work"), setv("days"), setv("span"))


def compile_focus(tag, tree, route):
    code = tag.lower() + "_"
    prefix = "hcb_" + code
    p = PROGRAMS[tag]
    tests = [
        block(
            prefix + "route", *(neg(fdone(resolve(tag, tree, x))) for x in p.incompatible.split())
        ),
        block(
            prefix + "manual",
            block(
                "OR",
                *(
                    f"AND = {{ NOT = {{ has_completed_focus = {name} }} focus_progress = {{ focus = {name} progress > 0 }} }}"
                    for name in tree
                ),
            ),
        ),
    ]
    effects, valid, finish, bypass, resume = [], [], [], [], []
    starters = {}
    for k, item in route.items():
        n = str(item.index)
        root = code + n
        current = eq("work", item.index)
        tests.append(block("hcb_" + root + "_path", item.base))
        allowed = seq(h(root + "_path"), item.gate)
        if item.bypass:
            tests.append(block("hcb_" + root + "_skip", item.bypass))
            allowed = seq(allowed, neg(h(root + "_skip")))
            # A bypass never receives the completion reward, even if the original
            # focus disables automatic bypass. This is the player's manual skip.
            bypass.append(
                cond(
                    seq(h(root + "_path"), item.opening, h(root + "_skip")),
                    "unlock_national_focus = " + item.name,
                    cond(fdone(item.name), add("skips"), note("Bypassed " + item.name)),
                )
            )
        tests.append(block("hcb_" + root + "_ready", allowed))
        active = h(root + ("_ready" if item.continuous_check else "_path"))
        valid.append(block("AND", current, active))
        if item.selection:
            resume.append((current, start_selection(item.selection)))
        starters[k] = (
            seq(h(root + "_ready"), item.opening),
            seq(setv("work", item.index), setv("span", item.days), note("Selected " + item.name)),
        )
        finish.append(
            (
                current,
                seq(
                    "complete_national_focus = " + item.name,
                    cond(fdone(item.name), add("fcount"), note("Completed " + item.name)),
                    block(
                        "else",
                        on("off_focus"),
                        on("focus_error"),
                        note("Stopped after failure " + item.name),
                    ),
                ),
            )
        )
    tests.append(block(prefix + "valid", block("OR", *valid)))
    # The calendar is a floor. A war can reorder the next vacancy but never
    # wipes out 69 paid days on an unrelated project.
    emergencies = [starters[k] for k in p.emergencies.split()]
    effects += [
        block(
            prefix + "select",
            *bypass,
            cond("has_war = yes", cases(emergencies)) if emergencies else "",
            cond(eq("work", 0), cases(list(starters.values()))),
        ),
        block(prefix + "finish", cases(finish), clear_work()),
        block(
            prefix + "advance",
            cond(
                seq("check_variable = { fcb_work > 0 }", neg(h(code + "valid"))),
                note("Released invalid project [?fcb_work] after [?fcb_days] days"),
                clear_work(),
            ),
            cond(eq("work", 0), h(code + "select")),
            cond(
                "check_variable = { fcb_work > 0 }",
                cond(
                    oneof(["has_political_power > 0.999", "political_power_daily > 0.999"]),
                    cases(resume),
                    setv("current_status", 1),
                    "add_political_power = -1",
                    add("spent_days"),
                    add("days"),
                    cond(
                        "check_variable = { var = fcb_days value = fcb_span compare = greater_than_or_equals }",
                        h(code + "finish"),
                    ),
                ),
                block("else", setv("current_status", 2)),
            ),
            block("else", setv("current_status", 3)),
        ),
        block(
            prefix + "focus",
            cond(h(code + "manual"), h("release_focus"), setv("current_status", 4)),
            block("else", h(code + "advance")),
        ),
    ]
    return seq(*tests), seq(*effects)
