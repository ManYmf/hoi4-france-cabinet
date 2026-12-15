"""Regression checks for daily effects, module switches and simulated save boundaries."""

import unittest

from plan import (
    ADVISORS,
    FAST,
    FOCI,
    LATER_PRODUCTION,
    LAWS,
    PRODUCTION,
    RESEARCH,
    ROUTE,
)
from sandbox import Trial, campaign, ordinal, pretty


class RuntimeChecks(unittest.TestCase):
    def test_dormant_and_safety_interlocks(self):
        s = Trial()
        s.days(2, 150)
        self.assertEqual((s.vars, s.orders, s.lines, s.costs), ({}, [], [], []))
        for attr, new in dict(
            ai=True,
            capitulated=True,
            exile=True,
            subject=True,
            civil=True,
            tree="different",
            tag="VIC",
            gov="communism",
        ).items():
            t = Trial()
            setattr(t, attr, new)
            with self.assertRaises(ValueError):
                t.click("start")
            t = Trial()
            t.click("start")
            setattr(t, attr, new)
            t.tick(200)
            self.assertFalse(t.has("running"))
            self.assertEqual((t.get("heartbeat"), t.costs, t.lines, t.orders), (0, [], [], []))

    def test_pause_save_resume(self):
        s = Trial()
        s.click("start")
        s.days(15, 2)
        s.click("pause")
        state = (s.vars.copy(), list(s.lines), list(s.orders), list(s.costs))
        s.days(190, 2)
        s = s.clone_save()
        self.assertEqual((s.vars, s.lines, s.orders, s.costs), state)
        self.assertEqual(s.mil, 11)  # the game kept constructing committed orders
        s.click("resume")
        s.tick()
        self.assertEqual(s.get("heartbeat"), 16)
        self.assertEqual(len(s.lines), 1)
        self.assertEqual(s.get("days"), 16)
        self.assertEqual(s.get("demand"), 11)
        self.assertRaises(ValueError, s.click, "start")

    def test_reload_identical(self):
        # 36 starting PP + 114 net daily PP hits the 150-point hire on the final tick.
        origin = Trial()
        origin.pp = 36
        origin.click("start")
        origin.days(69, 2)
        loaded = origin.clone_save()
        self.assertEqual(loaded.tmp, {})
        for s in (origin, loaded):
            s.days(45, 2)
        self.assertEqual(loaded.__dict__, origin.__dict__)
        self.assertEqual(loaded.get("fcount"), 1)
        self.assertEqual(loaded.get("rcount"), 1)
        self.assertEqual(loaded.get("lines"), 1)
        self.assertEqual(loaded.get("paid"), 150)
        self.assertEqual(loaded.pp, 0)

    def test_modules_disabled_and_light_mode(self):
        s = Trial()
        s.click("light")
        s.days(10, 1)
        self.assertEqual(
            [s.get(k) for k in ("work", "labs", "days", "spent_days", "t1", "rcount")], [0] * 6
        )
        self.assertEqual((len(s.lines), len(s.orders)), (1, 3))
        s.click("expand")
        for x in ["build", "politics", "lines"]:
            s.click("disable_" + x)
        s.pp = 500
        s.mil = 60
        s.queue.clear()
        s.days(8)
        self.assertEqual((s.costs, len(s.lines), len(s.orders)), ([], 1, 3))
        for x in ["science", "focus", "lines"]:
            s.click("enable_" + x)
        s.tick()
        self.assertEqual((s.get("labs"), s.get("days"), len(s.lines)), (3, 1, 1))
        s.click("disable_science")
        self.assertEqual((s.get("labs"), s.get("task1")), (0, 0))

    def test_focus_manual_and_no_pp(self):
        s = Trial()
        s.click("start")
        s.tick()
        self.assertEqual((s.get("current_status"), s.get("days")), (2, 0))
        s.focus = FOCI["V"]
        s.tick(1)
        self.assertEqual((s.get("current_status"), s.pp, s.get("days")), (4, 1, 0))
        s.focus = None
        s.days(69, 1)
        self.assertEqual((s.get("fcount"), s.get("days"), s.pp), (0, 69, 1))
        s.tick()
        self.assertEqual((s.get("fcount"), s.get("days"), s.pp), (1, 0, 0))
        s.done.add(FOCI["L"])
        s.tick(1)
        self.assertEqual(s.get("work"), ROUTE.index("F") + 1)
        s.done.add("FRA_aggressive_focus")
        s.tick(1)
        self.assertEqual(s.get("days"), 1)

    def test_disallowed_alliance_and_rearmament_gate(self):
        s = Trial()
        s.click("start")
        s.click("expand")
        s.pp = 250
        s.done.update(FOCI[k] for k in "PLFBGNSACHD")
        s.ws = 0.12
        s.module("focus")
        self.assertEqual(s.get("work"), ROUTE.index("U") + 1)
        s.click("set_no_uk")
        s.module("focus")
        self.assertEqual((s.get("work"), s.get("days")), (ROUTE.index("V") + 1, 1))
        s.done.add(FOCI["V"])
        s.ws = 0.121
        s.module("focus")
        self.assertEqual(s.get("work"), ROUTE.index("R") + 1)

    def test_rhineland_event_deficit(self):
        s = Trial()
        s.click("start")
        s.days(82, 1.1968)
        self.assertEqual((s.get("fcount"), s.get("days")), (1, 12))
        s.pp -= 150
        opening = s.pp
        self.assertLess(opening, 0)
        s.days(58, 1.1568)
        self.assertEqual((s.get("fcount"), s.get("days"), s.get("spent_days")), (2, 0, 140))
        self.assertAlmostEqual(s.pp - opening, 0.1568 * 58, places=4)
        self.assertEqual((s.get("paid"), s.get("current_status")), (0, 5))
        s.tick(0.8)
        self.assertEqual((s.get("days"), s.get("spent_days"), s.get("current_status")), (0, 140, 2))
        s.days(70, 1.1568)
        self.assertIn(FOCI["F"], s.done)
        self.assertEqual((s.get("spent_days"), s.get("paid")), (210, 0))
        self.assertGreater(s.pp, 0)

    def test_manual_research_budgets_and_exclusion(self):
        s = Trial()
        s.click("start")
        s.labs = {"basic_machine_tools", "construction1", "electronic_mechanical_engineering"}
        s.tick()
        self.assertEqual((s.get("labs"), s.get("manual_labs"), s.get("t1")), (0, 3, 0))
        s.labs = {"basic_machine_tools"}
        s.tick()
        self.assertEqual(
            (s.get("manual_labs"), s.get("labs"), s.get("t1"), s.get("t2")), (1, 2, 0, 1.05)
        )
        s.labs = set()
        s.known.add("dispersed_industry")
        s.known.update(RESEARCH[:3])
        s.tick()
        tasks = {RESEARCH[int(s.get("task" + str(i))) - 1] for i in range(1, 4)}
        self.assertNotIn("concentrated_industry", tasks)
        self.assertNotIn("improved_machine_tools", tasks)
        self.assertEqual(s.get("t1"), 0)
        self.assertEqual(s.get("t2"), 1.05)

    def test_tech_timing_and_cap(self):
        s = Trial()
        s.click("start")
        s.slots = 1
        s.speed = 0
        for _ in range(164):
            s.module("research")
        self.assertEqual((s.get("t1"), s.get("rcount")), (164, 0))
        s.module("research")
        self.assertEqual((s.get("t1"), s.get("t2"), s.get("rcount")), (0, 0, 1))
        self.assertIn("basic_machine_tools", s.known)
        s.module("research")
        self.assertEqual((s.get("t2"), s.get("labs")), (1, 1))

    def test_policy_spend_once_with_or_without_engine_charge(self):
        for native in (False, True):
            s = Trial()
            s.click("light")
            s.native_pp = native
            s.pp = 150
            s.module("politics")
            self.assertEqual((s.pp, s.get("paid"), s.hired), (0, 150, {ADVISORS[0]}))
            s.pp = 150
            s.ws = 0.26
            s.module("politics")
            self.assertIn(LAWS[2], s.ideas)
            self.assertEqual((s.pp, s.get("paid")), (0, 300))
            s.pp = 75
            s.ws = 0.55
            s.war = True
            s.ideas.add("FRA_dirigisme")
            s.module("politics")
            self.assertIn(LAWS[3], s.ideas)
            self.assertEqual((s.pp, s.get("paid")), (0, 375))
            s.pp = 50
            s.d = ordinal("1938.1.2")
            s.ideas.add("FRA_matignon_agreements")
            s.module("politics")
            self.assertEqual((s.pp, s.get("paid")), (0, 425))
            self.assertNotIn("FRA_matignon_agreements", s.ideas)
            self.assertEqual([c for _, c in s.costs], [150, 150, 75, 50])

    def test_policy_reserve_and_safeguards(self):
        s = Trial()
        s.click("light")
        s.click("expand")
        s.click("set_reserve")
        s.pp = 299
        s.module("politics")
        self.assertEqual(s.pp, 299)
        s.pp = 300
        s.module("politics")
        self.assertEqual(s.pp, 150)
        s.pp = 200
        s.d = ordinal("1938.1.1")
        s.ideas.add("FRA_matignon_agreements")
        s.module("politics")
        self.assertEqual(s.pp, 200)
        s.d += 1
        s.communism = 0.251
        s.module("politics")
        self.assertEqual(s.pp, 200)
        s.communism = 0.25
        s.module("politics")
        self.assertEqual(s.pp, 150)
        s.click("unset_reserve")
        s.pp = 500
        s.hired.update({"user_1", "user_2"})
        s.done.add(FOCI["P"])
        s.module("politics")
        self.assertEqual((s.pp, len(s.hired)), (500, 3))

    def test_five_aviation_decisions_no_repeats(self):
        s = Trial()
        s.click("light")
        s.pp = 1000
        s.done.add(FOCI["A"])
        s.hired.update({"user_1", "user_2", "user_3"})
        s.days(6)
        self.assertEqual((s.pp, s.get("flight"), len(s.active)), (750, 5, 5))
        s = s.clone_save()
        s.days(120)
        self.assertEqual((s.pp, s.get("flight"), len(s.active)), (750, 5, 0))

    def test_no_line_spam_or_duplicate_orders(self):
        s = Trial()
        s.click("light")
        s.control.remove(15)
        s.days(10)
        self.assertEqual(len(s.queue), 3)
        self.assertNotIn(15, s.queue)
        self.assertTrue(all(s.regions[i][0] >= 4 for i in s.queue))
        self.assertEqual((len(s.lines), s.get("batch"), s.get("demand")), (1, 1, 8))
        s.mil = 100
        s.available = 0
        s.days(5)
        self.assertEqual(len(s.lines), 1)
        s.available = 1
        s.mil = 80
        s.days(80)
        self.assertEqual([count for d, t, count in s.lines], [v for t, v in PRODUCTION])
        self.assertEqual(s.get("demand"), 80)
        self.assertEqual(s.get("orders"), 3)
        s.mil = 4
        s.days(5)
        self.assertEqual(len(s.lines), 20)

    def test_follow_up_production_only_fills_new_capacity(self):
        s = Trial()
        s.click("light")
        s.click("expand")
        s.click("disable_build")
        s.mil = 105
        s.available = 99
        s.days(100)
        self.assertEqual((len(s.lines), s.get("lines"), s.get("demand")), (27, 27, 110))
        self.assertEqual([v for _, _, v in s.lines[20:26]], [n for _, n in LATER_PRODUCTION])
        self.assertTrue(all(b[0] - a[0] >= 3 for a, b in zip(s.lines, s.lines[1:])))
        s = s.clone_save()
        s.days(15)
        self.assertEqual(len(s.lines), 27)
        s.mil = 112
        s.available = 0
        s.days(5)
        self.assertEqual(len(s.lines), 27)
        s.available = 2
        s.days(10)
        self.assertEqual((len(s.lines), s.get("demand")), (28, 113))
        s.mil = 60
        s.days(20)
        self.assertEqual(len(s.lines), 28)
        s.click("disable_lines")
        s.mil = 180
        s.days(5)
        s.click("enable_lines")
        s.days(4)
        self.assertEqual((len(s.lines), s.get("demand")), (28, 180))

    def test_failed_native_effect_stops_its_module(self):
        s = Trial()
        s.click("start")
        s.pp = 200
        s.fail = {ADVISORS[0], FOCI["P"], RESEARCH[0]}
        s.vars.update(fcb_work=1, fcb_days=69, fcb_t1=164)
        s.tick()
        self.assertTrue(s.has("running"))
        for key in (
            "off_politics",
            "off_focus",
            "off_science",
            "policy_error",
            "focus_error",
            "science_error",
        ):
            self.assertTrue(s.has(key), key)
        self.assertEqual((s.pp, s.get("paid"), s.get("rcount"), s.get("fcount")), (199, 0, 0, 0))
        s.days(4)
        self.assertEqual(s.pp, 199)
        self.assertGreater(s.get("orders"), 0)

    def test_full_campaign_variants(self):
        for fast, expected, reform in [(False, ROUTE, "1940-01-11"), (True, FAST, "1939-08-24")]:
            s = campaign(fast, 731)
            foci = {token: pretty(d) for d, kind, token in s.events if kind == "focus"}
            self.assertEqual("".join(foci), expected)
            self.assertEqual(foci["O"], reform)
            self.assertEqual(
                (s.get("fcount"), s.get("paid"), s.get("flight"), s.get("spent_days")),
                (26, 1200, 5, 1820),
            )
            self.assertEqual(len(s.hired), 3)
            self.assertEqual(s.get("lines"), len(s.lines))
            self.assertGreater(s.get("rcount"), 20)
            s.days(3, 1)
            self.assertEqual((s.get("current_status"), s.get("spent_days")), (3, 1820))


if __name__ == "__main__":
    unittest.main(verbosity=2)
