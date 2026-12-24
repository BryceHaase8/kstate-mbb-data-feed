import datetime as dt
import unittest
import schedule_guard as guard

class TestScheduleGuard(unittest.TestCase):
    now = dt.datetime.fromisoformat("2026-12-24T16:37:00+00:00")
    def run_record(self, **kwargs):
        return dict(id=11, head_branch="main", status="completed", conclusion="success",
                    created_at="2026-12-24T14:23:00Z") | kwargs
    def test_completed_primary_skips_backup(self):
        self.assertEqual(guard.completed_today([self.run_record()], lambda _: [
            {"name":guard.MARKER,"conclusion":"success"}], self.now, 12),11)
    def test_missed_or_failed_primary_retries(self):
        for runs in ([], [self.run_record(conclusion="failure")],
                     [self.run_record(status="in_progress")]):
            self.assertIsNone(guard.completed_today(runs, lambda _: [], self.now, 12))
    def test_deferred_or_skipped_does_not_count(self):
        for status in ("skipped","failure",None):
            self.assertIsNone(guard.completed_today([self.run_record()], lambda _: [
                {"name":guard.MARKER,"conclusion":status}], self.now,12))
    def test_previous_day_and_branch_and_current_run_ignored(self):
        records=[self.run_record(created_at="2026-12-24T05:59:59Z"),
                 self.run_record(head_branch="test"),
                 self.run_record(id=12)]
        self.assertIsNone(guard.completed_today(records,lambda _: [
            {"name":guard.MARKER,"conclusion":"success"}],self.now,12))
    def test_midnight_central_and_daylight_saving(self):
        self.assertEqual(str(guard.local_day(dt.datetime.fromisoformat("2026-12-24T06:00:00+00:00"))),"2026-12-24")
        self.assertEqual(str(guard.local_day(dt.datetime.fromisoformat("2026-07-01T05:00:00+00:00"))),"2026-07-01")

if __name__=="__main__":unittest.main()
