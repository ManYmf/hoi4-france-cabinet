"""Small, fail-closed test double for this mod's emitted scripts. No running game needed.
The parser reads the release files, including scripted effects, triggers and decisions.
The simulated world only supplies input values and the subset of vanilla consequences
that can change the policy. This is a regression test, not an implementation of HOI4.
"""

import copy
from functools import lru_cache

from build import DIST, GAME, SLUG
from clause import Block, read
from plan import ADVISORS, AGENCY_PROJECTS, AVIATION, EQUIPMENT, FOCI, LAWS, STATES

MOD = DIST / SLUG / "common"


def scripts(folder, prefix="fcb"):
    return {
        k: v for file in sorted((MOD / folder).glob(prefix + "_*.txt")) for k, op, v in read(file)
    }


TRIGGERS = scripts("scripted_triggers")
EFFECTS = scripts("scripted_effects")
MODIFIERS = scripts("dynamic_modifiers")
UPGRADES = {
    name: (cost, levels, prerequisite, tech)
    for name, cost, levels, prerequisite, tech in AGENCY_PROJECTS
}
BUTTONS = {n.key: n.val for n in scripts("decisions")["fcb_cabinet"]}
DAILY = scripts("on_actions")["on_actions"].get("on_daily_FRA").get("effect")
if GAME is not None:
    history = read(GAME / "history/countries/FRA - France.txt")
    START_IDEAS = {n.key for n in history.get("add_ideas")}
    START_TECH = {n.key for n in history.get("set_technology")}
else:
    # Minimal synthetic inputs for running the behaviour tests without the game.
    START_IDEAS = {
        "FRA_disjointed_government",
        "FRA_inefficient_economy_2",
        "FRA_victors_of_wwi",
        "FRA_protected_by_the_maginot_line",
    }
    START_TECH = {choices[-1][0] for choices in EQUIPMENT.values()}
MONTHS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]


@lru_cache(None)
def ordinal(s):
    y, m, d = map(int, s.split("."))
    return (y - 1936) * 365 + sum(MONTHS[: m - 1]) + d - 1


def pretty(t):
    m = 1
    y, t = divmod(t, 365)
    while t >= MONTHS[m - 1]:
        t -= MONTHS[m - 1]
        m += 1
    return f"{1936 + y}-{m:02d}-{t + 1:02d}"


def test(a, op, b):
    if op == "=":
        return a == b
    if op == ">":
        return a > b
    if op == "<":
        return a < b
    if op == "greater_than_or_equals":
        return a >= b
    raise ValueError((a, op, b))


def world():
    # Synthetic (infrastructure, free slots) pairs for the build planner.
    return {s: (4 if s in (15, 16, 17, 18, 20, 24, 27, 28, 29, 30, 785) else 3, 4) for s in STATES}


