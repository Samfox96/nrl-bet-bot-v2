"""
test_season_status.py
=====================
The weekly jobs stay quiet after the Grand Final, but never silently forever.

Run with: python3 -m unittest tests/test_season_status.py
(Standard library only, like the rest of this repo's tests.)
"""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import season_status as ss  # noqa: E402


def master(season, last_round):
    return [(season, r) for r in range(1, last_round + 1) for _ in range(2)]


def matches(season, per_round, last_round):
    rows = []
    for r in range(1, last_round + 1):
        rows += [(season, r)] * per_round.get(r, 8)
    return rows


MID = date(2026, 8, 5)
SUMMER = date(2026, 12, 10)
PRESEASON = date(2027, 2, 10)


class SeasonStatus(unittest.TestCase):
    def test_mid_season_runs_normally(self):
        s = ss.status(master(2026, 20), matches(2026, {}, 20), MID)
        self.assertEqual((s["state"], s["next_round"]), ("in_season", 21))

    def test_a_one_match_round_before_round_27_is_not_a_grand_final(self):
        s = ss.status(master(2026, 10), matches(2026, {10: 1}, 10), MID)
        self.assertEqual(s["state"], "in_season")

    def test_finals_week_with_several_matches_is_still_in_season(self):
        s = ss.status(master(2026, 28), matches(2026, {28: 4}, 28), MID)
        self.assertEqual(s["state"], "in_season")

    def test_grand_final_in_means_off_season(self):
        s = ss.status(master(2026, 31), matches(2026, {28: 4, 29: 2, 30: 2, 31: 1}, 31), SUMMER)
        self.assertEqual((s["state"], s["last_round"]), ("off_season", 31))

    def test_off_season_becomes_overdue_on_1_feb(self):
        m, r = master(2026, 31), matches(2026, {28: 4, 29: 2, 30: 2, 31: 1}, 31)
        self.assertEqual(ss.status(m, r, date(2027, 1, 31))["state"], "off_season")
        self.assertEqual(ss.status(m, r, date(2027, 2, 1))["state"], "off_season_overdue")
        self.assertEqual(ss.status(m, r, PRESEASON)["state"], "off_season_overdue")

    def test_next_round_is_per_season(self):
        both = master(2026, 31) + [(2027, 1)] * 5
        mm = matches(2026, {31: 1}, 31) + [(2027, 1)] * 8
        s = ss.status(both, mm, date(2027, 3, 10))
        self.assertEqual((s["state"], s["season"], s["next_round"]), ("in_season", 2027, 2))

    def test_no_data_runs_normally(self):
        self.assertEqual(ss.status([], [], MID)["state"], "in_season")

    def test_unreadable_files_run_normally(self):
        with tempfile.TemporaryDirectory() as d:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ss.main(["--data-dir", d], today=SUMMER)
        self.assertEqual(code, 0)
        self.assertIn("state=in_season", buf.getvalue())

    def test_command_line_prints_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "nrl_master.csv").write_text("season,round\n" + "\n".join("2026,31" for _ in range(3)) + "\n", encoding="utf-8")
            (Path(d) / "match_data_FINAL_fixed.csv").write_text("season,round\n2026,31\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                ss.main(["--data-dir", d], today=SUMMER)
            out = buf.getvalue()
            nxt = io.StringIO()
            with redirect_stdout(nxt):
                ss.main(["--data-dir", d, "--next-round"], today=SUMMER)
        self.assertIn("state=off_season", out)
        self.assertIn("last_round=31", out)
        # Off-season, the next round is the next season's round 1 (it used to say 32, which doesn't exist).
        self.assertEqual(nxt.getvalue().strip(), "1")


# ---- picking up the next season by itself (19 Dec 2026) ----

from datetime import datetime, timezone  # noqa: E402

FINISHED_2026 = (master(2026, 31), matches(2026, {28: 4, 29: 2, 30: 2, 31: 1}, 31))


def draw_2027(kickoffs=("2027-03-05T09:00:00Z", "2027-03-07T06:00:00Z")):
    entry = {"fixtures": [["Perth Bears", "South Sydney Rabbitohs"], ["Melbourne Storm", "Penrith Panthers"]]}
    if kickoffs:
        entry["kickoffs_utc"] = list(kickoffs)
    return lambda season: {"rounds": {"1": entry}} if season == 2027 else {"rounds": {}}


def at(y, m, d, h=0):
    return datetime(y, m, d, h, tzinfo=timezone.utc)


class NextSeason(unittest.TestCase):
    def test_without_the_new_draw_it_waits_then_goes_red_on_1_feb(self):
        none = lambda season: {"rounds": {}}  # noqa: E731
        self.assertEqual(ss.status(*FINISHED_2026, SUMMER, draws=none)["state"], "off_season")
        s = ss.status(*FINISHED_2026, PRESEASON, draws=none)
        self.assertEqual(s["state"], "off_season_overdue")
        self.assertIn("2027 draw", s["reason"])

    def test_new_draw_in_means_pre_season_and_never_overdue(self):
        s = ss.status(*FINISHED_2026, PRESEASON, draws=draw_2027(), now=at(2027, 2, 10))
        self.assertEqual((s["state"], s["next_season"], s["next_round"]), ("pre_season", 2027, 1))

    def test_round_one_week_starts_the_round_one_jobs(self):
        s = ss.status(*FINISHED_2026, date(2027, 3, 1), draws=draw_2027(), now=at(2027, 3, 1))
        self.assertEqual(s["state"], "season_starting")

    def test_after_round_one_the_weekly_scrape_runs_for_the_new_season(self):
        before = ss.status(*FINISHED_2026, date(2027, 3, 7), draws=draw_2027(), now=at(2027, 3, 7, 8))
        after = ss.status(*FINISHED_2026, date(2027, 3, 7), draws=draw_2027(), now=at(2027, 3, 7, 11))
        self.assertEqual(before["state"], "season_starting")
        self.assertEqual((after["state"], after["next_season"], after["next_round"]), ("in_season", 2027, 1))

    def test_no_kickoff_times_means_round_one_counts_as_played_from_15_march(self):
        draws = draw_2027(kickoffs=None)
        self.assertEqual(ss.status(*FINISHED_2026, date(2027, 3, 1), draws=draws)["state"], "pre_season")
        self.assertEqual(ss.status(*FINISHED_2026, date(2027, 3, 10), draws=draws)["state"], "season_starting")
        self.assertEqual(ss.status(*FINISHED_2026, date(2027, 3, 15), draws=draws)["state"], "in_season")

    def test_command_line_reads_the_draw_file_and_prints_the_next_season(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "nrl_master.csv").write_text("season,round\n2026,31\n", encoding="utf-8")
            (Path(d) / "match_data_FINAL_fixed.csv").write_text("season,round\n2026,31\n", encoding="utf-8")
            (Path(d) / "season_draw_2027.json").write_text(
                '{"rounds": {"1": {"fixtures": [["A", "B"]], "kickoffs_utc": ["2027-03-05T09:00:00Z"]}}}', encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                ss.main(["--data-dir", d], today=PRESEASON)
            season = io.StringIO()
            with redirect_stdout(season):
                ss.main(["--data-dir", d, "--next-season"], today=PRESEASON)
        self.assertIn("state=pre_season", buf.getvalue())
        self.assertIn("next_season=2027", buf.getvalue())
        self.assertEqual(season.getvalue().strip(), "2027")


if __name__ == "__main__":
    unittest.main()
