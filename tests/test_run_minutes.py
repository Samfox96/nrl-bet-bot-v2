"""How many run minutes a private repo would spend (made-up workflows, except the last test)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_minutes  # noqa: E402

WEEKLY = """on:
  schedule:
    - cron: '0 20 * * 3'  # a note
jobs:
  season:
    timeout-minutes: 3
  scrape:
    timeout-minutes: 30
    steps:
      - name: A step
        timeout-minutes: 99
  off-season:
    timeout-minutes: 20
"""
POLLING = """on:
  workflow_dispatch: {}
  schedule:
    - cron: '10 6 * * 2'
jobs:
  season:
    timeout-minutes: 3
  poll:
    timeout-minutes: 10
"""
BY_HAND = "on:\n  workflow_dispatch: {}\njobs:\n  backfill:\n    timeout-minutes: 170\n"
WORKFLOWS = {"weekly-update.yml": WEEKLY, "team-list-polling.yml": POLLING, "backfill-rounds.yml": BY_HAND}


class RunMinutes(unittest.TestCase):
    def test_reads_schedule_and_job_limits_not_step_limits(self):
        self.assertEqual(run_minutes.read_workflow(WEEKLY), (1, {"season": 3, "scrape": 30, "off-season": 20}))

    def test_a_job_with_no_limit_gets_githubs_own(self):
        self.assertEqual(run_minutes.read_workflow("on: push\njobs:\n  a:\n    steps: []\n"), (0, {"a": 360}))

    def test_two_days_in_one_schedule_are_two_starts(self):
        self.assertEqual(run_minutes.read_workflow(WEEKLY.replace("* 3'", "* 3,4'"))[0], 2)

    def test_a_schedule_it_cannot_count_is_refused(self):
        for cron in ("0 * * * *", "*/5 6 * * 2", "0 20 * * 1-5", "0 20 1 * *"):
            with self.subTest(cron), self.assertRaises(ValueError):
                run_minutes.read_workflow(WEEKLY.replace("0 20 * * 3", cron))

    def test_a_week_in_season_counts_a_run_before_every_match(self):
        # weekly: season + scrape (33). polling: once on Tuesday and 9 matches, season + poll (13 each).
        self.assertEqual(run_minutes.week(WORKFLOWS, 9), (2 + 10 * 2, 33 + 10 * 13))

    def test_a_week_off_season_runs_only_the_short_jobs(self):
        self.assertEqual(run_minutes.week(WORKFLOWS, 0), (2 + 1, 23 + 3))

    def test_the_real_workflows_can_be_counted(self):
        real = {p.name: p.read_text(encoding="utf-8") for p in run_minutes.WORKFLOWS.glob("*.yml")}
        for matches in (0, 9):
            least, most = run_minutes.week(real, matches)
            self.assertTrue(0 < least < most)


if __name__ == "__main__":
    unittest.main()
