"""
test_check_round_not_repeated.py
=================================
The predictions job must not quietly redo a round from an earlier week
(the "retries one round forever" failure behind the Round 20 stall).

Run with: python3 -m unittest tests/test_check_round_not_repeated.py
(Standard library only, like the rest of this repo's tests.)
"""

import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_round_not_repeated as check  # noqa: E402

NOW = datetime(2026, 10, 22, 1, 0, tzinfo=timezone.utc)


class CheckRoundNotRepeated(unittest.TestCase):
    def run_check(self, archived_at=None, rnd=21, season=2026, write=True, raw=None, now=NOW, draw=None):
        with tempfile.TemporaryDirectory() as d:
            if write:
                text = raw if raw is not None else json.dumps({"season": season, "round": rnd, "archived_at": archived_at})
                (Path(d) / f"{season}_round_{rnd}.json").write_text(text, encoding="utf-8")
            if draw is not None:
                (Path(d) / f"season_draw_{season}.json").write_text(draw, encoding="utf-8")
            return check.main(["--round", str(rnd), "--season", str(season), "--history-dir", d, "--data-dir", d], now=now)

    def test_a_new_round_goes_ahead(self):
        self.assertEqual(self.run_check(write=False), 0)

    def test_a_same_week_refresh_goes_ahead(self):
        self.assertEqual(self.run_check((NOW - timedelta(days=2)).isoformat()), 0)

    def test_the_same_round_a_week_later_is_stopped(self):
        # The exact stall: round 21 predicted on 15 Oct, and the job comes back to it on 22 Oct.
        self.assertEqual(self.run_check((NOW - timedelta(days=7)).isoformat()), 1)

    def test_a_z_suffixed_time_is_understood(self):
        self.assertEqual(self.run_check("2026-10-15T01:04:51Z"), 1)

    def test_an_unreadable_archive_never_blocks(self):
        self.assertEqual(self.run_check(raw="not json"), 0)
        self.assertEqual(self.run_check(raw=json.dumps({"season": 2026})), 0)

    # Round 1 of 2027 runs 28 Feb to 7 Mar, so the Wednesday run picks it twice, a week apart.
    FIRST_RUN = "2027-02-24T23:10:00Z"
    LONG_ROUND = json.dumps({"season": 2027, "rounds": {"1": {
        "fixtures": [["Parramatta Eels", "Gold Coast Titans"], ["Canberra Raiders", "South Sydney Rabbitohs"]],
        "kickoffs_utc": ["2027-02-28T02:15:00Z", "2027-03-07T07:15:00Z"]}}})

    def long_round(self, day, draw=LONG_ROUND):
        return self.run_check(self.FIRST_RUN, rnd=1, season=2027, draw=draw,
                              now=datetime(2027, 3, day, 23, 10, tzinfo=timezone.utc))

    def test_a_round_longer_than_a_week_is_not_a_stall(self):
        self.assertEqual(self.long_round(3), 0)

    def test_the_same_round_after_its_last_game_is_still_stopped(self):
        self.assertEqual(self.long_round(10), 1)

    def test_a_draw_that_cannot_help_leaves_the_check_as_it_was(self):
        for draw in ("not json", "[]", json.dumps({"rounds": {"1": {"fixtures": [], "kickoffs_utc": [None, "soon"]}}})):
            self.assertEqual(self.long_round(3, draw), 1, draw)


if __name__ == "__main__":
    unittest.main()
