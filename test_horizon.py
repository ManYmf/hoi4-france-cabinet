"""Stress the shipped scheduler for nine game years under favorable inputs.

Focus parents, exclusions, dated openings, wartime order, payments and completed
projects are real release instructions. Supply hypothetical wars and sufficient
resources. Assume all additional vanilla "available" predicates true and no
native bypasses. This is a clock and branch test, not a forecast of AI behavior.
"""

import unittest

from campaigns import PROGRAMS, TREES
from sandbox import ordinal, pretty
from test_historical import JOBS, TESTS, WorldTrial

SHOCKS = {
    "USA": {"1941.12.7": {"JAP"}, "1941.12.11": {"JAP", "GER", "ITA"}},
    "SOV": {"1939.11.30": {"FIN"}, "1940.3.13": set(), "1941.6.22": {"GER"}},
    "CHI": {"1937.7.7": {"JAP"}},
    "PRC": {"1937.7.7": {"JAP"}},
    "JAP": {"1937.7.7": {"CHI", "PRC"}, "1941.12.7": {"CHI", "PRC", "USA", "ENG"}},
    "ENG": {"1939.9.3": {"GER"}, "1940.6.10": {"GER", "ITA"}, "1941.12.8": {"GER", "ITA", "JAP"}},
}
END = ordinal("1945.1.1")


class Horizon(WorldTrial):
    def __init__(self, tag):
        super().__init__(tag)
        self.direct = "hcb_" + self.key + "_"
        self.pp = 0
        self.alone("focus")
        self.flags.pop("fcb_off_foreign")
        self.starts = []
        self.sizes = {
            int(n.val.get("fcb_work")): int(row.val.get("fcb_span"))
            for branch in JOBS[self.direct + "select"]
            if branch.key in ("if", "else_if")
            for body in branch.val
            if body.key in ("if", "else_if")
            for n, row in zip(body.val, body.val[1:])
            if n.key == row.key == "set_variable" and n.val.get("fcb_work")
        }

    def check(self, node, scope):
        k, op, v = node
        if k == self.direct + "manual":
            assert self.focus is None
            return v == "no"
        if k.startswith(self.direct):
            if k.endswith("_skip"):
                return v == "no"
            if k.endswith("_path") or k.endswith("_ready"):
                # The _path trigger is always required. The extra vanilla
                # conditions on _ready are the favorable inputs of this test.
                path = k.removesuffix("_ready").removesuffix("_path") + "_path"
                return self.condition(TESTS[path], scope) == (v == "yes")
        if k == "if":
            assert (
                v.get("limit").get("has_game_rule").get("rule")
                == "obsolete_focus_branches_visibility"
            )
            return True  # visibility rule left at SHOW
        if k == "has_manpower":
            assert op == "<"
            return False
        return super().check(node, scope)

    def tick(self, pp=1):
        super().tick(pp)
        if self.get("days") == 1:
            self.starts.append((self.d, int(self.get("work")), int(self.get("span"))))


def exercise(tag):
    world = Horizon(tag)
    # tick() increments the day before applying the daily effects. Start at
    # day -1 so the first billed date is Jan 1, 1936 and the last is Dec 31, 1944.
    world.d = -1
    shocks = {ordinal(date): values for date, values in SHOCKS[tag].items()}
    for day in range(END):
        if tag == "JAP" and day == ordinal("1936.2.26"):
            world.done.add("JAP_sea_purge_the_kodoha_faction")
        if day in shocks:
            world.enemies = shocks[day].copy()
            world.war = bool(world.enemies)
        world.tick()
    return world


class NineYearClock(unittest.TestCase):
    def test_paid_work_through_1944(self):
        for tag in TREES:
            with self.subTest(tag=tag):
                world = exercise(tag)
                self.assertEqual(END, 3285)
                self.assertEqual(world.d, ordinal("1944.12.31"))
                self.assertEqual(world.starts[0][0], ordinal("1936.1.1"))
                self.assertEqual(world.get("heartbeat"), END)
                self.assertTrue(world.has("running"))
                self.assertFalse(world.has("focus_error"))
                self.assertEqual(world.get("spent_days"), END)
                self.assertEqual(world.pp, 0)
                self.assertEqual(len(world.sizes), len(PROGRAMS[tag].priorities.split()))
                completed = world.events
                self.assertEqual(world.get("fcount"), len(completed))
                self.assertEqual(len({v for _, _, v in completed}), len(completed))
                self.assertGreaterEqual(completed[-1][0], ordinal("1944.10.1"))
                for day, i, span in world.starts:
                    self.assertEqual(world.sizes[i], span)
                for (start, i, span), (end, kind, name) in zip(world.starts, completed):
                    self.assertEqual(end - start + 1, span)
                    self.assertEqual(kind, "focus")
                    self.assertEqual(
                        name.removeprefix(tag + "_"), PROGRAMS[tag].priorities.split()[i - 1]
                    )
                self.assertEqual(
                    sum(s for _, _, s in world.starts[: len(completed)]) + world.get("days"), END
                )

    def test_date_floors_control_the_first_eligible_day(self):
        for tag, key, date in [
            ("USA", "manhattan_project", "1942.6.1"),
            ("SOV", "secure_leningrad", "1939.9.6"),
            ("CHI", "invite_the_flying_tigers", "1941.1.1"),
            ("CHI", "democracy", "1939.1.1"),
            ("PRC", "peoples_volunteer_army", "1943.1.1"),
            ("PRC", "maoism", "1944.1.1"),
            ("JAP", "reinforce_the_beijing_garrison", "1937.4.15"),
            ("JAP", "expand_navy_technical_department", "1941.4.1"),
            ("JAP", "sea_pressure_siam", "1941.8.7"),
            ("ENG", "steady_as_she_goes", "1936.12.11"),
        ]:
            with self.subTest(tag=tag, key=key):
                world = WorldTrial(tag).alone("focus")
                world.flags.pop("fcb_off_foreign")
                i = PROGRAMS[tag].priorities.split().index(key) + 1
                world.ready = {i}
                world.d = ordinal(date) - 2
                world.tick(1)
                self.assertEqual(world.get("work"), 0)
                world.tick(1)
                self.assertEqual((world.get("work"), world.get("days")), (i, 1))


if __name__ == "__main__":
    for tag in TREES:
        sim = exercise(tag)
        print(tag, "Hypothetical schedule with favorable conditions")
        for day, _, key in sim.events:
            print(pretty(day), key)
        print(tag, "paid days", sim.get("spent_days"), "completed", sim.get("fcount"))
