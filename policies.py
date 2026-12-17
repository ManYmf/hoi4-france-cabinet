"""Budgeted domestic laws, a small cabinet and country-specific vanilla decisions."""

from engine import (
    add,
    block,
    cases,
    cond,
    cool,
    fdone,
    flag,
    neg,
    on,
    oneof,
    seq,
)
from management import purchase
from national import note
from plan import LAWS

# Three civilian seats at most. Never replace a minister chosen by the player.
ADVISERS = {
    "USA": ("robert_taft", "henry_morgenthau", "henry_stimson"),
    "SOV": ("nikolay_voznesensky", "mikhail_kalinin", "lazar_kaganovich"),
    "CHI": ("chiang_ching_kuo", "lin_sen", "h_h_kung"),
    "PRC": ("liu_shaoqi", "dong_biwu", "zhou_enlai"),
    "JAP": ("wakatsuki_reijiro", "shun_akikusa", "gotaro_ogawa"),
    "ENG": ("philip_kerr", "maxwell_aitken", "leslie_hore_belisha"),
}
REQUIREMENTS = {
    "USA_henry_morgenthau": neg("has_idea = harry_white"),
    "USA_henry_stimson": "OR = { NOT = { date < 1940.7.1 } has_war = yes }",
    "SOV_lazar_kaganovich": fdone("SOV_finish_the_five_year_plan"),
    "CHI_lin_sen": 'has_dlc = "Waking the Tiger"',
    "ENG_philip_kerr": neg(fdone("ENG_no_further_appeasement")),
    "JAP_shun_akikusa": 'has_dlc = "La Resistance" has_intelligence_agency = yes',
    "JAP_gotaro_ogawa": fdone("JAP_form_the_great_japan_industrial_patriotic_association"),
}


def hire(t, seat):
    who = t + "_" + ADVISERS[t][seat]
    token = "mikhail_kalinin" if who == "SOV_mikhail_kalinin" else who
    allowed = ["is_hired_as_advisor = no"]
    if t == "SOV":
        allowed += [
            neg("has_character_flag = SOV_character_purged_flag"),
            neg("has_character_flag = SOV_exiled_flag"),
        ]
    guard = seq(
        "amount_taken_ideas = { amount < 3 slots = { political_advisor } }",
        "has_character = " + who,
        neg("has_idea = " + token),
        neg(flag("hired_" + who)),
        block(who, *allowed),
        REQUIREMENTS.get(who, ""),
    )
    ok = oneof(["has_idea = " + token, block(who, "is_hired_as_advisor = yes")])
    return guard, purchase(
        "activate_advisor = " + token, ok, 150, 10 + seat, who, on("hired_" + who)
    )


def law(rank):
    thresholds = {
        1: "has_war_support > 0.15",
        2: "has_war_support > 0.25",
        3: """has_war_support > 0.5
        OR = { has_government = fascism has_government = communism
               AND = { has_war = yes any_enemy_country = { ic_ratio = { tag = ROOT ratio > 0.4 } } } }""",
    }
    new = LAWS[rank]
    # Isolation must end via a native focus or event before US mobilization.
    choices = ["has_idea = " + x for x in LAWS[:rank]]
    guard = seq(oneof(choices), thresholds[rank], neg(fdone("USA_limited_intervention")))
    effect = cases(
        [
            ("has_idea = " + x, block("swap_ideas", "remove_idea = " + x, "add_idea = " + new))
            for x in LAWS[:rank]
        ]
    )
    return guard, purchase(effect, "has_idea = " + new, 150, rank, new)


def lobby():
    # Vanilla lobbying spends PP *per day*. Keep enough for the active national
    # project even when its daily cost is paid directly out of income.
    return cond(
        seq(
            'has_dlc = "Man the Guns"',
            "has_government = democratic",
            neg("has_decision = USA_small_lobby_effort"),
            neg("has_decision = USA_medium_lobby_effort"),
            neg(flag("lobby_lock")),
            oneof(
                [
                    "congress_medium_support_trigger = no",
                    block(
                        "AND",
                        "NOT = { date < 1939.7.1 }",
                        "congress_high_support_trigger = no",
                        oneof(
                            [
                                neg(fdone("USA_selective_training_act")),
                                neg(fdone("USA_two_ocean_navy_act")),
                                neg(fdone("USA_lend_lease_act")),
                            ]
                        ),
                    ),
                ]
            ),
            oneof(
                [
                    "check_variable = { senators_support < senators_total }",
                    "check_variable = { representatives_support < representatives_total }",
                ]
            ),
        ),
        cases(
            [
                (
                    oneof(
                        [
                            "has_political_power > 185",
                            block("AND", neg(flag("reserve")), "has_political_power > 35"),
                        ]
                    ),
                    seq(
                        "activate_decision = USA_medium_lobby_effort",
                        cool("lobby_lock", 46),
                        cond(
                            "has_decision = USA_medium_lobby_effort",
                            add("initiatives"),
                            note("Congress: medium lobbying"),
                        ),
                    ),
                ),
                (
                    oneof(
                        [
                            "political_power_daily > 1.3",
                            "has_political_power > 161",
                            block("AND", neg(flag("reserve")), "has_political_power > 11"),
                        ]
                    ),
                    seq(
                        "activate_decision = USA_small_lobby_effort",
                        cool("lobby_lock", 31),
                        cond(
                            "has_decision = USA_small_lobby_effort",
                            add("initiatives"),
                            note("Congress: small lobbying"),
                        ),
                    ),
                ),
            ]
        ),
    )


