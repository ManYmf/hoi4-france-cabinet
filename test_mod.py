"""Checks against the generated mod and the user's own 1.20 game data. Run with unittest."""

import hashlib
import re
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from build import DIST, GAME, SLUG, build
from clause import Block, db, read
from plan import (
    ADVISORS,
    AGENCY_CREATION_COST,
    AGENCY_DAYS,
    AGENCY_OPENING,
    AGENCY_PROJECTS,
    AVIATION,
    EQUIPMENT,
    FAST,
    FOCI,
    GATES,
    LATER_PRODUCTION,
    LAWS,
    MODULES,
    PRODUCTION,
    RESEARCH,
    ROUTE,
    STATES,
)

ROOT = GAME
MOD = DIST / SLUG


def digest(p):
    return {
        f.relative_to(p).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in p.rglob("*")
        if f.is_file()
    }


@unittest.skipIf(ROOT is None, "Set HOI4_GAME to check the local 1.20 game database")
class DatabaseChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tech, cls.focus, cls.shared = db(ROOT)
        cls.scripts = {
            p.relative_to(MOD / "common").as_posix(): read(p)
            for p in (MOD / "common").rglob("fcb_*.txt")
        }
        cls.nodes = [n for v in cls.scripts.values() for n in v.walk()]
        cls.trig = {
            n.key: n.val
            for k, v in cls.scripts.items()
            if k.startswith("scripted_triggers/")
            for n in v
        }
        cls.fx = {
            n.key: n.val
            for k, v in cls.scripts.items()
            if k.startswith("scripted_effects/")
            for n in v
        }
        cls.dec = cls.scripts["decisions/fcb_controls.txt"].get("fcb_cabinet")
        cls.history = read(ROOT / "history/countries/FRA - France.txt")

    def test_clean_build_identical(self):
        with tempfile.TemporaryDirectory() as folder:
            build(ROOT, Path(folder))
            self.assertEqual(digest(Path(folder)), digest(DIST))
        self.assertEqual(len(digest(DIST)), 38)
        desc = read(DIST / (SLUG + ".mod"))
        self.assertEqual(desc.get("path"), '"mod/' + SLUG + '"')
        self.assertEqual(desc.get("supported_version"), '"1.20.*"')
        self.assertFalse(desc.get("replace_path") or desc.get("remote_file_id"))
        self.assertEqual(Block(n for n in desc if n.key != "path"), read(MOD / "descriptor.mod"))
        self.assertTrue(
            all(f.suffix in {".mod", ".txt", ".yml"} for f in DIST.rglob("*") if f.is_file())
        )

    def test_native_commands_and_references(self):
        intrinsic = set()
        for name in ["triggers", "effects"]:
            intrinsic.update(
                re.findall(
                    r"^## (\S+)",
                    (ROOT / f"documentation/{name}_documentation.md").read_text(
                        encoding="utf-8-sig"
                    ),
                    re.M,
                )
            )
        plain = set(
            """AND ENG NOT OR add_idea ai_will_do allowed amount available building communism compare complete_effect cost creator days
            defined_text effect else else_if equipment factor fire_only_once flag focus icon include_constructions include_locked infrastructure
            instant_build level limit localization_key max min name on_actions on_daily_FRA political_advisor popup priority progress ratio
            remove_idea requested_factories size slots text trigger type value var version_name visible
            FRA USA SOV CHI PRC JAP civilian_factory_use enable bypass_recruitment modifier nationalities""".split()
        )
        keys = {n.key for n in self.nodes if not n.key.isnumeric() and not n.key.startswith("fcb_")}
        self.assertFalse(
            keys - intrinsic - plain - set(ADVISORS) - set(RESEARCH),
            keys - intrinsic - plain - set(ADVISORS) - set(RESEARCH),
        )
        calls = {
            n.key
            for n in self.nodes
            if n.key.startswith("fcb_") and isinstance(n.val, str) and n.val in ["yes", "no"]
        }
        self.assertEqual(calls, set(self.fx) | set(self.trig))
        self.assertFalse(set(self.fx) & set(self.trig))
        self.assertFalse(
            [
                n
                for n in self.nodes
                if n.key
                in {
                    "add_equipment_to_stockpile",
                    "add_manpower",
                    "add_research_slot",
                    "add_offsite_building",
                    "set_political_power",
                    "create_unit",
                    "country_event",
                    "add_to_faction",
                    "declare_war_on",
                    "delete_unit",
                    "remove_building",
                    "set_research_slots",
                    "set_war_support",
                    "activate_mission",
                    "load_focus_tree",
                }
            ]
        )
        self.assertTrue(all(float(n.val) < 0 for n in self.nodes if n.key == "add_political_power"))
        for n in self.nodes:
            if n.key == "set_country_flag" and isinstance(n.val, Block):
                self.assertEqual(n.val.get("value"), "1")
                self.assertGreater(int(n.val.get("days")), 0)
        self.assertFalse(any("FCB_QA" in str(n.val) for n in self.nodes if n.key == "log"))
        self.assertTrue(
            all(
                n.op
                or n.key in {"political_advisor", "FRA", "USA", "SOV", "CHI", "PRC", "ENG", "JAP"}
                for n in self.nodes
            )
        )

    def test_agency_defaults_match_game(self):
        source = (ROOT / "common/defines/00_defines.lua").read_text(encoding="utf-8-sig")
        for field, expected in {
            "AGENCY_CREATION_DAYS": AGENCY_DAYS,
            "AGENCY_UPGRADE_DAYS": AGENCY_DAYS,
            "AGENCY_CREATION_FACTORIES": AGENCY_CREATION_COST,
            "AGENCY_UPGRADE_PER_OPERATIVE_SLOT": AGENCY_OPENING,
            "AGENCY_OPERATIVE_RECRUITMENT_TIME": 30,
        }.items():
            self.assertRegex(source, rf"(?m)^\s*{field}\s*=\s*{expected}\s*,")
        workers = self.scripts["dynamic_modifiers/fcb_agency.txt"].get("fcb_agency_workers")
        self.assertEqual(workers.get("civilian_factory_use"), "fcb_agency_cost")
        gfx = (ROOT / "interface/ideas.gfx").read_text(encoding="utf-8-sig", errors="replace")
        self.assertIn('"' + workers.get("icon") + '"', gfx)
        recruits = [n.val for n in self.nodes if n.key == "create_operative_leader"]
        self.assertEqual(len(recruits), 7)
        self.assertEqual(
            [n.key for b in recruits for n in b.get("nationalities")],
            ["FRA", "USA", "SOV", "CHI", "PRC", "JAP", "ENG"],
        )
        self.assertEqual(set(n.key for n in recruits[0]), {"nationalities", "bypass_recruitment"})
        self.assertFalse(
            any(n.key in {"operative_slot", "new_operative_slot_bonus"} for n in self.nodes)
        )

    def test_agency_upgrade_costs_and_dependencies(self):
        source = read(ROOT / "common/intelligence_agency_upgrades/intelligence_agency_upgrades.txt")
        native = {node.key: node.val for branch in source for node in branch.val}
        self.assertEqual(len(AGENCY_PROJECTS), len(native))
        planned = [row[0] for row in AGENCY_PROJECTS]
        self.assertEqual(set(planned), set(native))
        self.assertEqual(
            [n.val for n in self.nodes if n.key == "upgrade_intelligence_agency"], planned
        )
        for name, cost, levels, prerequisite, tech in AGENCY_PROJECTS:
            with self.subTest(name=name):
                item = native[name]
                self.assertEqual(
                    int(item.get("modifiers_during_progress").get("civilian_factory_use")), cost
                )
                self.assertEqual(len(item.all("level")), levels)
                self.assertFalse(item.get("visible"))
                required = {n.key: n.val for n in item.get("available", [])}
                self.assertEqual(
                    required,
                    {
                        k: v
                        for k, v in (("has_done_agency_upgrade", prerequisite), ("has_tech", tech))
                        if v
                    },
                )
                if prerequisite:
                    self.assertLess(planned.index(prerequisite), planned.index(name))
                if tech:
                    self.assertIn(tech, self.tech)

    def test_entry_and_switches(self):
        on = self.scripts["on_actions/fcb_daily.txt"].get("on_actions")
        self.assertEqual([n.key for n in on], ["on_daily_FRA"])
        self.assertIn(
            "on_daily_TAG",
            (ROOT / "common/on_actions/_documentation.md").read_text(encoding="utf-8-sig"),
        )
        self.assertIn("has_country_flag = fcb_running", str(on))
        for name, x in [
            ("is_ai", "no"),
            ("tag", "FRA"),
            ("original_tag", "FRA"),
            ("has_government", "democratic"),
            ("has_focus_tree", "french_focus"),
            ("has_civil_war", "no"),
            ("has_capitulated", "no"),
            ("is_subject", "no"),
            ("is_government_in_exile", "no"),
        ]:
            self.assertEqual(self.trig["fcb_eligible"].get(name), x)
        ids = [n.key for n in self.dec]
        self.assertEqual(len(ids), len(set(ids)))
        for part in MODULES:
            for action in ("enable", "disable"):
                self.assertIn("fcb_" + action + "_" + part, ids)
        icons = (ROOT / "interface/decisions.gfx").read_text(encoding="utf-8-sig", errors="replace")
        self.assertIn('GFX_decision_category_generic_political_actions"', icons)
        for name, _, v in self.dec:
            self.assertIn("GFX_decision_" + v.get("icon") + '"', icons)
            self.assertEqual(v.get("ai_will_do").get("factor"), "0")
            self.assertEqual(v.get("allowed").get("original_tag"), "FRA")
            self.assertEqual(v.get("cost"), "0")
            self.assertEqual(v.get("complete_effect").get("custom_effect_tooltip"), name + "_desc")

    def test_focus_graph_and_costs(self):
        self.assertEqual(len(set(FOCI.values())), len(ROUTE))
        self.assertEqual(Counter(FAST), Counter(ROUTE))
        for route in (ROUTE, FAST):
            reached = set()
            for key in route:
                name = FOCI[key]
                raw = self.focus[name]
                self.assertEqual(int(raw.get("cost")) * 7, 70)
                prev = [p.all("focus") for p in raw.all("prerequisite") if p.all("focus")]
                self.assertTrue(all(reached.intersection(opts) for opts in prev), name)
                self.assertFalse(
                    any(
                        reached.intersection(p.all("focus")) for p in raw.all("mutually_exclusive")
                    ),
                    name,
                )
                if raw.get("available"):
                    self.assertIn(key, GATES, name)
                reached.add(name)
        manual = self.trig["fcb_manual_focus"]
        self.assertEqual(
            {n.val for n in manual.walk() if n.key == "focus"}, set(self.focus) | set(self.shared)
        )
        self.assertEqual(
            [
                n.val
                for n in self.fx["fcb_finish_focus"].walk()
                if n.key == "complete_national_focus"
            ],
            list(FOCI.values()),
        )
        self.assertFalse(
            {n.val for n in self.nodes if n.key == "has_completed_focus"}
            - set(self.focus)
            - set(self.shared)
        )
        self.assertEqual(
            self.fx["fcb_advance_focus"].get("if").get("limit").get("fcb_valid_work"), "no"
        )
        self.assertEqual(
            self.focus[FOCI["G"]].get("completion_reward").get("add_timed_idea").get("days"), "365"
        )

    def test_technology_times_and_scan(self):
        self.assertEqual(len(RESEARCH), len(set(RESEARCH)))
        self.assertFalse(
            {
                n.val
                for n in self.nodes
                if n.key in ["has_tech", "is_researching_technology", "can_research"]
            }
            - set(self.tech)
        )
        self.assertEqual(
            {
                n.val
                for n in self.fx["fcb_count_slots"].walk()
                if n.key == "is_researching_technology"
            },
            {k for k, v in self.tech.items() if v.get("folder")},
        )
        jobs = [
            x for x in self.fx["fcb_research_day"].all("if") if x.get("limit").get("check_variable")
        ]
        self.assertEqual(len(jobs), len(RESEARCH))
        for i, (name, job) in enumerate(zip(RESEARCH, jobs), 1):
            gate = self.trig["fcb_can_study_" + str(i)]
            self.assertEqual(gate.get("can_research"), name)
            self.assertEqual(job.get("subtract_from_temp_variable").get("fcb_free"), "1")
            raw = self.tech[name]
            year = int(raw.get("start_year", 1936))
            if year > 1936:
                self.assertIn(f"NOT = {{ date < {year}.1.1 }}", str(gate))
            finish = job.get("if")
            self.assertAlmostEqual(
                float(finish.get("limit").get("check_variable").get("value")),
                110 * float(raw.get("research_cost")),
            )
            self.assertEqual(finish.get("set_technology").get(name), "1")
        self.assertEqual(int(self.history.get("set_research_slots")), 3)

    def test_production_and_building(self):
        for k, pairs in EQUIPMENT.items():
            for tech, eq in pairs:
                self.assertIn(eq, {n.key for n in self.tech[tech].get("enable_equipments", [])})
        self.assertEqual(len(set(STATES)), len(STATES))
        available = {
            int(f.name.split("-")[0].strip())
            for f in (ROOT / "history/states").glob("*.txt")
            if f.name.split("-")[0].strip().isdigit()
        }
        self.assertFalse(set(STATES) - available)
        self.assertTrue(all(t in EQUIPMENT and n > 0 for t, n in PRODUCTION + LATER_PRODUCTION))
        self.assertEqual(sum(n for t, n in PRODUCTION), 74)
        for n in self.nodes:
            if n.key == "add_building_construction":
                self.assertEqual(n.val.get("type"), "arms_factory")
                self.assertEqual(n.val.get("level"), "1")
                self.assertEqual(n.val.get("instant_build"), "no")
        self.assertEqual(
            len([n for n in self.nodes if n.key == "add_building_construction"]), len(STATES) * 3
        )
        self.assertEqual(
            len(self.fx["fcb_production_day"].get("if").all("else_if")), len(PRODUCTION) - 1
        )
        late = self.fx["fcb_production_day"].get("else_if")
        self.assertEqual(len(late.all("else_if")), len(LATER_PRODUCTION) - 1)
        self.assertEqual(
            late.all("else_if")[-1].get("set_variable").get("fcb_batch"), str(len(PRODUCTION))
        )

    def test_purchases_and_vanilla_decisions(self):
        people = read(ROOT / "common/characters/FRA.txt").get("characters")
        for who in ADVISORS:
            role = people.get(who).get("advisor")
            self.assertEqual(role.get("slot"), "political_advisor")
            self.assertEqual(role.get("idea_token"), who)
        laws = {
            n.key: n.val
            for n in read(ROOT / "common/ideas/_economic.txt").walk()
            if n.key in LAWS and isinstance(n.val, Block)
        }
        self.assertEqual([laws[x].get("cost") for x in LAWS], ["150"] * 4)
        french = read(ROOT / "common/decisions/FRA.txt")
        decisions = {
            n.key: n.val
            for n in french.walk()
            if n.key.startswith("FRA_") and isinstance(n.val, Block)
        }
        self.assertEqual(decisions["FRA_revoke_the_matignon_agreements"].get("cost"), "50")
        for region, short, states in AVIATION:
            raw = decisions["FRA_reorganize_aviation_industry_" + region]
            self.assertEqual(
                (raw.get("days_remove"), raw.get("cost"), raw.get("fire_only_once")),
                ("120", "50", "yes"),
            )
            self.assertEqual(
                raw.get("remove_effect").get("set_country_flag"), "FRA_" + short + "_formed"
            )
            self.assertEqual(
                {int(n.val) for n in raw.get("remove_effect").walk() if n.key == "state"},
                set(states),
            )
        self.assertFalse(
            {n.val for n in self.nodes if n.key == "activate_decision"} - set(decisions)
        )

    def test_bilingual_ui_and_vanilla_labels(self):
        selectors = self.scripts["scripted_localisation/fcb_panel.txt"].all("defined_text")
        registered = {b.get("name") for b in selectors}
        self.assertEqual(len(registered), len(selectors))
        references = {n.val for n in self.nodes if n.key == "localization_key"}
        required = {n.key + y for n in self.dec for y in ("", "_desc")} | {
            "fcb_cabinet",
            "fcb_cabinet_desc",
        }
        previous = None
        for lang in ["simp_chinese", "english"]:
            path = MOD / ("localisation/" + lang + "/fcb_l_" + lang + ".yml")
            self.assertEqual(path.read_bytes()[:3], b"\xef\xbb\xbf")
            text = path.read_text(encoding="utf-8-sig")
            self.assertEqual(text.splitlines()[0], "l_" + lang + ":")
            labels = re.findall(r'^ ([\w]+):0 "[^"\n]*"$', text, re.M)
            own = set(labels)
            self.assertEqual(len(own), len(labels))
            self.assertEqual(len(labels) + 1, len(text.splitlines()))
            self.assertFalse(required - own)
            self.assertEqual(set(re.findall(r"\[ROOT\.(GetFcb\w+)\]", text)), registered)
            if previous:
                self.assertEqual(own, previous)
            previous = own
            missing = references - own
            for p in (ROOT / "localisation" / lang).rglob("*.yml"):
                if not missing:
                    break
                if any(
                    x in p.name.lower()
                    for x in [
                        "focus",
                        "tech",
                        "equip",
                        "lar",
                        "operatives",
                        "france",
                        "industrial",
                        "industry",
                        "infantry",
                        "ideas",
                        "nsb",
                        "train",
                        "bba",
                    ]
                ):
                    missing.difference_update(
                        re.findall(
                            r"^\s*([A-Za-z0-9_]+):",
                            p.read_text(encoding="utf-8-sig", errors="replace"),
                            re.M,
                        )
                    )
            if missing:
                for p in (ROOT / "localisation" / lang).rglob("*.yml"):
                    if not missing:
                        break
                    missing.difference_update(
                        re.findall(
                            r"^\s*([A-Za-z0-9_]+):",
                            p.read_text(encoding="utf-8-sig", errors="replace"),
                            re.M,
                        )
                    )
            self.assertFalse(missing)


if __name__ == "__main__":
    unittest.main(verbosity=2)
