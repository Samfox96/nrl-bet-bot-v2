"""
test_season_draw.py
===================
Which teams should play a round, for any season (19 Dec 2026).

2027 has 18 teams (the Perth Bears join) and no hand-made bye list, so the
checks must come from that season's draw; 2026 keeps its hand-made list; the
finals are checked by count. Also runs the real 2026 data through the new
checks to prove nothing that passed before fails now.

Run with: python3 -m unittest tests/test_season_draw.py
(Standard library only, like the rest of this repo's tests; no network.)
"""

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import season_draw as sd  # noqa: E402
import validate_round  # noqa: E402
import merge_match_results_backfill as mmrb  # noqa: E402

TEAMS_2027 = [
    "Brisbane Broncos", "Canberra Raiders", "Canterbury-Bankstown Bulldogs",
    "Cronulla-Sutherland Sharks", "Dolphins", "Gold Coast Titans",
    "Manly-Warringah Sea Eagles", "Melbourne Storm", "Newcastle Knights",
    "North Queensland Cowboys", "New Zealand Warriors", "Parramatta Eels",
    "Penrith Panthers", "South Sydney Rabbitohs", "St George Illawarra Dragons",
    "Sydney Roosters", "Wests Tigers", "Perth Bears",
]


def pairs(teams):
    return [[teams[i], teams[i + 1]] for i in range(0, len(teams) - 1, 2)]


def write_draw(data_dir, season, rounds, **extra):
    draw = sd.empty_draw(season)
    draw.update(extra)
    draw["rounds"] = {str(r): {"fixtures": f} for r, f in rounds.items()}
    sd.save_draw(draw, season, data_dir)
    return draw


def write_player_csv(tmp, teams, rnd, season):
    path = Path(tmp) / f"round_{rnd}.csv"
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["player_name", "team", "round", "season"])
        w.writeheader()
        for t in teams:
            for i in range(15):
                w.writerow({"player_name": f"{t} {i}", "team": t, "round": rnd, "season": season})
    return path


