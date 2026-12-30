"""
test_closing_odds.py
====================
Closing prices from the kickoff trigger to the accuracy ledger, with made-up
prices and no network: they are saved in data/closing_odds/, and scoring the
round puts them next to the logged bets.

Run with: python3 -m unittest tests/test_closing_odds.py
"""

import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import capture_closing_odds as cco  # noqa: E402
import schedule_kickoff_triggers as skt  # noqa: E402
import score_predictions as sp  # noqa: E402

HOME, AWAY = "Wests Tigers", "New Zealand Warriors"
FIXTURE = f"{HOME} v {AWAY}"
NOW = datetime(2026, 7, 10, 9, 0, tzinfo=timezone.utc)
EVENT = {"id": "e1", "home_team": HOME, "away_team": AWAY, "commence_time": "2026-07-10T10:00:00Z"}


def odds(prices, bookmaker="sportsbet"):
    return {"bookmakers": [{"key": bookmaker, "markets": [{
        "key": "player_try_scorer_anytime",
        "outcomes": [{"name": "Yes", "description": p, "price": v} for p, v in prices.items()]}]}]}


class ClosingOddsTests(unittest.TestCase):
    """Uses the real round 19 predictions and results, copied to a temporary folder."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = Path(tmp.name)
        (self.data / "predictions_history").mkdir()
        self.archive = self.data / "predictions_history" / "2026_round_19.json"
        shutil.copy(REPO_ROOT / "data/predictions_history/2026_round_19.json", self.archive)
        for name in ("team_aliases.json", "match_data_FINAL_fixed.csv", "nrl_master.csv"):
            shutil.copy(REPO_ROOT / "data" / name, self.data / name)

    def capture(self, home="Wests Tigers", away="Warriors", round_num=19, now=NOW,
                prices=None, event=EVENT, bookmaker="sportsbet"):
        prices = {"Adam Doueihi": 2.5} if prices is None else prices
        with mock.patch.object(cco, "get_upcoming_events", return_value=[event]), \
                mock.patch.object(cco, "fetch_h2h_and_tryscorer_odds",
                                  return_value=odds(prices, bookmaker)) as self.paid_call, \
                contextlib.redirect_stdout(io.StringIO()):
            return cco.capture_closing_odds(2026, round_num, home, away, str(self.data), "key", now)

    def test_short_team_names_are_saved_under_the_full_fixture(self):
        before = self.archive.read_bytes()
        self.assertEqual(self.capture(), {"status": "ok", "saved": 1})
        saved = cco.load_closing_odds(2026, 19, str(self.data))
        self.assertEqual(saved[FIXTURE]["try_scorer"], {"Adam Doueihi": 0.4})
        self.assertEqual(self.archive.read_bytes(), before, "saved predictions must never change")

    def test_scoring_puts_the_closing_price_next_to_the_bet(self):
        self.capture()
        entry = sp.score_round(2026, 19, str(self.data))
        bets = {b["player_name"]: b for b in entry["prediction_time_ev_log"]}
        # Picked at 3.30 (30.3%), closed at 2.50 (40%): the price moved our way by 32%.
        self.assertEqual(bets["Adam Doueihi"]["closing_market_probability"], 0.4)
        self.assertAlmostEqual(bets["Adam Doueihi"]["clv"], 0.32, places=3)
        self.assertIsNone(bets["Jarome Luai"]["closing_market_probability"])
        self.assertIsNone(bets["Jarome Luai"]["clv"])
        self.assertEqual(entry["closing_prices_captured"], 1)
        # Scoring again (a late results correction) keeps the price.
        self.assertEqual(sp.score_round(2026, 19, str(self.data))["closing_prices_captured"], 1)

    def test_a_price_that_drifted_out_counts_against_us(self):
        self.capture(prices={"Adam Doueihi": 5.0})
        entry = sp.score_round(2026, 19, str(self.data))
        self.assertLess(entry["average_clv"], 0)

    def test_a_round_without_closing_prices_scores_as_before(self):
        entry = sp.score_round(2026, 19, str(self.data))
        saved = next(e for e in json.loads((REPO_ROOT / "data/accuracy_ledger.json").read_text())
                     if (e["season"], e["round"]) == (2026, 19))
        for key in ("try_scorer_edges_flagged", "brier_tryscorer_ours", "correct_winner_pct"):
            self.assertEqual(entry[key], saved[key])
        self.assertEqual((entry["closing_prices_captured"], entry["average_clv"]), (0, None))

    def test_a_repeated_trigger_spends_nothing_and_keeps_the_first_price(self):
        self.capture()
        self.assertEqual(self.capture(prices={"Adam Doueihi": 9.0})["status"], "already_done")
        self.paid_call.assert_not_called()
        self.assertEqual(cco.load_closing_odds(2026, 19, str(self.data))[FIXTURE]["try_scorer"],
                         {"Adam Doueihi": 0.4})

    def test_two_matches_share_the_round_file(self):
        self.capture()
        other = {**EVENT, "home_team": "Melbourne Storm", "away_team": "Gold Coast Titans"}
        self.assertEqual(self.capture("Storm", "Titans", event=other)["status"], "ok")
        self.assertEqual(len(cco.load_closing_odds(2026, 19, str(self.data))), 2)

    def test_nothing_is_spent_when_there_is_nothing_to_compare(self):
        self.assertEqual(self.capture(round_num=25)["status"], "no_archive")
        self.assertEqual(self.capture("Bears", "Sea Eagles")["status"], "not_in_archive")
        archive = json.loads(self.archive.read_text())
        for r in archive["results"]:
            r["try_scorer_edges"] = [{**e, "edge": -0.1} for e in r["try_scorer_edges"]]
        self.archive.write_text(json.dumps(archive))
        self.assertEqual(self.capture()["status"], "no_bets")
        self.paid_call.assert_not_called()

    def test_prices_after_kickoff_are_refused(self):
        self.assertEqual(self.capture(now=datetime(2026, 7, 10, 10, 1, tzinfo=timezone.utc))["status"],
                         "already_started")
        self.paid_call.assert_not_called()

    def test_an_old_trigger_firing_again_next_season_spends_and_saves_nothing(self):
        # The same two teams, listed a year later: a 2026 trigger still booked on cron-job.org.
        next_year = {**EVENT, "commence_time": "2027-07-10T10:00:00Z"}
        result = self.capture(event=next_year, now=datetime(2027, 7, 10, 9, 0, tzinfo=timezone.utc))
        self.assertEqual(result, {"status": "wrong_season", "saved": 0})
        self.paid_call.assert_not_called()
        self.assertEqual(cco.load_closing_odds(2026, 19, str(self.data)), {})

    def test_no_sportsbet_prices_leaves_the_match_open_for_another_try(self):
        self.assertEqual(self.capture(bookmaker="tab")["status"], "no_prices")
        self.assertEqual(self.capture()["status"], "ok")

    def test_the_season_summary_reads_old_and_new_ledger_entries(self):
        self.capture()
        ledger = self.data / "accuracy_ledger.json"
        shutil.copy(REPO_ROOT / "data/accuracy_ledger.json", ledger)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sp.print_cumulative_summary(str(ledger))
            sp.update_ledger(sp.score_round(2026, 19, str(self.data)), str(ledger))
            sp.print_cumulative_summary(str(ledger))
        self.assertIn("none captured yet", out.getvalue())
        self.assertIn("Closing prices: 1 of 181 bets, price moved our way by +32.0%", out.getvalue())


class KickoffTriggerTests(unittest.TestCase):
    def test_fires_one_hour_before_kickoff_in_and_out_of_daylight_saving(self):
        # kickoff_aest is always UTC+10. 28 Feb 2027 02:15 UTC is 1:15pm in Sydney (daylight saving).
        self.assertEqual(skt.trigger_time(datetime(2027, 2, 28, 12, 15)).strftime("%d %H:%M"), "28 12:15")
        self.assertEqual(skt.trigger_time(datetime(2026, 7, 10, 20, 0)).strftime("%d %H:%M"), "10 19:00")

    def test_short_names_become_the_names_the_predictions_use(self):
        kickoffs = [{"home_team": "Knights", "away_team": "Sea Eagles", "round": 1}]
        original = copy.deepcopy(kickoffs)
        self.assertEqual(skt.full_team_names(kickoffs)[0], {
            "home_team": "Newcastle Knights", "away_team": "Manly-Warringah Sea Eagles", "round": 1})
        self.assertEqual(kickoffs, original)


if __name__ == "__main__":
    unittest.main()
