"""
A picked player who is ruled out, with the real round 27 team list and made-up picks. No network.

Run with: python3 -m unittest tests/test_late_changes.py
"""

import csv
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import late_changes as lc  # noqa: E402

HEAD = ["player_name", "team", "opponent", "position", "jersey_number", "round", "season"]
SIDE = ["Fullback", "Winger", "Centre", "Centre", "Winger", "Five-Eighth", "Halfback", "Prop", "Hooker", "Prop",
        "2nd Row", "2nd Row", "Lock"] + ["Interchange"] * 6 + ["Reserve"] * 3
ALIASES = json.loads((ROOT / "data/team_aliases.json").read_text())["aliases"]
FIX = "Newcastle Knights v Dolphins"


def side(team, names, rnd=1, season=2027):
    names = names + [f"Other{chr(97 + i)} Man{chr(97 + i)}" for i in range(len(SIDE) - len(names))]
    return [dict(zip(HEAD, [n, team, "", SIDE[i], str(i + 1), str(rnd), str(season)])) for i, n in enumerate(names)]


def pick(player, team="Newcastle Knights", rank=1, **o):
    return {"market": "try_scorer", "fixture": FIX, "selection": f"{player}, anytime try scorer", "player_name": player,
            "team": team, "rank": rank, **o}


def run(picks, rows, fixture=None):
    return lc.check({"season": 2027, "round": 1, "picks": picks}, rows, ALIASES, fixture)


class LateChanges(unittest.TestCase):
    def test_a_player_no_longer_on_the_list_is_out(self):
        m = run([pick("Greg Marzhew", rank=3)], side("Knights", ["Dominic Young"]))["matches"][FIX]
        self.assertEqual(m["out"], [{"player": "Greg Marzhew", "team": "Newcastle Knights", "why": "left_out", "rank": 3,
                                     "key": f"try_scorer|{FIX}|Greg Marzhew, anytime try scorer"}])

    def test_a_reserve_is_out_but_the_bench_is_not(self):
        rows = side("Knights", ["Greg Marzhew"])
        rows[18]["player_name"], rows[19]["player_name"] = "Bench Fella", "Spare Fella"
        out = run([pick("Greg Marzhew"), pick("Bench Fella"), pick("Spare Fella")], rows)["matches"][FIX]["out"]
        self.assertEqual([(o["player"], o["why"]) for o in out], [("Spare Fella", "reserve")])

    def test_spelling_is_not_a_change(self):
        rows = side("Knights", ["Matthew O'Brien", "Sione Katoa-Smith"])
        self.assertEqual(run([pick("Matt O’Brien"), pick("Sione Katoa Smith")], rows)["matches"][FIX]["out"], [])

    def test_it_never_guesses(self):
        for rows in (side("Knights", [], rnd=27, season=2026), side("Knights", [])[:9], side("Dolphins", [])):
            m = run([pick("Greg Marzhew")], rows)["matches"][FIX]
            self.assertEqual((m["checked"], m["not_checked"], m["out"]), (0, 1, []))

    def test_only_the_match_about_to_start_and_only_players(self):
        self.assertIsNone(run([pick("Greg Marzhew")], side("Knights", []), "Sydney Roosters v Melbourne Storm"))
        self.assertIsNone(run([pick("x", market="winner")], side("Knights", [])))

    def test_nobody_named_in_a_real_list_is_called_out(self):
        rows = list(csv.DictReader(open(ROOT / "data/team_lists_current.csv", newline="")))
        rnd, season = rows[0]["round"], rows[0]["season"]
        named = [pick(r["player_name"], ALIASES[r["team"]]) for r in rows if r["position"] != "Reserve"]
        m = lc.check({"season": int(season), "round": int(rnd), "picks": named}, rows, ALIASES)["matches"][FIX]
        self.assertGreater(m["checked"], 250)
        self.assertEqual((m["not_checked"], m["out"]), (0, []))

    def test_the_report_never_looks_like_a_stuck_round(self):
        with mock.patch.object(lc.urllib.request, "urlopen") as up:
            up.return_value.__enter__.return_value.status = 200
            lc.send(run([pick("Greg Marzhew")], side("Knights", [])), "https://example.test", "s")
        body = json.loads(up.call_args.args[0].data)
        self.assertNotIn("round", body["progress"])
        self.assertEqual(body["module"], "nrl-late-changes")


if __name__ == "__main__":
    unittest.main()
