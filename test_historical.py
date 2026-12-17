"""Exercise the shipped daily instructions with controlled vacancy and diplomacy inputs."""

import re
import unittest

from campaigns import PROGRAMS, TREES
from clause import Block
from diplomacy import SPONSORS, WINDOWS
from economies import ESCORTS, SITES
from research import CATALOGUE, priority
from sandbox import EFFECTS, Trial, ordinal, scripts
from sandbox import test as compare
from world import CONTROLS

TESTS = scripts("scripted_triggers", "hcb")
JOBS = scripts("scripted_effects", "hcb")
ACTIONS = scripts("on_actions", "hcb")["on_actions"]
BUTTONS = {n.key: n.val for n in scripts("decisions", "hcb")["hcb_cabinet"]}


class WorldTrial(Trial):
    """The native focus tree supplies availability in game. In tests a fixture
    selects exactly which candidates are eligible. Do not guess other predicates.
    """

    buttons = BUTTONS
    prefix = "hcb_"
    effects = EFFECTS | JOBS

    def __init__(self, tag):
        super().__init__()
        self.tag = tag
        self.gov = PROGRAMS[tag].government.split()[0]
        self.tree = TREES[tag][1]
        self.key = tag.lower()
        self.hooks = ACTIONS.get("on_daily_" + tag).get("effect")
        self.ready = {3 if tag == "JAP" else 1}
        self.skips = set()
        self.mil, self.available, self.docks = 15, 4, 0
        self.screens = 0
        self.mtg = True
        self.auto_allocate = True
        self.regions = {int(s): (3, 6) for s in SITES[tag].split()}
        self.owned = self.control = set(self.regions)
        self.known = set()
        self.enemies, self.friends, self.pacts, self.goals = set(), set(), set(), set()
        self.defenses, self.subjects, self.guarantees = set(), set(), set()
        self.co_belligerents = set()
        self.permission = True
        self.person = None

    def value(self, x):
        if x == "total_equipment_produced_screen_ship":
            return self.screens
        if x == "num_of_available_naval_factories":
            return self.docks
        if x == "num_of_available_military_factories":
            return self.available
        return super().value(x)

    def check(self, node, scope):
        k, op, v = node
        if k == "NOT":
            return not any(self.check(x, scope) for x in v)
        if match := re.fullmatch(f"hcb_{self.key}_" + r"(\d+)_(path|skip|ready)", k):
            number, kind = match.groups()
            index = int(number)
            # A focus can be native-bypassed or worked, never both.
            outcome = {"path": self.ready | self.skips, "skip": self.skips, "ready": self.ready}
            return (index in outcome[kind]) == (v == "yes")
        if k.startswith("hcb_"):
            return self.condition(TESTS[k], scope) == (v == "yes")
        if k == "has_dlc":
            return (
                v == '"No Step Back"'
                or (v == '"Man the Guns"' and self.mtg)
                or (v == '"By Blood Alone"' and self.bba)
                or (v == '"La Resistance"' and self.lar)
            )
        if k == "ROOT":
            return self.condition(v)
        if k == "is_special_project_completed":
            return False
        if k == "num_of_available_naval_factories":
            return compare(self.docks, op, float(v))
        if k != "AND" and len(k) == 3 and k.isupper() and isinstance(v, Block):
            return self.condition(v, k)
        if k == "has_defensive_war_with":
            return (scope, v) in self.defenses
        if k == "has_war_with":
            return v in self.enemies
        if k in ("is_in_faction_with", "is_ally_with"):
            return v in self.friends
        if k == "is_subject_of":
            return (scope, v) in self.subjects
        if k == "has_subject":
            return (v, self.tag) in self.subjects
        if k == "has_non_aggression_pact_with":
            return v in self.pacts
        if k == "has_guaranteed":
            return v in self.guarantees
        if k == "has_war_together_with":
            return v in self.co_belligerents
        if k == "can_declare_war_on":
            return self.permission
        if k == "has_wargoal_against":
            return (v.get("target"), v.get("type")) in self.goals
        if k == "is_owned_by" and scope == 146:
            return v == "FIN"
        if k == "has_government" and scope in ("GER", "ITA"):
            return v == "fascism"
        return super().check(node, scope)

    def effect(self, body, scope=None):
        # The game consumes capacity after submitting a real line.
        before = len(self.lines)
        super().effect(body, scope)
        if self.auto_allocate and any(n.key == "add_equipment_production" for n in body):
            for _, kind, count in self.lines[before:]:
                if kind == "convoy_1" or kind.startswith("ship_hull_"):
                    assert 0 < count <= self.docks
                    self.docks -= count
        if scope is None and len(self.lines) > before:
            self.available = min(self.available, max(0, self.mil - self.get("demand")))

    def finish(self, name):
        if name in self.fail:
            return
        assert name not in self.done
        self.done.add(name)
        self.ready.discard(int(self.get("work")))
        self.events.append((self.d, "focus", name))

    def other_effect(self, node, scope):
        k, _, v = node
        if k == "unlock_national_focus":
            self.done.add(v)
            self.skips.clear()
        elif k in ("add_to_war", "declare_war_on"):
            target = v.get("target", v.get("enemy"))
            assert target and target not in self.enemies
            self.enemies.add(target)
            self.war = True
        elif k in ("add_ideas", "remove_ideas"):
            (self.ideas.add if k == "add_ideas" else self.ideas.discard)(v)
        else:
            return super().other_effect(node, scope)

    def run(self, name):
        self.tmp = {}
        self.effect(self.effects["hcb_" + self.key + "_" + name])

    def alone(self, name):
        self.click("start")
        for k in CONTROLS:
            if k != name:
                self.flags["fcb_off_" + k] = None
        self.flags.pop("fcb_agency_on", None)
        return self