class Trial:
    hooks = DAILY
    buttons = BUTTONS
    prefix = "fcb_"
    effects = EFFECTS

    def __init__(self):
        self.d = 0
        self.tag = "FRA"
        self.gov = "democratic"
        self.tree = "french_focus"
        self.ai = self.civil = self.capitulated = self.subject = self.exile = False
        self.faction = self.war = False
        self.uk = True
        self.enemy_ratio = 0.6
        self.ws = 0.1
        self.communism = 0.18
        self.mil = 8
        self.civ = 34
        self.available = 2
        self.pp = 0
        self.income = 0
        self.speed = 0.05
        self.slots = 3
        self.vars = {}
        self.tmp = {}
        self.flags = {}
        self.expiring = {}
        self.active = {}
        self.labs = set()
        self.focus = None
        self.done = set()
        self.ideas = START_IDEAS | {LAWS[0]}
        self.known = START_TECH | {"iw_small_airframe"}
        self.hired = set()
        self.bba = True
        self.lar = True
        self.agency = False
        self.agency_speed = 0
        self.upgrades = {}
        self.slot_dates = []
        self.operatives = 0
        self.project_capacity = 19
        self.workers = 0
        self.worker_expiry = None
        self.civ_days = 0
        self.blocked = set()
        self.orders = []
        self.lines = []
        self.queue = {}
        self.queue_type = {}
        self.regions = world()
        self.control = set(self.regions) | {735, 32}
        self.owned = set(self.control)
        self.events = []
        self.costs = []
        self.fail = set()
        self.native_pp = False

    def clone_save(self):
        # Simulate the persistence boundary: only persistent state, never temporary variables.
        other = copy.deepcopy(self)
        other.tmp = {}
        return other

    def get(self, name):
        return self.vars.get("fcb_" + name, 0)

    def has(self, name):
        return "fcb_" + name in self.flags

    def value(self, x):
        if x.startswith("fcb_"):
            return self.tmp.get(x, self.vars.get(x, 0))
        if x == "political_power":
            return self.pp
        if x == "amount_research_slots":
            return self.slots
        if x == "num_of_military_factories":
            return self.mil
        if x == "modifier@research_speed_factor":
            return self.speed
        if x == "modifier@agency_upgrade_time":
            return self.agency_speed
        if x == "modifier@civilian_factory_use":
            return self.workers
        if x == "agency_upgrade_number":
            return sum(self.upgrades.values())
        if x == "num_of_civilian_factories_available_for_projects":
            return max(0, self.project_capacity - self.workers)
        if x == "num_of_operatives":
            return self.operatives
        if x == "num_operative_slots":
            return len(self.slot_dates)
        if x == "num_free_operative_slots":
            return max(0, sum(day <= self.d for day in self.slot_dates) - self.operatives)
        return float(x)

    def condition(self, body, scope=None):
        return all(self.check(n, scope) for n in body)

    def check(self, node, scope):
        k, op, v = node
        if k == "AND":
            return self.condition(v, scope)
        if k == "OR":
            return any(self.check(n, scope) for n in v)
        if k == "NOT":
            assert len(v) == 1, "Review NOT semantics before extending"
            return not self.condition(v, scope)
        if k == "has_tech":
            return v in self.known
        if k == "is_researching_technology":
            return v in self.labs
        if k == "has_completed_focus":
            return v in self.done
        if k == "focus_progress":
            return self.focus is not None and self.focus == v.get("focus")
        if k == "has_country_flag":
            return v in self.flags
        if k == "check_variable":
            if v.get("var"):
                return test(self.value(v.get("var")), v.get("compare"), self.value(v.get("value")))
            name, cmp, amount = v[0]
            return test(self.value(name), cmp, self.value(amount))
        if k.startswith("fcb_"):
            return self.condition(TRIGGERS[k], scope) == (v == "yes")
        if k == "can_research":
            return v not in self.known and v not in self.blocked
        if k == "date":
            return test(self.d, op, ordinal(v))
        if k == "has_idea":
            return v in self.ideas
        if k == "has_character":
            return v in ADVISORS
        if k == "has_decision":
            return v in self.active
        if k == "has_dlc":
            if v == '"La Resistance"':
                return self.lar
            assert v == '"By Blood Alone"'
            return self.bba
        if k == "has_dynamic_modifier":
            assert v == "fcb_agency_workers"
            return self.worker_expiry is not None
        if k == "has_intelligence_agency":
            return self.agency == (v == "yes")
        if k == "has_done_agency_upgrade":
            return self.upgrades.get(v, 0) >= UPGRADES[v][1]
        if k in {
            "num_of_operatives",
            "num_operative_slots",
            "num_free_operative_slots",
            "agency_upgrade_number",
            "num_of_civilian_factories_available_for_projects",
        }:
            return test(self.value(k), op, self.value(v))
        if k in ("tag", "original_tag"):
            return v == self.tag
        if k == "has_focus_tree":
            return self.tree == v
        if k == "has_government":
            return ("democratic" if scope == "ENG" else self.gov) == v
        if k == "has_war_with":
            return not self.uk
        if k == "amount_taken_ideas":
            return test(len(self.hired), v[0].op, int(v[0].val))
        if k in ADVISORS or k == "ENG":
            return self.condition(v, k)
        if k == "any_owned_state":
            return any(self.condition(v, s) for s in self.owned)
        if k == "any_enemy_country":
            return self.war and self.condition(v, "enemy")
        if k == "ic_ratio":
            return test(self.enemy_ratio, ">", float(v.get("ratio")))
        if k.isnumeric():
            return self.condition(v, int(k))
        if k == "state":
            return scope == int(v)
        if k == "is_owned_by":
            return scope in self.owned
        if k == "is_core_of":
            return scope in self.regions
        if k in ("is_controlled_by", "is_fully_controlled_by"):
            return scope in self.control
        if k == "can_construct_building":
            if v == "infrastructure":
                return scope in self.regions and self.regions[scope][0] < 5
            return self.regions.get(scope, (0, 0))[1] > 0
        if k == "infrastructure":
            return test(self.regions.get(scope, (0, 0))[0], op, float(v))
        if k == "free_building_slots":
            kind = v.get("building")
            infra, room = self.regions.get(scope, (5, 0))
            n = 5 - infra if kind == "infrastructure" else room
            if v.get("include_constructions") == "yes" and scope in self.queue:
                n -= int(self.queue_type.get(scope, "arms_factory") == kind)
            if v.get("include_locked") == "yes":
                n += 2
            return test(n, next(x.op for x in v if x.key == "size"), int(v.get("size")))
        conditions = {
            "always": True,
            "is_ai": self.ai,
            "has_war": self.war,
            "has_civil_war": self.civil,
            "has_capitulated": self.capitulated,
            "is_subject": self.subject,
            "is_government_in_exile": self.exile,
            "is_in_faction": self.faction,
            "exists": self.uk,
            "is_hired_as_advisor": scope in self.hired,
        }
        if k in conditions:
            return conditions[k] == (v == "yes")
        values = {
            "num_of_factories": self.mil + self.civ,
            "num_of_civilian_factories": self.civ,
            "num_of_military_factories": self.mil,
            "num_of_available_military_factories": self.available,
            "has_war_support": self.ws,
            "amount_research_slots": self.slots,
            "has_political_power": self.pp,
            "political_power_daily": self.income,
            "communism": self.communism,
        }
        if k in values:
            return test(values[k], op, self.value(v))
        raise ValueError("Unknown trigger " + str(node)[:100])

    def finish(self, name):
        if name in self.fail:
            return
        assert name not in self.done, name
        self.done.add(name)
        k = next(key for key, v in FOCI.items() if v == name)
        self.events.append((self.d, "focus", k))
        if k == "L":
            self.ideas.add("FRA_matignon_agreements")
        if k == "F":
            self.pp += 120
        if k == "G":
            self.flags["FRA_strengthen_government_support_focus_flag"] = None
            idea = "FRA_strengthen_government_support_focus"
            self.ideas.add(idea)
            self.expiring[idea] = self.d + 365
        if k == "N":
            self.ideas.discard("FRA_inefficient_economy_2")
            self.ideas.add("FRA_inefficient_economy_1")
        if k == "C":
            self.ideas.discard("FRA_inefficient_economy_1")
            self.ideas.discard("FRA_inefficient_economy_2")
        if k == "D":
            self.ideas.discard("FRA_disjointed_government")
        if k == "O":
            self.ideas.discard("FRA_victors_of_wwi")
        if k == "Q":
            self.slots += 1
        if k == "T":
            self.ideas.add("FRA_dirigisme")
        if k == "U":
            self.faction = True  # fixture in which the UK accepts
        if k in "SAHW":
            self.mil += {"S": 4, "A": 2, "H": 4, "W": 4}[k]

    def debit(self, n):
        self.pp -= n
        assert self.pp >= -1e-6 or (n == 1 and self.income >= 1), (self.d, n, self.pp)
        self.costs.append((self.d, n))

    def policy(self, k, v):
        if k == "activate_advisor":
            if v in self.fail:
                return
            assert v not in self.hired and len(self.hired) < 3
            self.ideas.add(v)
            self.hired.add(v)
            cost = 150
        elif k == "activate_decision":
            if v in self.fail:
                return
            if v == "FRA_revoke_the_matignon_agreements":
                self.ideas.remove("FRA_matignon_agreements")
            else:
                assert v not in self.active
                self.active[v] = self.d + 120
            cost = 50
        elif k == "swap_ideas":
            new = v.get("add_idea")
            if new in self.fail:
                return
            self.ideas.remove(v.get("remove_idea"))
            self.ideas.add(new)
            v = new
            cost = 75 if "FRA_dirigisme" in self.ideas else 150
        else:
            raise ValueError(k)
        self.events.append((self.d, "policy", v))
        if self.native_pp:
            self.debit(cost)

    def effect(self, body, scope=None):
        matched = None
        for node in body:
            k, op, v = node
            if k in ("if", "else_if", "else"):
                if k == "if":
                    matched = False
                assert matched is not None
                if not matched and (k == "else" or self.condition(v.get("limit"), scope)):
                    self.effect(v, scope)
                    matched = True
                continue
            matched = None
            if k in ("limit", "custom_effect_tooltip", "log"):
                continue
            if k.startswith(("fcb_", self.prefix)):
                assert v == "yes"
                self.effect(self.effects[k], scope)
            elif k == "hidden_effect":
                self.effect(v, scope)
            elif k.isdigit():
                self.effect(v, int(k))
            elif k == "set_country_flag":
                if isinstance(v, Block):
                    self.flags[v.get("flag")] = self.d + int(v.get("days"))
                else:
                    self.flags[v] = None
            elif k == "clr_country_flag":
                self.flags.pop(v, None)
            elif k in ("clamp_temp_variable", "clamp_variable"):
                var = v.get("var")
                target = self.tmp if "_temp_" in k else self.vars
                target[var] = min(float(v.get("max")), max(float(v.get("min")), target[var]))
            elif k in (
                "set_variable",
                "set_temp_variable",
                "add_to_variable",
                "add_to_temp_variable",
                "subtract_from_variable",
                "subtract_from_temp_variable",
                "multiply_variable",
            ):
                target = self.tmp if "_temp_" in k else self.vars
                var, _, x = v[0]
                n = self.value(x)
                if k.startswith("set_"):
                    target[var] = n
                elif k.startswith("add_"):
                    target[var] = round(target.get(var, 0) + n, 6)
                elif k == "multiply_variable":
                    target[var] = round(target[var] * n, 6)
                else:
                    target[var] = round(target.get(var, 0) - n, 6)
            elif k == "add_political_power":
                self.debit(-float(v))
            elif k == "complete_national_focus":
                self.finish(v)
            elif k == "set_technology":
                tech = v[0].key
                if tech in self.fail:
                    continue
                assert tech not in self.known and tech not in self.labs
                self.known.add(tech)
                self.events.append((self.d, "research", tech))
            elif k in ("activate_advisor", "activate_decision", "swap_ideas"):
                self.policy(k, v)
            elif k in ("remove_dynamic_modifier", "add_dynamic_modifier"):
                key = v.get("modifier")
                assert key == "fcb_agency_workers"
                if k == "remove_dynamic_modifier":
                    self.worker_expiry = None
                    self.workers = 0
                elif key not in self.fail:
                    self.worker_expiry = self.d + int(v.get("days"))
                    self.workers = self.value(MODIFIERS[key].get("civilian_factory_use"))
                    assert self.workers > 0
            elif k == "create_intelligence_agency":
                assert self.lar and not self.agency and v == "yes"
                if k not in self.fail:
                    self.agency = True
                    self.slot_dates.append(self.d + 30)
                    self.events.append((self.d, "agency", "created"))
            elif k == "upgrade_intelligence_agency":
                assert self.lar and self.agency
                _, levels, prerequisite, tech = UPGRADES[v]
                assert self.upgrades.get(v, 0) < levels
                assert (
                    not prerequisite
                    or self.upgrades.get(prerequisite, 0) == UPGRADES[prerequisite][1]
                )
                assert not tech or tech in self.known
                if v not in self.fail:
                    self.upgrades[v] = self.upgrades.get(v, 0) + 1
                    if self.value("agency_upgrade_number") == 5:
                        self.slot_dates.append(self.d + 30)
                    self.events.append((self.d, "agency", v))
            elif k == "create_operative_leader":
                assert self.lar and self.agency and self.value("num_free_operative_slots") > 0
                assert v.get("bypass_recruitment") == "yes"
                if k not in self.fail:
                    self.operatives += 1
                    self.events.append((self.d, "operative", self.operatives))
            elif k == "add_building_construction":
                assert scope in self.control and scope in self.owned and scope not in self.queue
                kind = v.get("type")
                infra, room = self.regions[scope]
                assert (infra < 5) if kind == "infrastructure" else (room > 0)
                self.queue_type[scope] = kind
                self.orders.append((self.d, scope))
                self.queue[scope] = self.d + 130  # illustrative external completion
            elif k == "add_equipment_production":
                self.lines.append(
                    (self.d, v.get("equipment").get("type"), int(v.get("requested_factories")))
                )
            else:
                self.other_effect(node, scope)

    def other_effect(self, node, scope):
        raise ValueError("Unknown effect " + str(node)[:100])

    def click(self, name):
        button = self.buttons[self.prefix + name]
        self.tmp = {}
        if not all(self.condition(button.get(k)) for k in ("allowed", "visible", "available")):
            raise ValueError("Button not available " + name)
        self.effect(button.get("complete_effect"))

    def tick(self, pp=0):
        self.d += 1
        self.civ_days += self.workers
        if self.worker_expiry is not None and self.worker_expiry <= self.d:
            self.workers = 0
            self.worker_expiry = None
        self.tmp = {}
        self.income = pp
        self.pp = round(self.pp + pp, 6)
        for f, t in list(self.flags.items()):
            if t is not None and t <= self.d:
                del self.flags[f]
        for idea, t in list(self.expiring.items()):
            if t <= self.d:
                self.ideas.discard(idea)
                del self.expiring[idea]
        for name, t in list(self.active.items()):
            if t <= self.d:
                self.end_decision(name)
                del self.active[name]
        for state, t in list(self.queue.items()):
            if t <= self.d:
                infra, room = self.regions[state]
                kind = self.queue_type.pop(state, "arms_factory")
                if kind == "infrastructure":
                    self.regions[state] = (infra + 1, room)
                else:
                    self.regions[state] = (infra, room - 1)
                    self.mil += kind == "arms_factory"
                    self.civ += kind == "industrial_complex"
                del self.queue[state]
        self.effect(self.hooks)

    def end_decision(self, name):
        short = next(s for r, s, _ in AVIATION if name == "FRA_reorganize_aviation_industry_" + r)
        self.flags["FRA_" + short + "_formed"] = None
        self.mil += 1

    def days(self, n, pp=0):
        for _ in range(n):
            self.tick(pp)

    def module(self, name):
        self.tmp = {}
        self.effect(EFFECTS["fcb_" + name + "_day"])