class DrawFile(unittest.TestCase):
    def test_one_file_per_season_and_a_missing_one_is_empty(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(sd.draw_path(2027, d).name, "season_draw_2027.json")
            self.assertEqual(sd.load_draw(2027, d)["rounds"], {})
            write_draw(d, 2027, {1: pairs(TEAMS_2027)})
            self.assertEqual(sd.draw_seasons(d), [2027])
            self.assertEqual(len(sd.round_fixtures(sd.load_draw(2027, d), 1)), 9)

    def test_byes_come_from_the_draw_when_there_is_no_hand_made_list(self):
        draw = {"rounds": {"1": {"fixtures": pairs(TEAMS_2027)},
                           "2": {"fixtures": pairs(TEAMS_2027[2:])}}}
        self.assertEqual(sd.byes_from_draw(draw, 1), [])
        self.assertEqual(sd.byes_from_draw(draw, 2), sorted(TEAMS_2027[:2]))
        self.assertIsNone(sd.byes_from_draw(draw, 3))

    def test_real_2026_draw_agrees_with_the_hand_made_bye_list(self):
        draw = sd.load_draw(2026)
        byes, teams = sd.load_bye_schedule(2026)
        self.assertEqual(len(teams), 17)
        self.assertTrue(draw["rounds"])
        for key in draw["rounds"]:
            self.assertEqual(sd.byes_from_draw(draw, int(key)), sorted(byes[int(key)]), f"round {key}")

    def test_missing_rounds_stop_at_the_grand_final(self):
        draw = {"rounds": {"28": {"fixtures": [["A", "B"]]}}}
        self.assertEqual(sd.missing_rounds(draw, 28, 33), [29, 30, 31])
        self.assertEqual(sd.missing_rounds({"rounds": {}, "last_regular_round": 26}, 29, 33), [29, 30])


class ExpectedRound(unittest.TestCase):
    def test_2027_round_comes_from_its_draw_with_18_teams(self):
        with tempfile.TemporaryDirectory() as d:
            write_draw(d, 2027, {1: pairs(TEAMS_2027)})
            e = sd.expected_round(2027, 1, data_dir=d)
        self.assertEqual(e["teams"], set(TEAMS_2027))
        self.assertEqual(e["match_count"], 9)
        self.assertIn("2027 draw", e["source"])

    def test_2026_regular_round_without_draw_uses_the_hand_made_bye_list(self):
        with tempfile.TemporaryDirectory() as d:
            e = sd.expected_round(2026, 1, data_dir=d)
        self.assertNotIn("Wests Tigers", e["teams"])
        self.assertEqual((e["team_count"], e["match_count"]), (16, 8))

    def test_season_without_draw_or_bye_list_has_no_rule(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(sd.expected_round(2027, 5, data_dir=d))

    def test_finals_are_checked_by_count_after_the_last_regular_round(self):
        with tempfile.TemporaryDirectory() as d:
            counts = [sd.expected_round(2027, r, data_dir=d)["team_count"] for r in (28, 29, 30, 31)]
            self.assertEqual(counts, [8, 4, 4, 2])
            self.assertIsNone(sd.expected_round(2027, 32, data_dir=d))
            write_draw(d, 2028, {}, last_regular_round=26)
            self.assertEqual(sd.expected_round(2028, 27, data_dir=d)["team_count"], 8)
            self.assertIsNone(sd.expected_round(2028, 31, data_dir=d))

    def test_a_finals_round_in_the_draw_is_checked_by_name(self):
        with tempfile.TemporaryDirectory() as d:
            write_draw(d, 2027, {29: pairs(TEAMS_2027[:4])})
            e = sd.expected_round(2027, 29, data_dir=d)
        self.assertEqual(e["teams"], set(TEAMS_2027[:4]))


class ValidationUsesTheSeason(unittest.TestCase):
    def test_2027_round_with_perth_passes_and_without_perth_fails(self):
        with tempfile.TemporaryDirectory() as d:
            write_draw(d, 2027, {1: pairs(TEAMS_2027)})
            good = write_player_csv(d, TEAMS_2027, 1, 2027)
            ok, failures, _ = validate_round.validate(good, 1, data_dir=d)
            self.assertTrue(ok, failures)
            short = write_player_csv(d, TEAMS_2027[:-1], 1, 2027)
            ok, failures, _ = validate_round.validate(short, 1, data_dir=d)
        self.assertFalse(ok)
        self.assertTrue(any("Perth Bears" in f for f in failures), failures)

    def test_2027_round_not_in_the_draw_fails_loud(self):
        with tempfile.TemporaryDirectory() as d:
            path = write_player_csv(d, TEAMS_2027, 5, 2027)
            ok, failures, _ = validate_round.validate(path, 5, data_dir=d)
        self.assertFalse(ok)
        self.assertTrue(any("No validation rule exists for round 5 of 2027" in f for f in failures), failures)

    def test_2027_match_results_use_the_draw_count(self):
        aliases = {t: t for t in TEAMS_2027}
        rows = [{"season": "2027", "round": "1", "home_team": h, "away_team": a,
                 "home_score": "10", "away_score": "6"} for h, a in pairs(TEAMS_2027)]
        with tempfile.TemporaryDirectory() as d:
            write_draw(d, 2027, {1: pairs(TEAMS_2027)})
            ok, problems = mmrb.validate(rows, aliases, [], data_dir=d)
            self.assertTrue(ok, problems)
            ok, problems = mmrb.validate(rows[:8], aliases, [], data_dir=d)
        self.assertFalse(ok)
        self.assertTrue(any("expected count (9)" in p for p in problems), problems)


class Real2026DataStillPasses(unittest.TestCase):
    """Every 2026 round already merged must pass the new per-season checks."""

    def test_every_2026_player_round(self):
        import pandas as pd
        df = pd.read_csv(REPO_ROOT / "data" / "nrl_master.csv")
        with tempfile.TemporaryDirectory() as d:
            for rnd in sorted(df[df["season"] == 2026]["round"].unique()):
                path = Path(d) / f"r{rnd}.csv"
                df[(df["season"] == 2026) & (df["round"] == rnd)].to_csv(path, index=False)
                ok, failures, _ = validate_round.validate(path, int(rnd))
                self.assertTrue(ok, f"round {rnd}: {failures}")

    def test_every_2026_match_round(self):
        aliases = json.loads((REPO_ROOT / "data" / "team_aliases.json").read_text())["aliases"]
        with open(REPO_ROOT / "data" / "match_data_FINAL_fixed.csv", newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["season"] == "2026"]
        self.assertEqual(len({r["round"] for r in rows}), 31)
        ok, problems = mmrb.validate(rows, aliases, [])
        self.assertTrue(ok, problems)


if __name__ == "__main__":
    unittest.main()
