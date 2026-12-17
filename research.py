"""Country-specific research priorities sharing a single catalogue of checks and clocks."""

from collections import defaultdict
from math import ceil

from engine import (
    add,
    block,
    call,
    cases,
    cond,
    eq,
    neg,
    on,
    oneof,
    researching,
    seq,
    setv,
    tech_done,
    tm,
)
from national import h, note, predicate
from plan import RESEARCH, TECH_LABELS

# The two doctrine alternatives below differ only in which industrial path is
# started. Later tiers always follow the actual path in the save.
GROUPS = {
    "tools": """basic_machine_tools construction1 electronic_mechanical_engineering
    improved_machine_tools advanced_machine_tools assembly_line_production streamlined_line""",
    "dense": "concentrated_industry",
    "spread": "dispersed_industry",
    "works": """construction2 construction3 construction4 construction5
    concentrated_industry2 dispersed_industry2 concentrated_industry3 dispersed_industry3
    concentrated_industry4 dispersed_industry4 concentrated_industry5 dispersed_industry5""",
    "labs": """mechanical_computing computing_machine improved_computing_machine
    advanced_computing_machine radio improved_radio advanced_radio""",
    "basics": """infantry_weapons infantry_weapons1 tech_support tech_engineers
    gw_artillery tech_trucks motorised_infantry basic_train support_weapons""",
    "land": """infantry_weapons2 improved_infantry_weapons advanced_infantry_weapons
    improved_infantry_weapons_2 support_weapons2 support_weapons3 support_weapons4
    tech_engineers2 tech_engineers3 interwar_artillery artillery1 artillery2 artillery3
    artillery4 interwar_antiair antiair1 antiair2 antiair3 antiair4""",
    "supply": """tech_logistics_company tech_logistics_company2 wartime_train
    tech_logistics_company3 tech_recon tech_recon2 tech_recon3
    tech_maintenance_company tech_maintenance_company2 tech_maintenance_company3""",
    "specialists": """tech_mountaineers tech_mountaineers2 tech_mountaineers3
    tech_field_hospital tech_field_hospital2 tech_field_hospital3 infantry_at infantry_at2
    tech_signal_company tech_signal_company2 tech_signal_company3 night_vision""",
    "air": """iw_small_airframe engines_1 basic_small_airframe engines_2 aa_lmg
    improved_small_airframe engines_3 aa_hmg advanced_small_airframe engines_4
    survivability_studies range_improvements early_bombs aa_cannon_1 aa_cannon_2
    early_fighter fighter1 fighter2 fighter3 CAS1 CAS2 CAS3""",
    "patrol": """iw_medium_airframe basic_medium_airframe improved_medium_airframe
    advanced_medium_airframe air_torpedoe_1 air_torpedoe_2 air_torpedoe_3
    naval_bomber1 naval_bomber2 naval_bomber3""",
    "signals": """cavity_magnatron centimetric_radar phased_array monopulse_radar
    basic_encryption basic_decryption improved_encryption improved_decryption
    advanced_encryption advanced_decryption""",
    "fleet": """early_ship_hull_light basic_ship_hull_light sonar improved_sonar
    basic_depth_charges improved_depth_charges improved_ship_hull_light damage_control_1
    damage_control_2 advanced_sonar advanced_depth_charges advanced_ship_hull_light
    damage_control_3 early_destroyer basic_destroyer improved_destroyer advanced_destroyer""",
    "ocean": """early_ship_hull_carrier basic_ship_hull_carrier improved_ship_hull_carrier
    advanced_ship_hull_carrier mtg_transport mtg_landing_craft mtg_tank_landing_craft
    transport landing_craft tank_landing_craft marines marines2 marines3""",
    "mobility": """gwtank_chassis basic_light_tank_chassis basic_medium_tank_chassis
    improved_medium_tank_chassis advanced_medium_tank_chassis armor_tech_1 engine_tech_1
    armor_tech_2 engine_tech_2 armor_tech_3 engine_tech_3 mechanised_infantry mechanised_infantry2
    gwtank basic_light_tank improved_light_tank basic_medium_tank improved_medium_tank""",
    "resources": """excavation1 excavation2 excavation3 excavation4 excavation5
    fuel_silos fuel_refining fuel_refining2 fuel_refining3 fuel_refining4 fuel_refining5""",
    "synthetic": """synth_oil_experiments oil_processing rubber_processing improved_rubber_processing
    advanced_rubber_processing improved_oil_processing advanced_oil_processing""",
    "reserve": " ".join(RESEARCH),
    # Two initial slots. Keep the early support projects, then put the
    # industrial base ahead of motorization and rail technologies.
    "base_area": "infantry_weapons infantry_weapons1 tech_support",
}
ORDER = {
    "USA": "tools dense works labs air basics fleet ocean land resources signals patrol supply mobility specialists synthetic reserve",
    "ENG": "tools spread works labs air basics signals fleet land supply patrol ocean resources mobility specialists synthetic reserve",
    "SOV": "tools dense works basics labs land mobility air supply resources specialists signals synthetic reserve fleet patrol ocean",
    "JAP": "tools spread works basics land labs air resources fleet ocean supply patrol synthetic signals specialists mobility reserve",
    "CHI": "tools spread works basics land supply labs specialists resources signals air mobility reserve",
    "PRC": "base_area tools dense works basics land supply specialists labs resources signals mobility air reserve",
}