class ContactTrial(WorldTrial):
    def __init__(self, tag):
        super().__init__(tag)
        self.opinions = dict.fromkeys(SPONSORS, 25)
        self.contacts = set()
        self.contact_log = []
        self.native_charge = False
        self.pp = 280
        self.alone("contacts")
        self.done.update(("CHI_invite_foreign_investors", "CHI_mission_to_the_soviet_union"))
        self.ready = set()
        self.need("invite_soviet_advisers")

    def need(self, key):
        if self.tag == "PRC":
            key = "CHI_" + key
        self.ready.add(PROGRAMS[self.tag].priorities.split().index(key) + 1)

    def value(self, x):
        if ".opinion@" in x:
            tag, target = x.split(".opinion@")
            assert target == self.tag
            return self.opinions[tag]
        if x == "political_power_daily":
            return self.income - 0.4 * len(self.contacts)
        return super().value(x)

    def check(self, node, scope):
        k, op, v = node
        if scope in SPONSORS:
            if k == "has_opinion":
                assert v.get("target") == "ROOT"
                _, cmp, amount = next(n for n in v if n.key == "value")
                return compare(self.opinions[scope], cmp, float(amount))
            if k == "has_government":
                return v == ("communism" if scope == "SOV" else "democratic")
        return super().check(node, scope)

    def other_effect(self, node, scope):
        if node.key != "diplomatic_relation":
            return super().other_effect(node, scope)
        v = node.val
        assert v.get("relation") == "improve_relation"
        who = v.get("country")
        if v.get("active") == "yes":
            if who in self.contacts:
                return
            self.contacts.add(who)
            if self.native_charge:
                self.debit(10)
        else:
            self.contacts.discard(who)
        self.contact_log.append((who, v.get("active")))


