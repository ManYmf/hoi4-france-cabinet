"""Cross-check each historical program, its UI and its source database references."""

import re
import unittest
from collections import Counter

from build import DIST, GAME, SLUG
from campaigns import PROGRAMS, TREES
from clause import Block, db, parse, read
from diplomacy import WINDOWS
from economies import ESCORTS, OPEN_AIR, SITES
from national import projects, trees
from policies import ADVISERS
from research import CATALOGUE, SLOTS, priority
from test_historical import ACTIONS, BUTTONS, JOBS, TESTS
from world_panel import INDICATORS, OUTLOOK

MOD = DIST / SLUG
COMMON = MOD / "common"
UI = read(COMMON / "scripted_localisation/hcb_panel.txt").all("defined_text")


class ShippedCabinet(unittest.TestCase):
    def test_national_indicators_and_nested_tooltip_keys(self):
        self.assertEqual(set(INDICATORS), set(TREES))
        lookup = {d.get("name"): d for d in UI}
        for tag, (cn, en) in INDICATORS.items():
            with self.subTest(tag=tag):
                tokens = r"\[([^\]]+)\]"
                self.assertCountEqual(re.findall(tokens, cn), re.findall(tokens, en))
                values = lookup["GetHcbIndicators"].all("text")
                key = next(
                    line.get("localization_key")
                    for line in values
                    if line.get("trigger", Block()).get("tag") == tag
                )
                self.assertEqual(key, "hcb_indicators_" + tag)
                if tag in ("CHI", "PRC"):
                    self.assertIn("SOV.opinion@" + tag, cn)
        for lang in ("english", "simp_chinese"):
            raw = (MOD / f"localisation/{lang}/fcb_l_{lang}.yml").read_text(encoding="utf-8-sig")
            seen = set(re.findall(r"\[ROOT\.(GetHcb\w+)\]", raw))
            self.assertTrue({"GetHcbIndicators", "GetHcbNavy", "GetHcbParanoia"} <= seen)
            self.assertFalse(seen - set(lookup))
            self.assertIn(
                "[ROOT.GetHcbIndicators]",
                next(
                    line
                    for line in raw.splitlines()
                    if line.strip().startswith("hcb_roadmap_desc:")
                ),
            )

    def test_each_outlook_covers_early_and_late_play(self):
        self.assertEqual(set(OUTLOOK), set(TREES))
        outlook = next(d for d in UI if d.get("name") == "GetHcbOutlook")
        self.assertEqual(
            [row.get("localization_key") for row in outlook.all("text")],
            [
                f"hcb_outlook_{tag}_{i}"
                for tag, stages in OUTLOOK.items()
                for i in range(len(stages))
            ]
            + ["fcb_none"],
        )
        for stages in OUTLOOK.values():
            self.assertEqual([row[0] == "" for row in stages], [False] * (len(stages) - 1) + [True])
        self.assertEqual(BUTTONS["hcb_roadmap"].get("available").get("always"), "no")
        self.assertEqual(
            priority("PRC")[:3], ["infantry_weapons", "infantry_weapons1", "tech_support"]
        )
        self.assertLess(
            priority("PRC").index("construction1"), priority("PRC").index("basic_train")
        )

    def test_namespaces_and_callbacks(self):
        self.assertEqual({n.key for n in ACTIONS}, {"on_daily_" + t for t in TREES})
        self.assertFalse(set(TESTS) & set(JOBS))
        scripts = [read(path) for path in COMMON.rglob("hcb_*.txt")]
        calls = {
            n.key
            for body in scripts
            for n in body.walk()
            if n.key.startswith("hcb_") and isinstance(n.val, str) and n.val in ("yes", "no")
        }
        self.assertEqual(calls, set(TESTS) | set(JOBS))
        self.assertNotIn("on_daily_FRA", str(ACTIONS))
        for t in TREES:
            hook = ACTIONS.get("on_daily_" + t).get("effect")
            self.assertIn("has_country_flag = fcb_running", str(hook))
            self.assertIn("hcb_eligible = yes", str(hook))
            self.assertIn("hcb_pause = yes", str(hook))
            self.assertIn("hcb_" + t.lower() + "_day = yes", str(hook))

    def test_no_combat_or_other_country_automation(self):
        prohibited = {
            "add_to_faction",
            "remove_from_faction",
            "create_faction",
            "create_faction_from_template",
            "create_wargoal",
            "give_guarantee",
            "add_opinion_modifier",
            "reverse_add_opinion_modifier",
            "set_politics",
            "set_country_leader_ideology",
            "add_manpower",
            "add_research_slot",
            "add_equipment_to_stockpile",
            "add_offsite_building",
            "transfer_state",
            "set_state_owner",
            "create_unit",
            "load_oob",
            "delete_unit",
            "set_controller",
            "white_peace",
            "annex_country",
            "puppet",
            "set_autonomy",
            "country_event",
            "news_event",
            "set_global_flag",
            "set_rule",
            "start_civil_war",
        }
        for name, body in JOBS.items():
            keys = {n.key for n in body.walk()}
            self.assertFalse(keys & prohibited, name)
            if {"declare_war_on", "add_to_war"} & keys:
                self.assertTrue(name.endswith("_foreign"))
            for n in body.walk():
                if n.key == "diplomatic_relation":
                    self.assertIn(
                        name, {"hcb_chi_contacts", "hcb_prc_contacts", "hcb_end_contacts"}
                    )
                    self.assertIn(n.val.get("country"), {"SOV", "ENG", "USA"})
                    self.assertEqual(n.val.get("relation"), "improve_relation")
                    self.assertEqual(
                        n.val.get("active"), "no" if name == "hcb_end_contacts" else "yes"
                    )
                if n.key == "add_political_power":
                    self.assertLess(float(n.val), 0)
                if n.key == "add_building_construction":
                    self.assertEqual(n.val.get("instant_build"), "no")
                    self.assertEqual(n.val.get("level"), "1")
                if n.key == "log":
                    self.assertNotIn("QA_", n.val)
        self.assertIn("is_ai = no", str(TESTS["hcb_player"]))
        for button in BUTTONS.values():
            self.assertEqual(button.get("ai_will_do").get("factor"), "0")
            self.assertEqual(button.get("visible").get("hcb_player"), "yes")

    def test_schedule_covers_1944_and_all_labels_agree(self):
        for tag, program in PROGRAMS.items():
            key = "hcb_" + tag.lower() + "_"
            names = program.priorities.split()
            self.assertEqual(len(names), len(set(names)))
            durations = [
                int(n.val.get("fcb_span"))
                for n in JOBS[key + "select"].walk()
                if n.key == "set_variable" and n.val.get("fcb_span")
            ]
            self.assertEqual(len(durations), len(names) + len(program.emergencies.split()))
            self.assertGreaterEqual(sum(durations[-len(names) :]), 9 * 365)
            self.assertTrue(set(durations) <= {14, 21, 35, 70})
            done = [
                n.val for n in JOBS[key + "finish"].walk() if n.key == "complete_national_focus"
            ]
            self.assertEqual(len(set(done)), len(names))
            self.assertEqual([v.removeprefix(tag + "_") for v in done], names)
            self.assertGreater(len(priority(tag)), 130)
        selectors = {d.get("name") for d in UI}
        self.assertEqual(len(selectors), len(UI))
        self.assertTrue({"GetHcbLab" + str(i) for i in range(1, SLOTS + 1)} <= selectors)
        expected = {k + suffix for k in (*BUTTONS, "hcb_cabinet") for suffix in ("", "_desc")}
        language_sets = []
        for language in ("simp_chinese", "english"):
            raw = (MOD / "localisation" / language / ("fcb_l_" + language + ".yml")).read_text(
                encoding="utf-8-sig"
            )
            labels = set(re.findall(r'^ (hcb_\w+):0 "', raw, re.M))
            self.assertFalse(expected - labels)
            self.assertEqual(set(re.findall(r"\[ROOT\.(GetHcb\w+)\]", raw)), selectors)
            self.assertFalse("French operatives" in raw[raw.index(" hcb_") :])
            self.assertNotIn(chr(96), raw)
            for line in raw.splitlines():
                self.assertEqual(len(re.findall("§[a-zA-Z]", line)), line.count("§!"), line)
            language_sets.append(labels)
        self.assertEqual(*language_sets)

    def test_diplomatic_gates_have_not_been_removed(self):
        for tag, p in PROGRAMS.items():
            start = "hcb_" + tag.lower() + "_"
            for key in p.foreign.split():
                i = p.priorities.split().index(key) + 1
                self.assertIn(
                    "NOT = { has_country_flag = fcb_off_foreign }", str(TESTS[f"{start}{i}_path"])
                )
            fx = JOBS[start + "foreign"]
            calls = Counter(n.key for n in fx.walk())
            # Different tags tick at different hours. A strict comparison to
            # yesterday can open a window a day early on late-hour ticks.
            self.assertFalse(any(n.key == "date" and n.op == ">" for n in fx.walk()))
            for w in WINDOWS[tag]:
                self.assertIn(f"NOT = {{ date < {w.start} }}", str(fx))
                self.assertIn(f"date < {w.stop}", str(fx))
            direct = sum(bool(w.focus) for w in WINDOWS[tag])
            for k in ("declare_war_on", "has_wargoal_against", "can_declare_war_on"):
                self.assertEqual(calls[k], direct)
            self.assertEqual(calls["add_to_war"], len(WINDOWS[tag]) - direct)
            self.assertEqual(calls["has_defensive_war_with"], calls["add_to_war"])
            self.assertEqual(
                calls["has_non_aggression_pact_with"],
                len(WINDOWS[tag]) + sum(bool(w.overlord) for w in WINDOWS[tag]),
            )


