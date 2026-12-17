"""Original cabinet priorities. Names resolve against the selected base-game focus tree.

Read top down, take the first playable entry at a vacancy. A calendar gate is the
earliest START of a project, not a promise to complete it on a fixed date.
"""

from dataclasses import dataclass

TREES = {
    "USA": ("usa", "usa_focus"),
    "SOV": ("soviet", "soviet_focus"),
    "CHI": ("china_nationalist", "china_nationalist_focus"),
    "PRC": ("china_communist", "china_communist_focus"),
    "JAP": ("japan", "japan_wtt_focus"),
    "ENG": ("uk", "british_focus"),
}


@dataclass(frozen=True)
class Program:
    priorities: str
    gates: dict[str, str]
    foreign: str
    incompatible: str
    emergencies: str = ""
    government: str = "democratic"


def since(date):
    # Tag-specific daily hooks run at different hours. An exclusive check on
    # the preceding day can pass several hours before the intended date.
    return f"NOT = {{ date < {date} }}"


def crisis(date, enemy=None):
    war = "has_war = yes" if not enemy else f"has_war_with = {enemy}"
    return f"OR = {{ {war} {since(date)} }}"


USA = Program(
    """
    continue_the_new_deal wpa agricultural_adjustment_act fair_labour_standards_act
    federal_housing_act neutrality_act arsenal_of_democracy scientist_haven
    the_giant_wakes wartime_industry office_of_scientific_research_and_development
    war_department war_plans_division intervention_in_asia war_plan_orange
    air_war_plans_division intervention_in_europe war_plan_black
    selective_training_act two_ocean_navy_act lend_lease_act destroyers_for_bases
    military_construction USACE_projects defense_of_the_pacific
    war_plan_yellow strategic_bombing escort_fighters maritime_commission liberty_ships
    louisiana_maneuvers support_rock_island tank_experiments
    rubber_reserve_company army_of_the_united_states fund_the_navy bureau_of_ships
    carrier_primacy bureau_of_aeronautics naval_radar build_the_pentagon
    combined_bomber_offensive escort_effort convoy_tactics expand_the_USMC
    amphibious_operations tank_destroyer_doctrine armored_infantry airborne_divisions
    first_special_service_force manhattan_project womens_armed_service_integration_act
    fleet_submarines unrestricted_submarine_warfare intervention_in_the_americas
    reinforce_monroe_doctrine war_plan_gray hemisphere_defense
    """,
    {
        "selective_training_act": crisis("1940.6.1"),
        "two_ocean_navy_act": crisis("1940.5.1"),
        "destroyers_for_bases": crisis("1940.7.1"),
        "lend_lease_act": crisis("1941.1.1"),
        "hemisphere_defense": "is_in_faction_with = ENG is_faction_leader = no",
        "manhattan_project": since("1942.6.1"),
        "womens_armed_service_integration_act": crisis("1944.1.1"),
    },
    "destroyers_for_bases lend_lease_act defense_of_the_pacific hemisphere_defense",
    "reestablish_the_gold_standard limited_intervention suspend_the_presecution",
    "the_giant_wakes wartime_industry selective_training_act military_construction two_ocean_navy_act",
)

