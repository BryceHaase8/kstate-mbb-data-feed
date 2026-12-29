import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from skill_refresh_gate import verified_idle


class HolidayGateTests(unittest.TestCase):
    def setUp(self):
        self.day = dt.date(2026, 12, 27)
        self.roster = {"rosterSeason": 2027, "teams": {str(i): str(i) for i in range(1, 366)}}
        self.ledger = {
            "season": 2027, "latestScannedDate": "2026-12-29", "routineLookbackDays": 21,
            "completedByDate": {}, "unresolvedByDate": {}, "sourceErrors": [],
            "sourceDisappearedDates": [], "duplicateSourceGameIds": [],
        }

    def event(self, gid, a, b, done=True):
        return {"id": gid, "season": {"year": 2027, "type": 2},
                "status": {"type": {"completed": done}},
                "competitions": [{"competitors": [{"team": {"id": a}, "score": "80"},
                                                  {"team": {"id": b}, "score": "60"}]}]}

    def check(self, events):
        return verified_idle(self.day, self.roster, self.ledger, {"events": events})

    def test_empty_verified_day(self):
        self.assertTrue(self.check([]))

    def test_non_di_only(self):
        self.ledger["completedByDate"]["2026-12-27"] = {"900": [60, 80]}
        self.assertTrue(self.check([self.event("900", "1", "999")]))

    def test_di_game_must_calculate(self):
        self.ledger["completedByDate"]["2026-12-27"] = {"900": [60, 80]}
        self.assertFalse(self.check([self.event("900", "1", "2")]))

    def test_missing_final_never_holds(self):
        self.ledger["completedByDate"]["2026-12-27"] = {"900": [60, 80]}
        with self.assertRaises(ValueError):
            self.check([])

    def test_new_final_never_holds(self):
        with self.assertRaises(ValueError):
            self.check([self.event("900", "1", "2")])

    def test_unresolved_never_holds(self):
        self.ledger["unresolvedByDate"]["2026-12-27"] = ["900"]
        with self.assertRaises(ValueError):
            self.check([])

    def test_bad_source_never_holds(self):
        self.ledger["sourceErrors"] = [{"date": "2026-12-27"}]
        with self.assertRaises(ValueError):
            self.check([])

    def test_missing_team_universe_never_holds(self):
        self.roster["teams"].pop("1")
        with self.assertRaises(ValueError):
            self.check([])

    def test_unfinished_game_not_a_final(self):
        self.assertTrue(self.check([self.event("900", "1", "2", False)]))


if __name__ == "__main__":
    unittest.main()