class HistoricalRuntime(unittest.TestCase):
    def test_outreach_cost_is_charged_once_and_releases_at_goal(self):
        for t in ("PRC", "CHI"):
            for auto in (False, True):
                s = ContactTrial(t)
                s.native_charge = auto
                s.days(5)
                self.assertEqual(s.get("envoy"), 1)
                self.assertEqual(s.contacts, {"SOV"})
                self.assertEqual(s.pp, 270)
                self.assertEqual(s.get("paid"), 10)
                self.assertEqual(s.get("visits"), 1)
                s.opinions["SOV"] = 95
                s.days(2)
                self.assertFalse(s.contacts)
                self.assertEqual(s.contact_log, [("SOV", "yes"), ("SOV", "no")])
                self.assertEqual(s.get("envoy"), 0)

    def test_contact_cooldown_reserve_and_active_term(self):
        s = ContactTrial("CHI")
        s.flags["fcb_reserve"] = None
        s.pp = 189
        s.days(5)
        self.assertFalse(s.contacts)
        s.pp = 190
        s.days(4)
        self.assertEqual(s.contacts, {"SOV"})
        s.pp = 164
        s.days(75)
        self.assertFalse(s.contacts)
        self.assertEqual(s.get("visits"), 1)
        s = ContactTrial("PRC")
        s.days(5)
        for i in range(45):
            s.opinions["SOV"] += 1
            s.tick()
        self.assertFalse(s.contacts)
        self.assertEqual(s.pp, 270)
        s.days(24)
        self.assertEqual(s.get("visits"), 1)

    def test_contacts_do_not_take_over_player_actions(self):
        for warming in (False, True):
            s = ContactTrial("PRC")
            s.contacts.add("SOV")
            for _ in range(12):
                s.opinions["SOV"] += int(warming)
                s.tick()
            s.click("pause")
            self.assertEqual(s.pp, 280)
            self.assertEqual(s.contacts, {"SOV"})
            self.assertEqual(s.contact_log, [])
            self.assertEqual(s.get("visits"), 0)
        s = ContactTrial("CHI")
        s.days(5)
        s.click("expand")
        s.click("disable_contacts")
        self.assertFalse(s.contacts)
        s.days(120)
        self.assertEqual(s.get("visits"), 1)
        s.click("enable_contacts")
        s.days(5)
        self.assertEqual(s.get("visits"), 2)
        s.click("pause")
        self.assertFalse(s.contacts)

    def test_chinese_aid_partners_follow_their_dates_and_stop_at_the_horizon(self):
        for tag in ("CHI", "PRC"):
            for target, key, when, prerequisite in (
                ("ENG", "burma_road", "1941.12.8", "CHI_british_cooperation"),
                ("USA", "hire_chennault", "1944.5.1", "CHI_mission_to_the_us"),
            ):
                s = ContactTrial(tag)
                s.ready.clear()
                s.need(key)
                if tag == "PRC":
                    s.d = ordinal(when) - 7
                s.days(6)
                self.assertFalse(s.contacts)
                if tag == "CHI":
                    s.done.add(prerequisite)
                s.days(4)
                self.assertEqual(s.contacts, {target})
                s.d = ordinal("1944.12.31")
                s.flags["fcb_envoy_term"] = s.d + 20
                s.tick()
                self.assertFalse(s.contacts)
                self.assertEqual(s.contact_log, [(target, "yes"), (target, "no")])

    def test_no_opinion_progress_delays_further_contact(self):
        s = ContactTrial("CHI")
        s.days(10)
        self.assertFalse(s.contacts)
        self.assertEqual(s.pp, 270)
        s.days(175)
        self.assertEqual(s.get("visits"), 1)

    def test_outreach_needs_a_branch_and_a_compatible_partner(self):
        for reason in ("war", "faction", "unavailable", "no_mission", "late", "adequate"):
            s = ContactTrial("PRC")
            if reason == "war":
                s.enemies.add("SOV")
            elif reason == "faction":
                s.friends.add("SOV")
            elif reason == "unavailable":
                s.ready.clear()
            elif reason == "no_mission":
                s.done.remove("CHI_mission_to_the_soviet_union")
            elif reason == "late":
                s.d = ordinal("1945.1.1")
            else:
                s.opinions["SOV"] = 83
            s.days(8)
            self.assertFalse(s.contacts, reason)
        for country in ("USA", "ENG", "SOV", "JAP"):
            s = WorldTrial(country).alone("focus")
            s.click("expand")
            with self.assertRaises(ValueError):
                s.click("enable_contacts")

    def test_wartime_bypass_does_not_impersonate_a_branch_change(self):
        for t, bypass, conflict in [
            ("JAP", "JAP_ensure_temporary_peace_with_china", "JAP_support_the_kodoha_faction"),
            ("CHI", "CHI_anti_communism", "CHI_prioritize_the_interior"),
        ]:
            s = WorldTrial(t).alone("focus")
            s.war = True
            s.done.add(bypass)
            s.tick(2)
            self.assertTrue(s.has("running"))
            self.assertEqual(s.get("spent_days"), 1)
            s.done.add(conflict)
            s.tick(2)
            self.assertFalse(s.has("running"))
            self.assertEqual(s.get("spent_days"), 1)

    def test_only_the_actual_player_can_start(self):
        for t in TREES:
            with self.subTest(t=t):
                for attr in ("ai", "civil", "subject", "capitulated", "exile", "tree", "gov"):
                    s = WorldTrial(t)
                    setattr(s, attr, "incompatible" if attr in ("tree", "gov") else True)
                    with self.assertRaises(ValueError):
                        s.click("start")
                s = WorldTrial(t)
                s.click("domestic")
                self.assertTrue(s.has("off_foreign"))
                s.click("expand")
                s.click("enable_foreign")
                self.assertFalse(s.has("off_foreign"))
                s.ai = True
                s.tick()
                self.assertFalse(s.has("running"))
                self.assertEqual(s.get("heartbeat"), 0)
                self.assertEqual(s.get("paid"), 0)

    def test_human_projects_and_pause_resume_take_precedence(self):
        for t in TREES:
            with self.subTest(t=t):
                s = WorldTrial(t).alone("focus")
                s.days(5, 2)
                self.assertEqual(s.get("days"), 5)
                s.click("pause")
                s.days(7, 2)
                s = s.clone_save()
                s.click("resume")
                manual = next(
                    x.val.get("focus")
                    for x in TESTS[f"hcb_{s.key}_manual"].walk()
                    if x.key == "focus_progress"
                )
                s.focus = manual
                s.tick(2)
                self.assertEqual(s.get("current_status"), 4)
                self.assertEqual(s.get("spent_days"), 5)
                s.focus = None
                duration = 35 if t in ("SOV", "JAP") else 70
                s.days(duration - 6, 2)
                self.assertEqual(len(s.done), 0)
                s.tick(2)
                self.assertEqual(len(s.done), 1)
                self.assertEqual(s.get("spent_days"), duration)
                self.assertEqual(s.get("days"), 0)
                s.tick(2)
                self.assertEqual(s.get("current_status"), 3)
                self.assertEqual(s.get("spent_days"), duration)

    def test_insufficient_pp_or_unconfirmed_finish(self):
        s = WorldTrial("USA").alone("focus")
        s.tick(0.3)
        self.assertEqual(s.get("current_status"), 2)
        self.assertFalse(s.costs)
        s.fail.add("USA_continue_the_new_deal")
        s.days(70, 1)
        self.assertTrue(s.has("focus_error") and s.has("off_focus"))
        self.assertEqual(s.get("fcount"), 0)
        s.days(30, 2)
        self.assertEqual(s.get("spent_days"), 70)

    def test_skip_does_not_pay_for_or_reward_completed_focus(self):
        s = WorldTrial("CHI").alone("focus")
        s.skips.add(PROGRAMS["CHI"].priorities.split().index("united_front") + 1)
        s.tick(2)
        self.assertIn("CHI_united_front", s.done)
        self.assertEqual((s.get("skips"), s.get("fcount"), s.get("spent_days")), (1, 0, 1))

    def test_agency_suspends_when_ineligible(self):
        for t in TREES:
            s = WorldTrial(t).alone("agency")
            s.flags["fcb_agency_on"] = None
            s.tick(2)
            self.assertEqual(s.workers, 5)
            s.civil = True
            s.tick(2)
            self.assertFalse(s.has("running"))
            self.assertEqual(s.workers, 0)

    def test_manual_slots_are_never_used_twice(self):
        for t in TREES:
            with self.subTest(t=t):
                s = WorldTrial(t).alone("science")
                s.slots = 3
                s.labs = {"construction1", "basic_machine_tools"}
                s.tick()
                self.assertEqual((s.get("manual_labs"), s.get("labs")), (2, 1))
                first = CATALOGUE[int(s.get("task1")) - 1]
                self.assertNotIn(first, s.labs)
                self.assertIn(first, priority(t))
                s.labs.add(first)
                s.tick()
                self.assertEqual(s.get("labs"), 0)
                s.labs.clear()
                s.slots = 8
                s.tick()
                assigned = [s.get("task" + str(i)) for i in range(1, 9)]
                self.assertEqual(len(set(assigned) - {0}), 8)

    def test_factories_respect_control_and_peace_window(self):
        for t in TREES:
            s = WorldTrial(t).alone("build")
            s.project_capacity = 31
            first, second, *_ = map(int, SITES[t].split())
            s.control.discard(first)
            s.tick()
            self.assertEqual(s.orders, [(1, second)])
            self.assertEqual(s.get("civs"), int(t not in ("CHI", "PRC")))
            s.war = True
            s.tick()
            self.assertEqual(s.get("mils"), 1 + int(t in ("CHI", "PRC")))
            s.days(20)
            self.assertEqual(len(s.orders), min(4, {"PRC": 3}.get(t, 4)))

    def test_japan_can_order_a_bounded_civilian_margin_for_riken(self):
        def ready(date="1938.1.1"):
            s = WorldTrial("JAP").alone("build")
            s.d = ordinal(date) - 1
            s.war = True
            s.enemies = {"CHI"}
            s.civ = 32
            s.project_capacity = 46
            return s

        s = ready()
        s.tick()
        self.assertEqual(s.get("riken_civs"), 1)
        s.days(40)
        self.assertEqual(s.get("civs"), 1)
        self.assertGreater(s.get("mils"), 0)
        s.days(485)
        self.assertEqual(s.get("riken_civs"), 3)
        self.assertEqual(s.get("civs"), 3)
        for reason in ("early", "late", "enough", "completed", "USA", "ENG"):
            s = ready({"early": "1937.12.31", "late": "1940.6.1"}.get(reason, "1938.1.1"))
            if reason == "enough":
                s.civ = 37
            elif reason == "completed":
                s.done.add("JAP_fund_the_riken_institute")
            elif reason in ("USA", "ENG"):
                s.enemies.add(reason)
            s.tick()
            self.assertEqual(s.get("riken_civs"), 0, reason)
            self.assertEqual(s.get("mils"), 1, reason)

    def test_shipyards_obey_independent_switches_and_capacity(self):
        for t in TREES:
            with self.subTest(t=t):
                s = WorldTrial(t)
                s.docks = 2
                s.click("light")
                s.tick()
                self.assertEqual(s.lines, [])
                s.click("expand")
                s.click("enable_docks")
                s.tick()
                self.assertEqual(s.docks, 0)
                self.assertEqual(s.lines[-1][1:], ("convoy_1", 2))
                s.click("disable_docks")
                s.docks = 9
                s.days(2)
                self.assertEqual(len(s.lines), 1)
                self.assertEqual(s.get("lines"), 0)
                self.assertEqual(s.get("convoys"), 1)

    def test_escorts_need_tech_dlc_and_five_free_yards(self):
        for t, (tech, hull, _, _) in ESCORTS.items():
            s = WorldTrial(t).alone("docks")
            s.docks = 8
            s.days(2)
            self.assertEqual(s.docks, 5)
            s.known.add(tech)
            s.mtg = False
            s.tick()
            s.mtg, s.docks = True, 4
            s.tick()
            self.assertEqual(len(s.lines), 1)
            s.docks = 5
            s.tick()
            self.assertEqual(s.lines[-1][1:], (hull, 5))
            self.assertEqual(s.docks, 0)
            s.tick()
            self.assertFalse(s.has("dock_error"))
            self.assertFalse(s.has("dock_pending"))

    def test_unallocated_order_stops_only_escort_runs_until_reenabled(self):
        s = WorldTrial("ENG").alone("docks")
        s.known.add(ESCORTS["ENG"][0])
        s.docks, s.auto_allocate = 10, False
        s.days(160)
        self.assertTrue(s.has("dock_error"))
        self.assertEqual((s.get("escorts"), s.get("convoys")), (1, 2))
        s.auto_allocate = True
        s.click("expand")
        s.click("disable_docks")
        s.click("enable_docks")
        s.days(2)
        self.assertFalse(s.has("dock_error"))
        self.assertEqual(s.get("escorts"), 2)

    def test_simultaneous_delivery_can_mask_a_real_assignment(self):
        for t, (tech, _, _, _) in ESCORTS.items():
            with self.subTest(t=t):
                s = WorldTrial(t).alone("docks")
                s.known.add(tech)
                s.docks = 14
                s.days(2)
                self.assertEqual((s.get("dock_before"), s.docks), (11, 6))
                # Model a same-tick reading followed by an old batch finishing.
                s.vars["fcb_dock_after"] = s.docks
                s.docks += 5
                s.tick()
                self.assertFalse(s.has("dock_review") or s.has("dock_error"))

    def test_escort_review_waits_for_new_output_and_respects_both_intervals(self):
        s = WorldTrial("USA").alone("docks")
        s.known.add(ESCORTS["USA"][0])
        s.docks, s.auto_allocate, s.screens = 11, False, 22
        s.days(2)
        s.screens += 3
        s.tick()
        self.assertTrue(s.has("dock_review"))
        self.assertEqual(s.get("dock_output"), 25)
        s = s.clone_save()
        # Other vessels can occupy yards while the order is still unconfirmed.
        s.docks = 6
        s.days(66)
        self.assertTrue(s.has("dock_review"))
        self.assertEqual(s.get("escorts"), 1)
        s.screens += 1
        s.auto_allocate = True
        s.days(7)
        self.assertEqual(s.get("escorts"), 1)
        self.assertTrue(s.has("dock_retry"))
        s.days(2)
        self.assertEqual(s.get("escorts"), 2)
        self.assertFalse(s.has("dock_review") or s.has("dock_retry") or s.has("dock_error"))

    def test_output_alone_never_permits_unbounded_escort_retries(self):
        s = WorldTrial("ENG").alone("docks")
        s.known.add(ESCORTS["ENG"][0])
        s.docks, s.auto_allocate = 17, False
        s.days(3)
        s.screens = 1
        s.days(58)
        self.assertEqual(s.get("escorts"), 1)
        s.tick()
        self.assertEqual(s.get("escorts"), 2)
        s.screens = 2
        s.tick()
        self.assertTrue(s.has("dock_error"))
        s.days(300)
        self.assertEqual((s.get("escorts"), s.get("convoys")), (2, 3))
        s.click("expand")
        s.click("disable_docks")
        s.click("enable_docks")
        self.assertFalse(s.has("dock_error") or s.has("dock_retry"))

    def test_escort_review_timeout_survives_save_and_keeps_convoy_requests(self):
        s = WorldTrial("SOV").alone("docks")
        s.known.add(ESCORTS["SOV"][0])
        s.docks, s.auto_allocate = 11, False
        s.days(122)
        self.assertTrue(s.has("dock_review"))
        self.assertFalse(s.has("dock_error"))
        s = s.clone_save()
        s.tick()
        self.assertFalse(s.has("dock_review"))
        self.assertTrue(s.has("dock_error"))
        s.days(31)
        self.assertEqual((s.get("escorts"), s.get("convoys")), (1, 2))

    def test_renewed_vacancies_cannot_create_unbounded_naval_orders(self):
        for t in TREES:
            s = WorldTrial(t).alone("docks")
            cap = 0
            if t in ESCORTS:
                tech, _, _, cap = ESCORTS[t]
                s.known.add(tech)
            s.docks = 300
            s.days(3285)
            self.assertEqual(s.get("convoys"), 16)
            self.assertEqual(s.get("escorts"), cap)
            self.assertEqual(s.docks, 300 - 16 * 3 - cap * 5)
            self.assertEqual(len(s.lines), 16 + cap)
            self.assertEqual(len(set(d for d, _, _ in s.lines)), len(s.lines))
            for is_convoy, cooldown in [(True, 150), (False, 60)]:
                days = [d for d, k, _ in s.lines if (k == "convoy_1") == is_convoy]
                self.assertTrue(all(b - a >= cooldown for a, b in zip(days, days[1:])))

    def test_no_idle_capacity_no_requests(self):
        for t in TREES:
            s = WorldTrial(t).alone("lines")
            s.known = {"infantry_weapons1", "iw_small_airframe", "basic_small_airframe"}
            s.available = 0
            s.days(5)
            self.assertEqual(s.lines, [])
            s.available = 1
            s.vars["fcb_demand"] = s.mil - 1
            s.days(21)
            self.assertEqual(len(s.lines), 1)
            self.assertEqual(s.lines[0][-1], 1)

    def test_direct_wars_need_the_exact_goal_and_historical_window(self):
        for t in ("JAP", "SOV"):
            for w in WINDOWS[t]:
                with self.subTest(target=w.target):
                    s = WorldTrial(t).alone("foreign")
                    s.subjects |= {("PHI", "USA"), ("INS", "HOL"), ("MAL", "ENG")}
                    s.d = ordinal(w.start) - 1
                    s.done.add(w.focus)
                    s.goals.add((w.target, w.goal))
                    s.run("foreign")
                    self.assertFalse(s.enemies)
                    s.d += 1
                    s.permission = False
                    s.run("foreign")
                    self.assertFalse(s.enemies)
                    s.permission = True
                    s.pacts.add(w.target)
                    s.run("foreign")
                    self.assertFalse(s.enemies)
                    s.pacts.clear()
                    s.goals = {(w.target, "wrong_type")}
                    s.run("foreign")
                    self.assertFalse(s.enemies)
                    s.goals = {(w.target, w.goal)}
                    if w.overlord:
                        for group in (s.friends, s.pacts, s.guarantees, s.co_belligerents):
                            group.add(w.overlord)
                            s.run("foreign")
                            self.assertFalse(s.enemies)
                            group.clear()
                        s.subjects.remove((w.target, w.overlord))
                        s.run("foreign")
                        self.assertFalse(s.enemies)
                        s.subjects.add((w.target, w.overlord))
                    later = s.clone_save()
                    later.d = ordinal(w.stop)
                    later.run("foreign")
                    self.assertFalse(later.enemies)
                    s.run("foreign")
                    self.assertEqual(s.enemies, {w.target})
                    self.assertEqual(s.get("entries"), 1)
                    s.days(5)
                    self.assertEqual(s.get("entries"), 1)

    def test_defensive_entries_require_a_real_partner(self):
        for t in ("CHI", "PRC", "USA", "ENG"):
            for w in WINDOWS[t]:
                with self.subTest(tag=t, ally=w.partner, target=w.target):
                    s = WorldTrial(t).alone("foreign")
                    s.d = ordinal(w.start) + 2
                    if w.target == "GER" and t == "USA":
                        s.enemies.add("JAP")
                    if w.target == "ITA":
                        s.enemies.add("GER")
                    s.run("foreign")
                    self.assertNotIn(w.target, s.enemies)
                    s.defenses.add((w.partner, w.target))
                    s.run("foreign")
                    self.assertNotIn(w.target, s.enemies)
                    s.friends.add(w.partner)
                    s.flags["fcb_off_foreign"] = None
                    s.tick()
                    self.assertNotIn(w.target, s.enemies)
                    del s.flags["fcb_off_foreign"]
                    s.tick()
                    self.assertIn(w.target, s.enemies)
