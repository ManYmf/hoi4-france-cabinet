"""Regression fixtures for the emitted domestic and construction decisions."""

import unittest

from campaigns import TREES
from economies import SITES
from sandbox import test as compare
from test_historical import WorldTrial


class CabinetTrial(WorldTrial):
    """Supply inputs, effects and native charges for a few specific decisions."""

    def __init__(self, tag):
        super().__init__(tag)
        self.ideas = {"war_economy"}
        self.people = 250000
        self.stability = 0.85
        self.army_xp = 0
        self.ws = 0.95
        self.pp = 500.63
        self.expanded = set()
        self.hired = {"one", "two", "three"}
        self.vars.update(
            senators_support=100,
            senators_total=100,
            representatives_support=435,
            representatives_total=435,
        )

    def value(self, x):
        if x in self.vars:
            return self.vars[x]
        return super().value(x)

    def check(self, node, scope):
        k, op, v = node
        if k == "has_variable":
            return v in self.vars
        if k in ("congress_medium_support_trigger", "congress_high_support_trigger"):
            return (self.vars["senators_support"] >= 60) == (v == "yes")
        if k == "has_state_flag":
            assert v == "infrastructure_building_slot_flag"
            return scope in self.expanded
        values = {
            "has_army_experience": self.army_xp,
            "has_manpower": self.people,
            "manpower_per_military_factory": self.people / self.mil,
            "enemies_strength_ratio": self.enemy_ratio,
            "has_stability": self.stability,
            "num_of_available_civilian_factories": self.project_capacity - self.workers,
        }
        if k in values:
            return compare(values[k], op, self.value(v))
        return super().check(node, scope)

    def policy(self, k, v):
        if k != "activate_decision":
            return super().policy(k, v)
        if v in self.fail:
            return
        assert v not in self.active
        duration, cost = {
            "SOV_forge_production_reports": (90, 25),
            "USA_small_lobby_effort": (30, 0),
            "USA_medium_lobby_effort": (45, 0),
            "CHI_army_reform": (90, 0),
            "infrastructure_building_slot": (0, 100),
            "war_bonds": (180, 50),
        }[v]
        if v == "CHI_army_reform":
            assert self.army_xp >= 75
            self.army_xp -= 75
        if v == "infrastructure_building_slot":
            state = next(
                s for s in self.owned & self.control - self.expanded if self.regions[s][0] == 5
            )
            self.expanded.add(state)
            infra, free = self.regions[state]
            self.regions[state] = (infra, free + 1)
        if duration:
            self.active[v] = self.d + duration
        self.events.append((self.d, "decision", v))
        if self.native_pp and cost:
            self.debit(cost)

    def end_decision(self, name):
        if name == "CHI_army_reform":
            step = next(i for i in (1, 2, 3) if f"CHI_army_corruption_{i}" in self.ideas)
            self.ideas.remove(f"CHI_army_corruption_{step}")
            if step > 1:
                self.ideas.add(f"CHI_army_corruption_{step - 1}")

    def other_effect(self, node, scope):
        if node.key == "every_owned_state":
            for state in self.owned:
                if self.condition(node.val.get("limit"), state):
                    self.effect(node.val, state)
            return
        return super().other_effect(node, scope)


