"""Run the generated agency logic against the same public sandbox as the other modules."""

import unittest

from plan import AGENCY_PROJECTS
from sandbox import Trial


def isolated():
    """Start the economy preset and enable only the agency."""
    s = Trial()
    s.click("light")
    s.click("expand")
    for name in ("build", "lines", "politics"):
        s.click("disable_" + name)
    s.click("enable_agency")
    return s


class AgencyTests(unittest.TestCase):
    def test_full_start_reserves_six_months_and_fills_two_ready_slots(self):
        s = Trial()
        s.click("start")
        s.tick(2)
        self.assertTrue(s.has("agency_on"))
        self.assertEqual((s.workers, s.get("agency_days"), s.civ_days), (5, 0, 0))
        s.days(29, 2)
        self.assertFalse(s.agency)
        s.tick(2)
        self.assertTrue(s.agency)
        self.assertEqual((s.civ_days, s.operatives, s.slot_dates), (150, 0, [61]))
        s.days(29, 2)
        self.assertEqual((s.operatives, len(s.upgrades)), (0, 0))
        s.tick(2)
        self.assertEqual((s.operatives, s.upgrades), (1, {"upgrade_army_department": 1}))
        s.days(120, 2)
        self.assertEqual(list(s.upgrades), [project[0] for project in AGENCY_PROJECTS[:5]])
        self.assertEqual((s.d, s.civ_days, s.workers, s.slot_dates), (181, 900, 0, [61, 211]))
        self.assertEqual(s.operatives, 1)
        s.days(30, 2)
        self.assertEqual(s.operatives, 2)
        s.days(30, 2)
        self.assertEqual((s.workers, s.civ_days, s.operatives), (0, 900, 2))
        self.assertEqual(
            [(day, x) for day, k, x in s.events if k == "operative"], [(61, 1), (211, 2)]
        )
        self.assertGreater(s.get("fcount"), 0)
        self.assertGreater(s.get("orders"), 0)

    def test_legacy_save_and_light_mode_require_opt_in(self):
        old = Trial()
        old.flags.update(fcb_initialized=None, fcb_running=None)
        light = Trial()
        light.click("light")
        for s in (old, light):
            s.days(10, 1)
            self.assertFalse(s.has("agency_on") or s.agency)
            self.assertEqual(s.workers, 0)
            s.click("expand")
            s.click("enable_agency")
            s.days(31, 1)
            self.assertTrue(s.agency)

    def test_dlc_unavailable_or_removed(self):
        s = Trial()
        s.lar = False
        s.click("start")
        s.click("expand")
        self.assertRaises(ValueError, s.click, "enable_agency")
        self.assertRaises(ValueError, s.click, "disable_agency")
        s.days(4, 1)
        self.assertEqual((s.workers, s.civ_days, s.get("days")), (0, 0, 4))
        s = isolated()
        s.tick()
        s.lar = False
        s.tick()
        self.assertFalse(s.has("agency_on"))
        self.assertEqual(s.workers, 0)
        s.lar = True
        s.days(40)
        self.assertFalse(s.agency)

    def test_capacity_guard_and_mid_project_shortfall(self):
        s = isolated()
        s.project_capacity = 9
        s.days(40)
        self.assertEqual((s.get("agency_days"), s.workers, s.civ_days), (0, 0, 0))
        s.project_capacity = 10
        s.days(13)
        self.assertEqual((s.get("agency_days"), s.workers), (12, 5))
        s.project_capacity = 9
        s.days(20)
        self.assertEqual((s.get("agency_days"), s.workers), (12, 0))
        s.project_capacity = 10
        s.days(18)
        self.assertFalse(s.agency)
        s.tick()
        self.assertTrue(s.agency)
        self.assertFalse(s.costs or s.orders or s.lines)

    def test_new_factory_and_other_commitments_during_budget_refresh(self):
        class ExpandingEconomy(Trial):
            def value(self, key):
                if key == "num_of_civilian_factories_available_for_projects" and self.workers:
                    return super().value(key) + 20
                if key == "modifier@civilian_factory_use":
                    return super().value(key) + 3
                return super().value(key)

        s = ExpandingEconomy()
        s.click("start")
        s.days(31)
        self.assertTrue(s.agency)
        self.assertFalse(s.has("agency_error"))
        self.assertEqual((s.workers, s.civ_days), (5, 150))

    def test_release_resume_and_save_round_trip(self):
        for all_modules in (True, False):
            with self.subTest(pause_all=all_modules):
                s = isolated()
                s.days(15)
                s.click("pause" if all_modules else "disable_agency")
                self.assertEqual(s.workers, 0)
                s.days(80)
                self.assertEqual((s.get("agency_days"), s.civ_days), (14, 70))
                s = s.clone_save()
                s.click("resume" if all_modules else "enable_agency")
                s.tick()
                self.assertEqual((s.workers, s.get("agency_days")), (5, 14))
                loaded = s.clone_save()
                for attempt in (s, loaded):
                    attempt.days(16)
                    self.assertTrue(attempt.agency)
                    self.assertEqual(attempt.civ_days, 150)
                self.assertEqual(s.__dict__, loaded.__dict__)

    def test_automatic_stop_returns_workers_and_lease_expires(self):
        for attr in ("ai", "capitulated", "exile", "civil", "subject"):
            s = isolated()
            s.days(4)
            setattr(s, attr, True)
            s.tick()
            self.assertFalse(s.has("running"))
            self.assertEqual(s.workers, 0)
        s = isolated()
        s.tick()
        del s.flags["fcb_running"]  # simulate loss of the daily event
        s.days(3)
        self.assertEqual((s.workers, s.get("agency_days")), (0, 0))

    def test_manual_change_yields_and_discards_stale_time(self):
        s = isolated()
        s.days(30)
        s.agency = True
        s.slot_dates = [s.d + 30]
        s.tick()
        self.assertTrue(s.has("agency_external"))
        self.assertFalse(s.has("agency_on"))
        self.assertEqual((s.workers, s.get("agency_days")), (0, 0))
        s.upgrades["upgrade_army_department"] = 1
        s.click("enable_agency")
        s.days(20)
        self.assertEqual(s.get("agency_work"), 3)
        s.upgrades["upgrade_economy_civilian"] = 1
        s.tick()
        self.assertFalse(s.has("agency_on"))
        self.assertEqual((s.workers, s.get("agency_days"), len(s.upgrades)), (0, 0, 2))
        self.assertNotIn("upgrade_airforce_department", s.upgrades)

    def test_existing_progress_and_manual_hires_count(self):
        s = isolated()
        s.agency = True
        s.upgrades = {"upgrade_passive_defense": 3, "upgrade_form_department": 1}
        s.operatives = 1
        s.slot_dates = [0]
        s.days(31)
        self.assertEqual(s.value("agency_upgrade_number"), 5)
        self.assertEqual((s.workers, s.civ_days, s.operatives), (0, 150, 1))
        s.operatives = 2  # Player takes the second slot before the next daily check.
        s.slot_dates.extend([0, 0])
        s.days(50)
        self.assertEqual(s.operatives, 2)
        self.assertFalse(any(kind == "operative" for _, kind, _ in s.events))

    def test_choose_agents_manually_then_resume(self):
        s = isolated()
        s.click("disable_recruit")
        s.days(212)
        self.assertEqual((s.operatives, s.value("num_free_operative_slots")), (0, 2))
        s.click("enable_recruit")
        s.tick()
        self.assertEqual(s.operatives, 1)
        s.days(29)
        self.assertEqual(s.operatives, 1)
        s.tick()
        self.assertEqual(s.operatives, 2)

    def test_modifiers_change_upgrade_duration_but_not_creation(self):
        s = isolated()
        s.agency_speed = -0.15
        s.days(31)
        self.assertTrue(s.agency)
        self.assertEqual(s.get("agency_duration"), 25.5)
        s.days(25)
        self.assertEqual(s.upgrades, {})
        s.tick()
        self.assertEqual(len(s.upgrades), 1)

    def test_opt_in_full_tree_respects_costs_levels_and_technology(self):
        s = isolated()
        s.click("set_agency_deep")
        s.known.difference_update({"radio", "mechanical_computing"})
        s.project_capacity = 25
        s.days(850)
        self.assertEqual(
            s.upgrades, {name: n for name, _, n, _, tech in AGENCY_PROJECTS if not tech}
        )
        self.assertEqual(s.workers, 0)
        s.known.update({"radio", "mechanical_computing"})
        s.days(240)
        self.assertEqual(s.upgrades, {name: n for name, _, n, _, _ in AGENCY_PROJECTS})
        self.assertEqual((s.value("agency_upgrade_number"), s.workers, s.operatives), (31, 0, 2))
        self.assertEqual(
            s.civ_days, 30 * (5 + sum(cost * n for _, cost, n, _, _ in AGENCY_PROJECTS))
        )
        self.assertFalse(s.costs or s.orders or s.lines or s.has("agency_error"))

    def test_stop_extra_spending(self):
        s = isolated()
        s.days(181)
        s.click("set_agency_deep")
        s.days(5)
        self.assertEqual(s.workers, 5)
        s.click("unset_agency_deep")
        self.assertEqual((s.workers, s.get("agency_work"), s.get("agency_days")), (0, 0, 0))
        s.days(40)
        self.assertEqual((s.value("agency_upgrade_number"), s.operatives), (5, 2))

    def test_failed_reservation_creation_or_upgrade_releases_budget(self):
        for failure, deadline in (
            ("fcb_agency_workers", 1),
            ("create_intelligence_agency", 31),
            ("upgrade_army_department", 61),
        ):
            with self.subTest(failure=failure):
                s = isolated()
                s.fail.add(failure)
                s.days(deadline)
                self.assertTrue(s.has("agency_error") and s.has("running"))
                self.assertFalse(s.has("agency_on"))
                self.assertEqual((s.workers, s.get("agency_days")), (0, 0))
                s.fail.clear()
                s.click("enable_agency")
                s.tick()
                self.assertFalse(s.has("agency_error"))
                self.assertEqual(s.workers, 5)

    def test_failed_recruitment_only_pauses_hiring(self):
        s = isolated()
        s.fail.add("create_operative_leader")
        s.days(61)
        self.assertTrue(s.has("recruit_error") and s.has("off_recruit"))
        self.assertTrue(s.has("agency_on") and s.has("running"))
        self.assertEqual((s.operatives, s.workers), (0, 5))
        s.fail.clear()
        s.click("enable_recruit")
        s.tick()
        self.assertEqual(s.operatives, 1)
        self.assertFalse(s.has("recruit_error"))


if __name__ == "__main__":
    unittest.main()
