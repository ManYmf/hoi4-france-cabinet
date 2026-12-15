"""The policy is data, not a copy of the vanilla rewards."""

FOCI = dict(
    zip(
        "PLFBGRNSACHDUVIZJKYEOMXWQT",
        [
            "form_the_popular_front",
            "reform_the_labour_laws",
            "review_foreign_policy",
            "buy_time",
            "strengthen_government_support",
            "begin_rearmament",
            "nationalize_key_industry",
            "form_the_state_arsenals",
            "reorganize_the_aviation_industry",
            "general_work_council",
            "national_champions",
            "defensive_strategems",
            "go_with_britain",
            "devalue_the_franc",
            "invest_in_the_metropole",
            "defensive_focus",
            "methodical_battle",
            "fortification_focus",
            "alpine_forts",
            "extend_the_maginot_line",
            "army_reform",
            "metropolitan_france",
            "industrial_expansion",
            "military_factories",
            "extra_research_slot",
            "dirigisme",
        ],
        strict=True,
    )
)
FOCI = {k: "FRA_" + v for k, v in FOCI.items()}
ROUTE = "".join(FOCI)
FAST = ROUTE.replace("VI", "").replace("OM", "OVIM")
# Positive gates in addition to the original prerequisites and mutually exclusive choices.
GATES = {
    "F": "NOT = { has_completed_focus = FRA_invite_communist_ministers } NOT = { has_completed_focus = FRA_utilize_the_leagues }",
    "R": "has_war_support > 0.12",
    "N": "has_idea = FRA_inefficient_economy_2",
    "C": "OR = { has_idea = FRA_inefficient_economy_1 has_idea = FRA_inefficient_economy_2 }",
    "D": "has_country_flag = FRA_strengthen_government_support_focus_flag NOT = { has_idea = FRA_strengthen_government_support_focus }",
    "U": """NOT = { has_country_flag = fcb_no_uk }
is_in_faction = no
ENG = { exists = yes has_government = democratic }
NOT = { has_war_with = ENG }""",
    "Y": "735 = { is_controlled_by = ROOT }",
    "E": """has_idea = FRA_protected_by_the_maginot_line
18 = { is_controlled_by = ROOT }
29 = { is_controlled_by = ROOT }
785 = { is_controlled_by = ROOT }""",
    "O": "NOT = { has_idea = FRA_disjointed_government }",
    "M": "any_owned_state = { is_core_of = ROOT free_building_slots = { building = industrial_complex size > 1 include_locked = yes } }",
    "Q": "amount_research_slots < 5 OR = { amount_research_slots < 4 num_of_factories > 75 }",
}
# A date-ordered priority list. Time already spent on a pre-empted item is retained only for that item.
RESEARCH = """
basic_machine_tools construction1 electronic_mechanical_engineering
improved_machine_tools advanced_machine_tools assembly_line_production streamlined_line
concentrated_industry concentrated_industry2 concentrated_industry3 concentrated_industry4 concentrated_industry5
dispersed_industry2 dispersed_industry3 dispersed_industry4 dispersed_industry5
construction2 construction3 construction4 construction5
infantry_weapons2 improved_infantry_weapons improved_infantry_weapons_2 advanced_infantry_weapons
tech_engineers2 tech_engineers3 support_weapons2 support_weapons3 support_weapons4
artillery1 artillery2 artillery3 artillery4 antiair1 antiair2 antiair3 antiair4
mechanical_computing computing_machine improved_computing_machine advanced_computing_machine
radio interwar_artillery support_weapons tech_logistics_company
tech_logistics_company2 tech_logistics_company3 tech_recon2 tech_recon3 wartime_train
improved_equipment_conversion advanced_equipment_conversion
interwar_antitank antitank1 antitank2 antitank3 antitank4
improved_radio advanced_radio tech_signal_company tech_signal_company2 tech_signal_company3
excavation1 excavation2 excavation3 excavation4 excavation5
tech_maintenance_company tech_maintenance_company2 tech_field_hospital tech_field_hospital2
""".split()
# Some technologies use the unlocked equipment's name instead of their own key.
TECH_LABELS = {
    "improved_infantry_weapons": "infantry_equipment_2",
    "advanced_infantry_weapons": "infantry_equipment_3",
    "wartime_train": "train_equipment_2",
}
# Normal production lines. One additional request per capacity band, no edits to existing lines.
PRODUCTION = [
    ("inf", 2),
    ("aa", 2),
    ("sup", 2),
    ("art", 3),
    ("inf", 5),
    ("mot", 2),
    ("rail", 1),
    ("air", 5),
    ("inf", 5),
    ("sup", 3),
    ("aa", 4),
    ("art", 4),
    ("inf", 6),
    ("mot", 3),
    ("air", 5),
    ("inf", 6),
    ("sup", 3),
    ("art", 4),
    ("aa", 4),
    ("inf", 5),
]
# After the opening allocation, keep assigning genuinely new, unassigned capacity.
# Reuse verified generic technology families. Avoid ordering the starting plane forever.
LATER_PRODUCTION = [("inf", 6), ("sup", 3), ("art", 4), ("aa", 3), ("mot", 3), ("inf", 5)]
EQUIPMENT = {
    "inf": [
        ("advanced_infantry_weapons", "infantry_equipment_3"),
        ("improved_infantry_weapons", "infantry_equipment_2"),
        ("infantry_weapons1", "infantry_equipment_1"),
    ],
    "sup": [("tech_support", "support_equipment_1")],
    "mot": [("motorised_infantry", "motorized_equipment_1")],
    "art": [
        ("artillery4", "artillery_equipment_3"),
        ("artillery1", "artillery_equipment_2"),
        ("gw_artillery", "artillery_equipment_1"),
    ],
    "aa": [
        ("antiair5", "anti_air_equipment_3"),
        ("antiair2", "anti_air_equipment_2"),
        ("interwar_antiair", "anti_air_equipment_1"),
    ],
    "rail": [("wartime_train", "train_equipment_2"), ("basic_train", "train_equipment_1")],
    "air": [
        ("iw_small_airframe", "small_plane_airframe_0"),
        ("early_fighter", "fighter_equipment_0"),
    ],
}
ADVISORS = ["FRA_gaston_henry_haye", "FRA_vincent_auriol", "FRA_zivony_peshkov"]
AVIATION = [
    ("north", "SNCAN", [29, 785, 15, 16]),
    ("west", "SNCAO", [30, 14, 23]),
    ("center", "SNCAC", [24, 33, 27, 26, 25]),
    ("south_east", "SNCASE", [735, 32, 20, 21, 851]),
    ("south_west", "SNCASO", [22, 31, 19, 25]),
]
STATES = [15, 27, 24, 30, 20, 16, 17, 18, 785, 29, 28, 19, 31, 22, 23, 25, 26, 14, 33, 806, 21, 851]
LAWS = [
    "civilian_economy",
    "low_economic_mobilisation",
    "partial_economic_mobilisation",
    "war_economy",
]
MODULES = ["focus", "science", "politics", "build", "lines", "agency"]