class DomesticPolicies(unittest.TestCase):
    def test_recruitment_is_conditional_and_capped(self):
        for t in TREES:
            with self.subTest(tag=t):
                s = CabinetTrial(t).alone("politics")
                s.ideas.add("volunteer_only")
                s.people = 0
                s.run("policy")
                self.assertEqual(s.get("paid"), 0)
                s.war = True
                s.ws = 0.4
                s.people = 35000
                s.run("policy")
                self.assertEqual(s.get("paid"), 0)
                s.people = 100
                s.run("policy")
                self.assertIn("limited_conscription", s.ideas)
                s.days(170)
                self.assertEqual(s.get("paid"), 150)
                s.days(220)
                self.assertEqual(s.get("paid"), 300)
                self.assertIn("extensive_conscription", s.ideas)
                self.assertAlmostEqual(s.pp, 200.63)

    def test_isolation_and_british_restriction(self):
        for tag, idea in [("USA", "undisturbed_isolation"), ("USA", "isolation"), ("ENG", None)]:
            s = CabinetTrial(tag).alone("politics")
            s.war, s.ws, s.people = True, 0.4, 0
            s.ideas = {"volunteer_only"}
            if idea:
                s.ideas.add(idea)
            else:
                s.flags["ENG_cannot_increase_conscription_law"] = None
            s.days(6)
            self.assertIn("volunteer_only", s.ideas)
            self.assertEqual(s.get("paid"), 0)

    def test_bonds_paid_once_even_at_fractional_balance(self):
        for native in (True, False):
            for t in TREES:
                s = CabinetTrial(t).alone("politics")
                s.war = True
                s.native_pp = native
                s.days(380)
                self.assertEqual(s.get("paid"), 50)
                self.assertEqual(s.get("initiatives"), 1)
                self.assertAlmostEqual(s.pp, 450.63)
                self.assertTrue(s.has("bonds"))
            s = CabinetTrial("SOV").alone("politics")
            s.war = True
            s.vars["GER_war_bonds_var"] = 100
            s.run("policy")
            self.assertEqual(s.get("paid"), 0)
            s = CabinetTrial("CHI").alone("politics")
            s.war = True
            s.stability = 0.6
            s.run("policy")
            self.assertEqual(s.get("paid"), 0)

    def test_no_pp_spent_on_unconfirmed_policy_and_reserve(self):
        s = CabinetTrial("ENG").alone("politics")
        s.flags["fcb_reserve"] = None
        s.war = True
        s.pp = 199.63
        s.run("policy")
        self.assertEqual(s.get("paid"), 0)
        s.pp += 1
        s.fail.add("war_bonds")
        s.run("policy")
        self.assertEqual(s.get("paid"), 0)
        self.assertTrue(s.has("policy_error") and s.has("off_politics"))

    def test_army_reform_never_uses_xp_twice(self):
        s = CabinetTrial("CHI").alone("politics")
        s.ideas.add("CHI_army_corruption_3")
        s.army_xp = 150
        s.run("policy")
        self.assertEqual(s.army_xp, 150)
        s.done.add("CHI_army_reform")
        s.army_xp = 74
        s.run("policy")
        self.assertEqual(s.army_xp, 74)
        s.army_xp = 150
        s.days(85)
        self.assertEqual(s.army_xp, 75)
        s.days(120)
        self.assertEqual(s.army_xp, 0)
        self.assertEqual(s.get("initiatives"), 2)
        self.assertIn("CHI_army_corruption_1", s.ideas)
        s.army_xp = 150
        s.days(210)
        self.assertEqual(s.get("initiatives"), 3)
        self.assertEqual(s.army_xp, 75)
        self.assertEqual(s.get("paid"), 0)

    def test_paranoia_checks_price_and_reenable_time(self):
        s = CabinetTrial("SOV").alone("politics")
        s.vars.update(SOV_paranoia=35, SOV_paranoia_calm_down_stalin_decision_cost=25)
        s.run("policy")
        self.assertEqual(s.get("paid"), 0)
        s.flags["SOV_paranoia_system_active_flag"] = None
        s.days(260)
        self.assertEqual(s.get("paid"), 25)
        s.vars["SOV_paranoia_calm_down_stalin_decision_cost"] = 50
        s.days(30)
        self.assertEqual(s.get("paid"), 25)
        s.vars["SOV_paranoia_calm_down_stalin_decision_cost"] = 25
        s.days(7)
        self.assertEqual(s.get("paid"), 50)

    def test_us_congress_never_lobbies_twice_at_once(self):
        s = CabinetTrial("USA").alone("politics")
        s.flags["fcb_reserve"] = None
        s.run("policy")
        self.assertFalse(s.active)
        s.vars["senators_support"] = 32
        s.pp = 150
        s.run("policy")
        self.assertFalse(s.active)
        s.pp = 188
        s.days(42)
        self.assertIn("USA_medium_lobby_effort", s.active)
        self.assertEqual(s.get("initiatives"), 1)
        self.assertEqual(s.get("paid"), 0)
        s.vars["senators_support"] = 98
        s.days(22)
        self.assertFalse(s.active)

    def test_queue_is_checked_for_all_building_families(self):
        for kind in ("industrial_complex", "arms_factory", "dockyard", "infrastructure"):
            s = CabinetTrial("USA").alone("build")
            first, second, *_ = map(int, SITES["USA"].split())
            s.queue[first] = 100
            s.queue_type[first] = kind
            s.tick()
            self.assertEqual(s.orders, [(1, second)])
            self.assertEqual(s.get("civs"), 1)

    def test_unlock_requires_idle_full_states_both_modules_and_funds(self):
        for tag in ("CHI", "PRC"):
            for native in (True, False):
                s = CabinetTrial(tag).alone("build")
                state = int(SITES[tag].split()[0])
                s.owned = s.control = {state}
                s.regions = {state: (5, 0)}
                s.native_pp = native
                s.run("build")
                self.assertFalse(s.expanded)
                del s.flags["fcb_off_politics"]
                s.pp = 249
                s.run("build")
                self.assertFalse(s.expanded)
                s.pp = 250.63
                s.project_capacity = 0
                s.run("build")
                self.assertFalse(s.expanded)
                s.project_capacity = 10
                s.run("build")
                self.assertEqual(s.expanded, {state})
                self.assertEqual(s.get("paid"), 100)
                self.assertAlmostEqual(s.pp, 150.63)
                s.run("build")
                self.assertEqual(s.orders, [(0, state)])
                self.assertEqual(s.get("mils"), 1)
                self.assertEqual(s.get("initiatives"), 1)

    def test_infrastructure_waits_for_completion(self):
        s = CabinetTrial("PRC").alone("build")
        state = int(SITES["PRC"].split()[0])
        s.owned = s.control = {state}
        s.regions = {state: (4, 0)}
        del s.flags["fcb_off_politics"]
        s.days(129)
        self.assertEqual(s.get("infra"), 1)
        self.assertFalse(s.expanded)
        self.assertEqual(s.get("paid"), 0)
        s.days(4)
        self.assertEqual(s.get("paid"), 100)
        self.assertEqual(s.get("mils"), 1)
        self.assertEqual(s.get("infra"), 1)