@unittest.skipUnless(GAME, "Set HOI4_GAME to validate the installed database")
class NationalDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tech = db(GAME)[0]

    def test_chinese_civic_branch_preserves_government_and_foreign_support_checks(self):
        tree = trees(GAME, "CHI")
        route = projects("CHI", tree)
        for key in ("democracy", "constitutional_reform", "republicanism", "executive_yuan"):
            reward = tree[route[key].name].get("completion_reward")
            self.assertFalse(
                {n.key for n in reward.walk()}
                & {
                    "set_politics",
                    "set_country_leader_ideology",
                    "start_civil_war",
                    "add_popularity",
                }
            )
        native = tree["CHI_republicanism"].get("completion_reward")
        self.assertTrue(any(n.val == "CHI_republicanism" for n in native.walk()))
        for tag in ("CHI", "PRC"):
            plans = projects(tag, trees(GAME, tag))
            prefix = "" if tag == "CHI" else "CHI_"
            for key, sponsor in (
                ("invite_soviet_advisers", "SOV"),
                ("hire_chennault", "USA"),
                ("burma_road", "ENG"),
            ):
                plan = plans[prefix + key]
                ready = TESTS[f"hcb_{tag.lower()}_{plan.index}_ready"]
                self.assertIn(sponsor + "_will_support = yes", str(ready))

    def test_national_gates_and_costs(self):
        for tag, p in PROGRAMS.items():
            tree = trees(GAME, tag)
            route = projects(tag, tree)
            code = "hcb_" + tag.lower() + "_"
            manuals = {
                n.val.get("focus")
                for n in TESTS[code + "manual"].walk()
                if n.key == "focus_progress"
            }
            self.assertEqual(set(tree), manuals)
            for k, plan in route.items():
                with self.subTest(tag=tag, focus=k):
                    entry = tree[plan.name]
                    path = TESTS[code + str(plan.index) + "_path"]
                    self.assertEqual(int(entry.get("cost")) * 7, plan.days)
                    requires = {n.val for n in path.walk() if n.key == "has_completed_focus"}
                    for group in entry.all("prerequisite") + entry.all("mutually_exclusive"):
                        self.assertFalse(set(group.all("focus")) - requires)
                    if entry.get("available"):
                        self.assertTrue(plan.gate)
                        ready = TESTS[code + str(plan.index) + "_ready"]
                        self.assertTrue(all(n in ready for n in parse(plan.gate)))
                    if entry.get("bypass"):
                        self.assertEqual(
                            TESTS[code + str(plan.index) + "_skip"], parse(plan.bypass)
                        )
                    rewards = {n.key for n in entry.get("completion_reward", Block()).walk()}
                    if rewards & {
                        "create_wargoal",
                        "declare_war_on",
                        "create_faction",
                        "create_faction_from_template",
                        "add_to_faction",
                        "set_autonomy",
                        "give_guarantee",
                        "diplomatic_relation",
                    }:
                        self.assertTrue(plan.foreign)
            for w in WINDOWS[tag]:
                if w.focus and tag == "JAP":
                    goals = [
                        n.val
                        for n in tree[w.focus].get("completion_reward").walk()
                        if n.key == "create_wargoal"
                    ]
                    self.assertIn(
                        (w.target, w.goal), [(a.get("target"), a.get("type")) for a in goals]
                    )

    def test_states_advisers_and_opening_variants(self):
        cores = {t: set() for t in TREES}
        for path in (GAME / "history/states").glob("*.txt"):
            entry = read(path).get("state")
            if not entry or not entry.get("history"):
                continue
            for t in entry.get("history").all("add_core_of"):
                if t in cores:
                    cores[t].add(entry.get("id"))
        for t in TREES:
            self.assertFalse(set(SITES[t].split()) - cores[t])
            self.assertEqual(len(SITES[t].split()), len(set(SITES[t].split())))
            history = read(next((GAME / "history/countries").glob(t + " -*")))
            people = read(GAME / "common/characters" / (t + ".txt")).get("characters")
            fx = JOBS["hcb_" + t.lower() + "_policy"]
            tokens = {n.val for n in fx.walk() if n.key == "activate_advisor"}
            self.assertEqual(len(tokens), len(ADVISERS[t]))
            for stem in ADVISERS[t]:
                character = t + "_" + stem
                self.assertIn(character, history.all("recruit_character"))
                roles = [
                    n.val
                    for n in people.get(character).walk()
                    if n.key == "advisor" and n.val.get("slot") == "political_advisor"
                ]
                self.assertTrue(
                    any(
                        a.get("idea_token") in tokens and a.get("cost", "150") == "150"
                        for a in roles
                    )
                )
            if t in OPEN_AIR:
                tech, hull, label = OPEN_AIR[t]
                self.assertIn(tech, self.tech)
                variants = [
                    n.val for n in history if isinstance(n.val, Block) and n.key.lower() == "if"
                ]
                self.assertTrue(
                    any(
                        v.get("type") == hull and v.get("name") == '"' + label + '"'
                        for chunk in variants
                        for v in chunk.all("create_equipment_variant")
                    )
                )

    def test_ship_orders_use_existing_1936_variants_and_starting_technology(self):
        for tag, (tech, hull, label, _) in ESCORTS.items():
            with self.subTest(tag=tag):
                self.assertIn(tech, self.tech)
                history = read(next((GAME / "history/countries").glob(tag + " -*")))
                chunks = [
                    n.val
                    for n in history
                    if n.key.lower() == "if"
                    and n.val.get("limit", Block()).get("has_dlc") == '"Man the Guns"'
                ]
                self.assertTrue(
                    any(n.key == tech and n.val == "1" for c in chunks for n in c.walk())
                )
                variants = [
                    v for c in [history, *chunks] for v in c.all("create_equipment_variant")
                ]
                self.assertTrue(
                    any(v.get("type") == hull and v.get("name") == f'"{label}"' for v in variants)
                )
                orders = [
                    n.val.get("equipment")
                    for f in (GAME / "history/units").glob(tag + "_1936*")
                    if "naval" in f.name.lower() and "legacy" not in f.name.lower()
                    for n in read(f).walk()
                    if n.key == "add_equipment_production"
                ]
                self.assertTrue(
                    any(
                        v.get("type") == hull and v.get("version_name") == f'"{label}"'
                        for v in orders
                    )
                )
                request = [
                    n.val
                    for n in JOBS["hcb_" + tag.lower() + "_shipping"].walk()
                    if n.key == "add_equipment_production"
                    and n.val.get("equipment").get("type") != "convoy_1"
                ]
                self.assertEqual(len(request), 1)
                line = request[0]
                self.assertEqual(line.get("amount"), "3")
                self.assertEqual(line.get("requested_factories"), "5")
                self.assertEqual(line.get("equipment").get("version_name"), f'"{label}"')
                self.assertEqual(line.get("equipment").get("creator"), f'"{tag}"')
                self.assertEqual(line.get("equipment").get("type"), hull)

    def test_research_identifiers_and_runtime_clocks(self):
        for i, k in enumerate(CATALOGUE, 1):
            entry = self.tech[k]
            triggers = TESTS[f"hcb_tech_{i}"]
            self.assertEqual(triggers.get("can_research"), k)
            year = int(entry.get("start_year", 1936))
            if year > 1936:
                self.assertIn(f"NOT = {{ date < {year}.1.1 }}", str(triggers))
            job = JOBS[f"hcb_study_{i}"]
            grant = job.get("if")
            self.assertEqual(grant.get("set_technology").get(k), "1")
            clock = grant.get("limit").get("check_variable")
            self.assertAlmostEqual(
                float(clock.get("value")), 110 * float(entry.get("research_cost")), places=3
            )
            self.assertEqual(clock.get("var"), "fcb_research_" + str(i))

    def test_native_names_exist_in_both_languages(self):
        native = {b.get("localization_key") for s in UI for b in s.all("text")} - {"fcb_none"}
        native = {k for k in native if not k.startswith("hcb_")}
        for lang in ("simp_chinese", "english"):
            missing = set(native)
            for path in (GAME / "localisation" / lang).rglob("*.yml"):
                text = path.read_text(encoding="utf-8-sig", errors="ignore")
                missing.difference_update(re.findall(r"^\s*([\w.]+):", text, re.M))
                if not missing:
                    break
            self.assertFalse(missing, (lang, sorted(missing)))
