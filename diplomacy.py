"""Narrow game-only historical windows. No goals, treaties or AI actions are manufactured."""

from dataclasses import dataclass

from engine import add, block, cases, cond, cool, eq, fdone, flag, neg, off, oneof, seq, setv, tm
from national import h, note


@dataclass(frozen=True)
class Window:
    """The opening day is inclusive, the closing day exclusive."""

    start: str
    stop: str
    target: str
    # Direct entries require a completed native focus AND its exact goal type.
    focus: str = ""
    goal: str = ""
    partner: str = ""
    gate: str = ""
    overlord: str = ""


WINDOWS = {
    "JAP": (
        Window(
            "1941.12.7",
            "1943.1.1",
            "PHI",
            "JAP_strike_the_southern_road",
            "puppet_wargoal_focus",
            overlord="USA",
        ),
        Window(
            "1941.12.8",
            "1943.1.1",
            "MAL",
            "JAP_strike_the_southern_road",
            "annex_everything",
            overlord="ENG",
        ),
        Window(
            "1941.12.8",
            "1943.1.1",
            "INS",
            "JAP_strike_the_southern_road",
            "annex_everything",
            overlord="HOL",
        ),
    ),
    "SOV": (
        Window(
            "1939.11.30",
            "1940.3.13",
            "FIN",
            "SOV_secure_leningrad",
            "take_state",
            gate="146 = { is_owned_by = FIN } NOT = { has_war_with = GER } FIN = { is_in_faction = no }",
        ),
    ),
    "ENG": (
        Window(
            "1939.9.3", "1940.1.1", "GER", partner="POL", gate="GER = { has_government = fascism }"
        ),
        Window("1941.12.8", "1943.1.1", "JAP", partner="MAL"),
    ),
    "USA": (
        Window("1941.12.7", "1943.1.1", "JAP", partner="PHI"),
        Window(
            "1941.12.11",
            "1945.1.1",
            "GER",
            partner="ENG",
            gate="has_war_with = JAP GER = { has_government = fascism }",
        ),
        Window(
            "1941.12.11",
            "1945.1.1",
            "ITA",
            partner="ENG",
            gate="has_war_with = GER ITA = { has_government = fascism }",
        ),
    ),
    "CHI": (Window("1937.7.7", "1945.1.1", "JAP", partner="PRC"),),
    "PRC": (Window("1937.7.7", "1945.1.1", "JAP", partner="CHI"),),
}


def action(w):
    opponent = w.target
    war = "has_war_with = " + opponent
    gates = [
        neg(f"date < {w.start}"),
        f"date < {w.stop}",
        "is_subject = no",
        block(opponent, "exists = yes", "has_capitulated = no", "has_civil_war = no"),
        neg(war),
        neg("is_ally_with = " + opponent),
        neg("has_war_together_with = " + opponent),
        neg("has_non_aggression_pact_with = " + opponent),
        neg("has_guaranteed = " + opponent),
        w.gate,
    ]
    if w.overlord:
        # Inspect both sides of a dependency. An agreement with its overlord
        # must not be sidestepped by selecting the subject as the target.
        gates += [
            block(opponent, "is_subject_of = " + w.overlord),
            neg("is_in_faction_with = " + w.overlord),
            neg("is_ally_with = " + w.overlord),
            neg("has_war_together_with = " + w.overlord),
            neg("has_non_aggression_pact_with = " + w.overlord),
            neg("has_guaranteed = " + w.overlord),
        ]
    if w.partner:
        friend = w.partner
        ties = ["is_in_faction_with = " + friend, "has_subject = " + friend]
        if friend == "POL":
            ties.append("has_guaranteed = POL")
        gates += [
            oneof(ties),
            neg("has_war_with = " + friend),
            block(
                friend,
                "exists = yes",
                "has_capitulated = no",
                "has_civil_war = no",
                "has_defensive_war_with = " + opponent,
            ),
        ]
        effect = block(
            "add_to_war",
            "targeted_alliance = " + friend,
            "enemy = " + opponent,
            "hostility_reason = asked_to_join",
            "single_target_only = yes",
        )
    else:
        gates += [
            fdone(w.focus),
            "can_declare_war_on = " + opponent,
            block("has_wargoal_against", "target = " + opponent, "type = " + w.goal),
        ]
        fields = ["target = " + opponent, "type = " + w.goal]
        if w.goal == "take_state":
            fields.append("generator = { 146 }")
        effect = block("declare_war_on", *fields)
    result = seq(
        effect,
        cool("foreign_check", 2),
        cond(war, add("entries"), note("Entered historical war with " + opponent)),
        block("else", cool("foreign_check", 14), note("Waiting for war confirmation " + opponent)),
    )
    return seq(*gates), result


def diplomacy(tag):
    return block(
        "hcb_" + tag.lower() + "_foreign",
        cond(neg(flag("foreign_check")), cases([action(w) for w in WINDOWS[tag]])),
    )