# Order matters. The default limit counts completed levels, including manual ones.
# (vanilla identifier, civilian factories, levels, prerequisite upgrade, technology)
AGENCY_PROJECTS = [
    ("upgrade_army_department", 5, 1, None, None),
    ("upgrade_airforce_department", 5, 1, None, None),
    ("upgrade_economy_civilian", 5, 1, None, None),
    ("upgrade_naval_department", 5, 1, None, None),
    ("upgrade_passive_defense", 5, 4, None, None),
    ("upgrade_form_department", 8, 1, None, None),
    ("upgrade_decryption_boost", 5, 2, "upgrade_form_department", None),
    ("upgrade_crypto_strength", 5, 2, "upgrade_form_department", None),
    ("upgrade_training_centers", 10, 1, None, None),
    ("upgrade_interrogation_techniques", 5, 1, None, None),
    ("upgrade_invisible_ink", 5, 1, None, None),
    ("upgrade_blueprint_stealing", 5, 1, None, None),
    ("upgrade_diplo_training", 5, 1, None, None),
    ("upgrade_anti_partisan", 5, 2, None, None),
    ("upgrade_commando_training", 5, 1, None, None),
    ("upgrade_portable_radios", 8, 1, None, "radio"),
    ("upgrade_psycho_warfare", 8, 1, None, None),
    ("upgrade_plastic_explosives", 8, 1, None, None),
    ("upgrade_suicide_pills", 5, 1, None, None),
    ("upgrade_decryption_boost_2", 10, 3, "upgrade_decryption_boost", "mechanical_computing"),
    ("upgrade_crypto_strength_2", 15, 3, "upgrade_crypto_strength", "mechanical_computing"),
]
AGENCY_DAYS = 30
AGENCY_CREATION_COST = 5
AGENCY_RESERVE = 5
AGENCY_OPENING = 5
AGENCY_STAFF = 2