def special(t):
    if t == "USA":
        return lobby()
    if t == "CHI":
        # The original complete_effect deducts 75 XP. No scripted XP grants or double charges.
        return cond(
            seq(
                fdone("CHI_army_reform"),
                "has_army_experience > 74.999",
                oneof([f"has_idea = CHI_army_corruption_{i}" for i in (1, 2, 3)]),
                neg("has_decision = CHI_army_reform"),
                neg(flag("reform_lock")),
            ),
            "activate_decision = CHI_army_reform",
            cool("reform_lock", 91),
            cond("has_decision = CHI_army_reform", add("initiatives"), note("Army reform started")),
        )
    if t == "SOV":
        return cond(
            seq(
                "has_country_flag = SOV_paranoia_system_active_flag",
                "check_variable = { SOV_paranoia > 24 }",
                "check_variable = { SOV_paranoia_calm_down_stalin_decision_cost = 25 }",
                neg("has_decision = SOV_forge_production_reports"),
                neg(flag("reports_lock")),
            ),
            purchase(
                "activate_decision = SOV_forge_production_reports",
                "has_decision = SOV_forge_production_reports",
                25,
                20,
                "SOV_forge_production_reports",
                seq(cool("reports_lock", 270), add("initiatives")),
            ),
        )
    return ""


def policy(t):
    # A political-power adviser pays back fastest when hired early. Emergencies
    # and the highest affordable mobilization tier precede secondary appointments.
    tasks = [mobilize(), law(3)]
    if t in ("USA", "ENG", "CHI", "PRC"):
        tasks.append(hire(t, 0))
    tasks.append(law(2))
    if t not in ("USA", "ENG", "CHI", "PRC"):
        tasks.append(hire(t, 0))
    tasks += [first_bonds(), hire(t, 1), hire(t, 2), law(1)]
    return block(
        "hcb_" + t.lower() + "_policy",
        special(t),
        cond(seq(neg(flag("off_politics")), "has_political_power > 149.999"), cases(tasks)),
    )


def mobilize():
    # One step at a time, with a delay for new manpower to enter the pool.
    choices = [
        ("volunteer_only", "limited_conscription", "has_war_support > 0.1"),
        (
            "limited_conscription",
            "extensive_conscription",
            "has_war_support > 0.2 OR = { has_government = communism has_government = fascism enemies_strength_ratio > 0.5 }",
        ),
    ]
    return seq(
        "has_war = yes",
        "has_manpower < 125000",
        "manpower_per_military_factory < 2000",
        neg(flag("recruitment_review")),
        neg("has_idea = undisturbed_isolation"),
        neg("has_idea = isolation"),
        neg("has_country_flag = ENG_cannot_increase_conscription_law"),
        oneof([block("AND", "has_idea = " + old, condition) for old, _, condition in choices]),
    ), cases(
        [
            (
                "has_idea = " + old,
                purchase(
                    block("swap_ideas", "remove_idea = " + old, "add_idea = " + new),
                    "has_idea = " + new,
                    150,
                    21,
                    new,
                    cool("recruitment_review", 180),
                ),
            )
            for old, new, _ in choices
        ]
    )


def first_bonds():
    # Limit the cabinet to the first issue. Subsequent issues have a rising
    # price and a war-support penalty. A prior manual issue disqualifies it.
    name = "war_bonds"
    guard = seq(
        "has_war = yes",
        neg(flag("bonds")),
        neg("has_decision = war_bonds"),
        neg("has_variable = GER_war_bonds_var"),
        neg("has_variable = GER_war_bonds_war_support_var"),
        oneof(
            [
                "AND = { OR = { has_government = democratic has_government = communism } has_war_support > 0.79 }",
                "AND = { has_government = fascism has_war_support > 0.89 }",
                "AND = { has_government = neutrality has_war_support > 0.84 has_stability > 0.7 }",
            ]
        ),
    )
    return guard, purchase(
        "activate_decision = " + name,
        "has_decision = " + name,
        50,
        22,
        name,
        seq(on("bonds"), add("initiatives")),
    )