SOV = Program(
    """
    the_path_of_marxism_leninism the_centre the_stalin_constitution
    the_zinovyevite_terrorist_center the_anti_soviet_trotskyist_center
    the_workers_dictatorship the_military_conspiracy the_bloc_of_rights_and_trotskyites
    heavy_industry infrastructure_effort_nsb finish_the_five_year_plan
    the_comintern send_military_advisors_to_spain national_specialists develop_the_urals
    eastern_development the_ussr_academy_of_sciences
    the_threat_from_the_land_of_the_rising_sun support_the_kuomintang
    baltic_security claims_in_baltic secure_leningrad claims_on_poland claim_on_bessarabia
    third_five_year_plan shift_to_armaments_production optimize_production_lines
    strengthen_the_mobilization_plan restore_cossack_units rehabilitated_military
    found_the_pcdi pc_of_mechanical_engineering the_means_to_wage_war
    military_engineering_university leningrad_polytechnical_institute
    military_reorganization national_academies_of_sciences
    addressing_internal_affairs expand_the_agitprop the_new_soviet_woman
    desperate_measures lessons_of_war an_adaptable_army swap_to_political_advisors
    the_glory_of_the_red_army transpolar_flights expand_the_aircraft_industry
    increase_aircraft_production ground_support the_modern_war_in_the_skies
    development_of_tankograd superior_war_machines pc_of_mortar_armament
    soviet_artillery merge_tank_and_materiel_plants improve_railway_network
    steel_casting_industry synthetic_rubber oil_production
    positive_heroism revive_the_stakhanovite_movement war_heroes
    the_komsomol socialism_in_one_country stalins_cult_of_personality
    the_molotov_line the_defense_of_moscow organization_of_the_partisans
    smersh foster_flying_clubs women_in_aviation raskovas_aviation_group
    expand_aviation_institutes modernize_aircraft_facilities merge_aircraft_plants
    found_the_jet_institute restoration_and_development fourth_five_year_plan
    nkvd_primacy expand_the_red_fleet pc_of_the_ussr_navy submarine_warfare
    reinforce_northern_naval_bases reinforce_eastern_naval_bases
    expand_shipbuilding_plants merge_naval_plants an_oceangoing_navy advanced_maneuvers
    """,
    {
        "baltic_security": since("1938.11.1"),
        "claims_in_baltic": since("1939.6.1"),
        "secure_leningrad": "NOT = { date < 1939.9.6 } date < 1940.3.13 NOT = { has_war_with = GER }",
        "claims_on_poland": since("1939.8.23"),
        "claim_on_bessarabia": "NOT = { date < 1940.4.1 } date < 1941.6.22",
        "military_reorganization": "OR = { has_war = no has_completed_focus = SOV_lessons_of_war }",
        "the_molotov_line": since("1939.11.1"),
    },
    """send_military_advisors_to_spain the_threat_from_the_land_of_the_rising_sun
    support_the_kuomintang baltic_security claims_in_baltic secure_leningrad
    claims_on_poland claim_on_bessarabia""",
    "the_left_opposition the_right_opposition beaten_but_not_defeated",
    """strengthen_the_mobilization_plan desperate_measures the_defense_of_moscow
    rehabilitated_military lessons_of_war an_adaptable_army swap_to_political_advisors
    organization_of_the_partisans""",
    "communism",
)

CHI = Program(
    """
    unified_industrial_planning expand_the_academica_sinica rural_reconstruction_movement
    military_affairs_commission army_reform three_principles_of_the_people nationalism
    foreign_threats united_front pick_a_fight_with_japan war_of_resistance
    industrial_evacuations invite_foreign_investors mission_to_germany
    mission_to_the_soviet_union invite_soviet_advisers the_soviet_volunteer_group
    british_cooperation burma_road mission_to_the_us hire_chennault
    financial_policy price_controls reform_the_national_bank
    democracy constitutional_reform republicanism executive_yuan
    welfare land_tax_reform refugee_relief_agency new_life_movement
    mining_commission develop_the_hanyan_arsenal taiyuan_arsenal chemical_research_institute
    60_divisions_plan bureau_of_investigation_and_statistics whampoa_military_academy
    fighter_purchases camco invite_the_flying_tigers the_hump ledo_road
    construction_battalions modern_logistics chinese_expeditionary_force
    sino_american_cooperative_organization local_fighter_production local_bomber_production
    the_chu_x_po rapprochement_with_soviet_union purchase_tanks experimental_mechanised_unit
    combined_arms_warfare hire_soviet_designer joint_tank_development
    elite_mountaineers heavy_weapons renegotiate_the_unequal_treaties
    unemployment_assistance free_hospitals rural_schooling
    scorched_earth_tactics forced_conscription dare_to_die_corps war_of_national_liberation
    fortify_shanghai the_chinese_hindenburg_line grain_tax
    investment_into_shipbuilding order_destroyers train_marines light_cruiser_project
    heavy_cruiser_project naval_aviation carrier_air_wing
    """,
    {
        "pick_a_fight_with_japan": "has_war_with = JAP",
        "war_of_resistance": "has_war_with = JAP",
        "mission_to_germany": "date < 1938.6.1",
        # These civic projects leave the ruling party in office. The native
        # republicanism reward can help obtain British and American support.
        "democracy": since("1939.1.1"),
        "invite_the_flying_tigers": since("1941.1.1"),
        "the_hump": since("1941.12.1"),
        "ledo_road": since("1942.11.1"),
        "scorched_earth_tactics": "has_war_with = JAP",
        "forced_conscription": "has_war_with = JAP has_manpower < 250000",
        "war_of_national_liberation": "has_war_with = JAP",
    },
    """foreign_threats united_front pick_a_fight_with_japan mission_to_germany
    rapprochement_with_soviet_union chinese_expeditionary_force war_of_national_liberation
    the_soviet_volunteer_group invite_the_flying_tigers""",
    # The wartime alliance itself bypasses anti_communism. Its parent is
    # sufficient evidence that a player chose the incompatible branch.
    "prioritize_the_interior collaboration_with_the_japanese",
    """military_affairs_commission army_reform three_principles_of_the_people nationalism
    foreign_threats united_front pick_a_fight_with_japan war_of_resistance industrial_evacuations
    financial_policy price_controls invite_foreign_investors british_cooperation burma_road
    mission_to_the_us hire_chennault invite_the_flying_tigers the_hump""",
    "neutrality",
)