# Chinese foreign aid projects need the other country's opinion of the player.
# Use the ordinary diplomatic action. Never set opinion or grant a treaty here.
SPONSORS = ("SOV", "ENG", "USA")


def relation(sponsor, active):
    return block(
        "diplomatic_relation",
        "country = " + sponsor,
        "relation = improve_relation",
        "active = " + ("yes" if active else "no"),
    )


def end_contacts():
    return block(
        "hcb_end_contacts",
        cases(
            [
                (
                    eq("envoy", index),
                    seq(
                        cond(block(target, "exists = yes"), relation(target, False)),
                        note("Ended outreach to " + target),
                        setv("envoy"),
                        off("envoy_term"),
                    ),
                )
                for index, target in enumerate(SPONSORS, 1)
            ]
        ),
    )


def contact_conditions(tag, target, projects):
    opening = {
        "SOV": fdone("CHI_mission_to_the_soviet_union"),
        "ENG": fdone("CHI_british_cooperation") if tag == "CHI" else neg("date < 1941.12.8"),
        "USA": fdone("CHI_mission_to_the_us") if tag == "CHI" else neg("date < 1944.5.1"),
    }
    # Check unfinished branches including their native prerequisites and
    # earliest dates, without assuming that the support check itself is met.
    branches = [
        block("AND", h(f"{tag.lower()}_{item.index}_path"), item.opening)
        for item in projects.values()
        if target + "_will_support" in item.gate
    ]
    if not branches:
        raise ValueError(f"No matching aid branch for {tag} and {target}")
    return seq(
        "date < 1945.1.1",
        fdone("CHI_invite_foreign_investors"),
        opening[target],
        neg("has_war_with = " + target),
        neg("is_in_faction_with = " + target),
        block(
            target,
            "exists = yes",
            "has_capitulated = no",
            "has_civil_war = no",
            "has_government = " + ("communism" if target == "SOV" else "democratic"),
            neg("is_in_faction_with = JAP"),
        ),
        oneof(branches),
    )


def contact_budget(minimum):
    return oneof(
        [
            f"has_political_power > {minimum + 149}.999",
            block("AND", neg(flag("reserve")), f"has_political_power > {minimum - 1}.999"),
        ]
    )


def contacts(tag, projects):
    if tag not in ("CHI", "PRC"):
        return ""
    ongoing, starts = [], []
    for index, target in enumerate(SPONSORS, 1):
        lock = "outreach_" + target
        allowed = contact_conditions(tag, target, projects)
        opinion = f"{target}.opinion@{tag}"
        keep = seq(
            flag("envoy_term"),
            contact_budget(15),
            allowed,
            block(target, "has_opinion = { target = ROOT value < 95 }"),
        )
        ongoing.append(
            (
                eq("envoy", index),
                seq(
                    cond(
                        keep,
                        tm("opinion_today", opinion),
                        cond(
                            "check_variable = { fcb_opinion_today > fcb_opinion_last }",
                            setv("flat_days"),
                        ),
                        block("else", add("flat_days")),
                        setv("opinion_last", opinion),
                        cond(
                            "check_variable = { fcb_flat_days > 4 }",
                            h("end_contacts"),
                            cool(lock, 180),
                        ),
                    ),
                    block("else", h("end_contacts")),
                ),
            )
        )
        begin = seq(
            neg(flag(lock)),
            allowed,
            block(target, "has_opinion = { target = ROOT value < 83 }"),
            neg(f"check_variable = {{ fcb_prior_{target} < {opinion} }}"),
        )
        # In 1.20.2 the action starts charging daily maintenance immediately,
        # but does not collect the 10 PP initiation fee. If the action was
        # already running, income stays unchanged: do not claim or cancel it.
        start = seq(
            cool(lock, 80),
            tm("initial_income", "political_power_daily"),
            tm("initial_balance", "political_power"),
            relation(target, True),
            tm("new_income", "political_power_daily"),
            tm("new_balance", "political_power"),
            cond(
                "check_variable = { fcb_initial_income > fcb_new_income }",
                cond(eq("initial_balance", "fcb_new_balance"), "add_political_power = -10"),
                setv("envoy", index),
                setv("opinion_last", opinion),
                setv("flat_days"),
                add("visits"),
                add("paid", 10),
                cool("envoy_term", 45),
                note("Started outreach to " + target),
            ),
        )
        starts.append((begin, start))
    return block(
        "hcb_" + tag.lower() + "_contacts",
        cond(
            eq("envoy", 0),
            # Compare opinions over four days. Skip a country already warming
            # to the player even if no cabinet action is on record.
            cond(
                seq(
                    "date < 1945.1.1",
                    neg(flag("contacts_check")),
                    fdone("CHI_invite_foreign_investors"),
                ),
                cond(seq(flag("contacts_sample"), contact_budget(40)), cases(starts)),
                *(setv("prior_" + s, f"{s}.opinion@{tag}") for s in SPONSORS),
                cool("contacts_check", 4),
                cool("contacts_sample", 6),
            ),
        ),
        block("else", cases(ongoing)),
    )