def campaign(fast=False, reload_day=None):
    s = Trial()
    s.click("start")
    if fast:
        s.click("expand")
        s.click("set_fast")
    for i in range(70 * 26):
        if i == reload_day:
            s = s.clone_save()
        if i == 280:
            s.ws = 0.13
        if i == ordinal("1937.7.15"):
            s.ws = 0.16
        if i == ordinal("1939.3.20"):
            s.ws = 0.26
        if i == ordinal("1939.9.3"):
            s.ws = 0.6
            s.war = True
        pp = 2.0 - 0.8 * ("FRA_disjointed_government" in s.ideas) + 0.3 * (ADVISORS[0] in s.hired)
        s.tick(pp)
        assert s.get("labs") <= s.slots - len(s.labs)
        assert len(s.queue) <= 3
        assert s.get("paid") + s.get("spent_days") == sum(n for _, n in s.costs)
        assert not any(s.has(k + "_error") for k in ("focus", "science", "policy"))
    return s


if __name__ == "__main__":
    for fast in (False, True):
        s = campaign(fast, 731)
        print("Early reform" if fast else "Balanced", s.d)
        print(" ".join(key + "=" + pretty(d) for d, k, key in s.events if k == "focus"))
        print(
            "Policy PP",
            s.get("paid"),
            "research",
            s.get("rcount"),
            "orders",
            len(s.orders),
            "lines",
            len(s.lines),
        )