DLC = {
    "bba_air_techs_folder": ("By Blood Alone", True),
    "air_techs_folder": ("By Blood Alone", False),
    "mtgnavalfolder": ("Man the Guns", True),
    "mtgnavalsupportfolder": ("Man the Guns", True),
    "naval_folder": ("Man the Guns", False),
    "nsb_armour_folder": ("No Step Back", True),
    "armour_folder": ("No Step Back", False),
}
SLOTS = 8
CATALOGUE = list(dict.fromkeys(k for group in GROUPS.values() for k in group.split()))


def priority(tag):
    return list(dict.fromkeys(k for group in ORDER[tag].split() for k in GROUPS[group].split()))


def labels(tech):
    result = {}
    for k in CATALOGUE:
        equip = tech[k].get("enable_equipments")
        result[k] = TECH_LABELS.get(k, equip[0].key if equip else k)
    return result


def research(tech):
    parents = defaultdict(list)
    for name, item in tech.items():
        for p in item.all("path"):
            parents[p.get("leads_to_tech")].append(name)
    numbers = {k: i for i, k in enumerate(CATALOGUE, 1)}
    tests, effects = [], []
    for k, i in numbers.items():
        item = tech[k]
        if not item.get("folder") or float(item.get("research_cost", 0)) <= 0:
            raise ValueError(f"Unsupported technology {k}")
        year = int(item.get("start_year", 1936))
        if year > 1944:
            raise ValueError(f"Beyond campaign window: {k}")
        rules = [neg(tech_done(k)), neg(researching(k))]
        if year > 1936:
            rules.append(neg(f"date < {year}.1.1"))
        folder = item.get("folder").get("name")
        if folder in DLC:
            name, selected = DLC[folder]
            has = f'has_dlc = "{name}"'
            rules.append(has if selected else neg(has))
        if "encryption" in k or "decryption" in k:
            rules.append(neg('has_dlc = "La Resistance"'))
        if parents[k]:
            rules.append(oneof([tech_done(x) for x in parents[k]]))
        rules += [tech_done(x.key) for x in item.get("dependencies", [])]
        for x in item.get("XOR", []):
            rules.extend([neg(tech_done(x.key)), neg(researching(x.key))])
        rules += [predicate(item.get("allow", [])), "can_research = " + k]
        tests.append(block("hcb_tech_" + str(i), *rules))
        needed = ceil(float(item.get("research_cost")) * 110 * 1000) / 1000
        effects.append(
            block(
                "hcb_study_" + str(i),
                "subtract_from_temp_variable = { fcb_free = 1 }",
                add("labs"),
                tm("choice", i),
                h("remember"),
                add("research_" + str(i), "fcb_rate"),
                cond(
                    f"check_variable = {{ var = fcb_research_{i} value = {needed:g} compare = greater_than_or_equals }}",
                    f"set_technology = {{ {k} = 1 popup = no }}",
                    cond(
                        tech_done(k),
                        add("rcount"),
                        setv("research_" + str(i)),
                        note("Researched " + k),
                    ),
                    block(
                        "else",
                        on("off_science"),
                        on("science_error"),
                        tm("free", 0),
                        note("Research failed " + k),
                    ),
                ),
            )
        )
    effects.append(
        block(
            "hcb_remember",
            cases(
                [(eq("labs", i), setv("task" + str(i), "fcb_choice")) for i in range(1, SLOTS + 1)]
            ),
        )
    )
    for tag in ORDER:
        # Once an item is finished the newly freed slot is reusable tomorrow.
        checks = [
            f"if = {{ limit = {{ check_variable = {{ fcb_free > 0 }} hcb_tech_{numbers[k]} = yes }} hcb_study_{numbers[k]} = yes }}"
            for k in priority(tag)
        ]
        effects.append(block("hcb_" + tag.lower() + "_science", *checks))
    effects.append(
        block(
            "hcb_research",
            call("count_slots"),
            setv("labs"),
            *(setv("task" + str(i)) for i in range(1, SLOTS + 1)),
            tm("rate", 1),
            "add_to_temp_variable = { fcb_rate = modifier@research_speed_factor }",
            "clamp_temp_variable = { var = fcb_rate min = 0.1 max = 2 }",
            f"clamp_temp_variable = {{ var = fcb_free min = 0 max = {SLOTS} }}",
            cases([("tag = " + t, h(t.lower() + "_science")) for t in ORDER]),
        )
    )
    return seq(*tests), seq(*effects)
