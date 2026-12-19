"""
test_season_review.py
=====================
The season review's maths (ladder, streaks) and its Telegram summary limit.

Run with: python3 -m unittest tests/test_season_review.py
"""

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import season_review as sr  # noqa: E402


def match(rnd, home, hs, away, as_):
    return {"round": rnd, "home": home, "away": away, "hs": hs, "as": as_, "venue": "", "crowd": None, "date": ""}


class Maths(unittest.TestCase):
    def test_ladder_gives_two_points_a_win_one_a_draw_two_a_bye(self):
        ms = [match(1, "A", 20, "B", 10), match(2, "A", 12, "C", 12), match(3, "B", 30, "C", 0)]
        lad = sr.ladder(ms, ["A", "B", "C"], last_regular=3, byes_by_round={1: ["C"], 2: ["B"], 3: ["A"]})
        pts = {r["team"]: (r["pts"], r["w"], r["d"], r["l"], r["diff"]) for r in lad}
        self.assertEqual(pts["A"], (2 + 1 + 2, 1, 1, 0, 10))
        self.assertEqual(pts["B"], (2 + 2, 1, 0, 1, 20))
        self.assertEqual(pts["C"], (1 + 2, 0, 1, 1, -30))
        self.assertEqual([r["team"] for r in lad], ["A", "B", "C"])

    def test_finals_are_not_in_the_ladder(self):
        ms = [match(1, "A", 20, "B", 10), match(28, "B", 50, "A", 0)]
        lad = {r["team"]: r for r in sr.ladder(ms, ["A", "B"], last_regular=27, byes_by_round={})}
        self.assertEqual(lad["B"]["pa"], 20)

    def test_streaks_include_finals(self):
        ms = [match(r, "A", 10, "B", 0) for r in (1, 2, 28)] + [match(3, "B", 10, "A", 0)]
        ms.sort(key=lambda m: m["round"])
        st = sr.streaks(ms, ["A", "B"])
        self.assertEqual(st["A"]["W"][0], 2)
        self.assertEqual(st["B"]["L"][0], 2)

    def test_ordinals(self):
        self.assertEqual([sr.ordinal(n) for n in (1, 2, 3, 4, 11, 12, 13, 21)],
                         ["1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st"])


class RealSeason(unittest.TestCase):
    def test_2026_review_builds_and_the_summary_fits_telegram(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(sr.main(["--season", "2026", "--out-dir", d]), 0)
            summary = (Path(d) / "2026-season-summary.txt").read_text(encoding="utf-8")
            review = (Path(d) / "2026-season.md").read_text(encoding="utf-8")
        self.assertLess(len(summary), sr.SUMMARY_LIMIT)
        self.assertIn("Ladder after round 27", review)
        self.assertIn("eight teams in finals week 1 are the top eight", review)


if __name__ == "__main__":
    unittest.main()