PRC = Program(
    """
    land_redistribution strengthen_the_central_secretariat agrarian_socialism
    the_yanan_base_area prepare_for_war_with_japan government_of_national_defense
    enforce_the_three_rules literacy_programs china_medical_university
    focus_on_china infiltration CHI_invite_foreign_investors CHI_mission_to_the_soviet_union
    revolutionary_military_commission
    anti_japanese_expedition provoke_japan mobile_warfare
    central_military_commission peoples_liberation_army form_the_academy_of_sciences
    ban_the_opium_trade abolish_the_land_rent military_intelligence_department
    central_security_bureau 100_regiments_campaign rectification_campaign peoples_volunteer_army maoism
    CHI_invite_soviet_advisers CHI_rapprochement_with_soviet_union
    CHI_the_soviet_volunteer_group CHI_elite_mountaineers CHI_heavy_weapons
    CHI_purchase_tanks CHI_hire_soviet_designer CHI_joint_tank_development
    CHI_experimental_mechanised_unit CHI_combined_arms_warfare
    CHI_renegotiate_the_unequal_treaties socialism_with_chinese_characteristics
    CHI_british_cooperation CHI_mission_to_the_us CHI_burma_road CHI_construction_battalions
    CHI_hire_chennault CHI_fighter_purchases CHI_camco CHI_the_chu_x_po
    CHI_local_fighter_production CHI_local_bomber_production
    CHI_the_hump CHI_ledo_road CHI_modern_logistics
    CHI_investment_into_shipbuilding CHI_order_destroyers CHI_train_marines
    CHI_light_cruiser_project CHI_heavy_cruiser_project CHI_naval_aviation
    """,
    {
        "government_of_national_defense": "NOT = { date < 1936.11.1 } NOT = { has_war_with = CHI }",
        "provoke_japan": "has_war_with = JAP",
        "100_regiments_campaign": "NOT = { date < 1940.6.1 } has_war_with = JAP",
        "rectification_campaign": since("1942.1.1"),
        "peoples_volunteer_army": since("1943.1.1"),
        "maoism": since("1944.1.1"),
        "CHI_mission_to_the_us": since("1944.5.1"),
        "CHI_british_cooperation": since("1941.12.8"),
        "socialism_with_chinese_characteristics": "is_in_faction_with = CHI",
    },
    """government_of_national_defense anti_japanese_expedition provoke_japan
    CHI_rapprochement_with_soviet_union CHI_british_cooperation CHI_mission_to_the_us
    CHI_the_soviet_volunteer_group socialism_with_chinese_characteristics""",
    "marxist_orthodoxy social_democracy_focus CHI_collaboration_with_the_japanese",
    """prepare_for_war_with_japan government_of_national_defense focus_on_china infiltration
    CHI_invite_foreign_investors CHI_mission_to_the_soviet_union
    revolutionary_military_commission anti_japanese_expedition provoke_japan mobile_warfare
    100_regiments_campaign central_military_commission peoples_liberation_army""",
    "communism",
)


JAP = Program(
    """
    reinforce_the_beijing_garrison strike_the_southern_road
    ministry_of_commerce_and_industry increase_armament_spending
    promulgate_the_military_ministers_system the_imperial_defense_plan
    the_harakiri_debate konoes_first_cabinet revisit_the_thirteen_demands
    establish_mongol_military_government hokushin_ron
    expand_kawagoe_army_arsenal establish_showa_aircraft_idnsutry
    expand_hiratsuka_navy_arsenal imperial_headquarters_liasion_conference
    rely_on_supremacy_of_the_will enact_the_national_conscription_law
    sea_national_spiritual_mobliization_movement sea_state_general_mobilization_law
    form_the_central_economic_council expand_the_showa_research_association
    ministry_of_colonial_affairs new_order_in_east_asia strategic_offensives
    enact_religious_organizations_law new_order_movement
    nanshin_ron demand_tonkinese_bases sea_tripartite_pact
    imperial_rule_assistance_association sea_greater_east_asian_co_properity_sphere
    soviet_japanese_neutrality_pact occupy_indochina sea_pressure_siam expand_navy_technical_department
    prepare_the_southern_front balanced_naval_approach form_the_kido_butai
    naval_armaments_program approach_mitsubishi approach_yasuda fund_the_riken_institute
    sea_guide_the_zaibatsus form_the_great_japan_industrial_patriotic_association
    manchuria_five_year_plan establish_manchuria_airplane_manufacturing_company
    develop_new_fighters modern_bombers form_cabinet_intelligence_bureau
    crackdown_on_foreign_agents intensify_anti_guerilla_operations
    reorganize_the_united_autonomous_government mengjiang_united_autonomous_government
    reorganized_national_government invest_in_senbu develop_the_chinese_resources
    formalize_the_tonarigumi ichioku_isshin tojos_premiership
    sea_national_defense_state issue_the_senjinkun_military_code
    issue_the_shinmin_no_michi_manifesto fund_propaganda_films
    unsinkable_aircraft_carriers isolate_oceania 7075_aluminium_alloy
    escort_efficiency sea_long_operational_range adopt_new_air_doctrine
    akizuki_class_destroyers assure_superior_naval_quality secure_the_sea_lanes
    fix_flawed_naval_designs nationalize_suzuka_naval_arsenal nationalize_fujinagata_shipyards
    approach_sumitomo approach_mitsui establish_nippon_hassoden
    build_the_nishotaki_and_miyanaka_dams establish_synthetic_fuel_joint_venture
    new_industrial_city_development_policy build_up_korean_industries
    instill_the_spirit_of_bushido army_weapons_administration_headquarters
    adopt_new_assault_doctrine develop_lethal_infantry_equipment
    develop_sophisticated_artillery_equipment expand_the_irago_proving_ground
    prepare_the_northern_front utilize_ainu_expertise strenghten_manchukuo_imperial_army
    """,
    {
        "reinforce_the_beijing_garrison": "NOT = { date < 1937.4.15 } CHI = { exists = yes }",
        "konoes_first_cabinet": since("1937.3.2"),
        "new_order_in_east_asia": since("1938.8.1"),
        "enact_religious_organizations_law": since("1939.1.2"),
        "new_order_movement": since("1940.5.1"),
        "nanshin_ron": since("1939.12.1"),
        "demand_tonkinese_bases": since("1940.8.1"),
        "sea_tripartite_pact": since("1940.8.2"),
        "imperial_rule_assistance_association": since("1940.9.1"),
        "soviet_japanese_neutrality_pact": "NOT = { date < 1941.2.2 } date < 1941.12.8",
        "occupy_indochina": since("1941.6.1"),
        # Its 35-day minimum can lead straight into the September project.
        "sea_pressure_siam": since("1941.8.7"),
        "expand_navy_technical_department": since("1941.4.1"),
        "strike_the_southern_road": crisis("1941.9.11", "USA"),
        "tojos_premiership": since("1941.9.16"),
        "reorganized_national_government": since("1940.2.1"),
    },
    """reinforce_the_beijing_garrison revisit_the_thirteen_demands
    establish_mongol_military_government new_order_in_east_asia
    reorganize_the_united_autonomous_government mengjiang_united_autonomous_government
    reorganized_national_government demand_tonkinese_bases sea_tripartite_pact
    sea_greater_east_asian_co_properity_sphere soviet_japanese_neutrality_pact
    occupy_indochina sea_pressure_siam strike_the_southern_road invest_in_senbu""",
    # War with China automatically bypasses the temporary-peace focus. Its
    # completion bit does not establish that Japan has changed political path.
    """support_the_kodoha_faction strengthen_civilian_government
    revere_the_emperor_destroy_the_traitors""",
    """strike_the_southern_road sea_pressure_siam expand_navy_technical_department
    sea_national_defense_state secure_the_sea_lanes fund_propaganda_films""",
    "neutrality fascism",
)

ENG = Program(
    """
    limited_rearmament_focus shadow_scheme_focus uk_industrial_focus uk_extra_tech_slot
    uk_empire_focus uk_service_focus general_rearmament_focus royal_ordinance_focus
    steady_as_she_goes home_defence prepare_for_the_inevitable
    air_defense_focus radar_focus air_rearmament_focus fighter_command_focus
    aircraft_production_focus issue_gasmasks military_training_act
    vickers_experimental_facility_focus uk_small_arms_focus
    naval_rearmament_focus uk_destroyer_focus uk_convoy_focus
    coastal_command_focus bomber_command_focus crypto_bomb_focus tizard_mission_focus
    chiefs_of_staff_committee uk_colonial_focus uk_commonwealth_focus
    british_commonwealth_air_training_plan uk_asia_focus uk_burma_focus
    uk_mediterranean_focus uk_protect_suez uk_malta_focus uk_rock_focus
    uk_waves_focus uk_carrier_focus expand_the_repair_yards
    a_s_warfare anti_submarine_training_school secure_the_imperial_shipping_routes
    motorized_focus tank_focus special_air_service parachute_regiments
    expand_the_secret_intelligence_service_focus maud_focus UK_secret_focus
    uk_jet_focus uk_amphibious_focus anti_non_contact_committee
    uk_canada_focus uk_australia_focus uk_new_zealand_focus uk_south_africa_focus
    uk_india_focus hongkong_focus singapore_focus royal_malay_regiment_focus
    peninsular_focus sarawakrangers_focus south_east_asia_air_command_focus
    east_indies_fleet_focus uk_china_focus uk_balkan_strategy uk_greece_focus
    """,
    {
        "steady_as_she_goes": since("1936.12.11"),
        "home_defence": crisis("1937.8.1"),
        "prepare_for_the_inevitable": crisis("1938.3.2"),
        "issue_gasmasks": crisis("1938.7.1"),
        "military_training_act": crisis("1939.3.1"),
        "tizard_mission_focus": since("1940.6.1"),
        "british_commonwealth_air_training_plan": crisis("1939.9.1"),
        "uk_greece_focus": "has_war_with = ITA",
    },
    "tizard_mission_focus uk_china_focus uk_balkan_strategy uk_greece_focus uk_burma_focus",
    "a_change_in_course global_defense revisit_colonial_policy",
    """general_rearmament_focus air_rearmament_focus fighter_command_focus
    aircraft_production_focus issue_gasmasks military_training_act
    naval_rearmament_focus uk_destroyer_focus uk_convoy_focus coastal_command_focus
    uk_mediterranean_focus uk_protect_suez""",
)

PROGRAMS = {key: globals()[key] for key in TREES}
