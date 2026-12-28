"""
test_extra_markets_check.py
===========================
The one-off "is 2+ tries really priced?" check. No live call is made here: the
replies are made up in the shape the service documents, so the first real run
is what proves the shape.

Run with: python3 -m unittest tests/test_extra_markets_check.py
"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import extra_markets_check as emc  # noqa: E402

NOW = datetime(2027, 2, 24, 23, 0, tzinfo=timezone.utc)
KEY = "made-up-key"


def event(id_, start):
    return {"id": id_, "commence_time": start, "home_team": f"{id_} home", "away_team": f"{id_} away"}


EVENTS = [event("later", "2027-03-04T09:00:00Z"), event("next", "2027-02-28T02:15:00Z"),
          event("started", "2027-02-24T22:00:00Z")]


def markets(**by_bookmaker):
    return {"bookmakers": [{"key": b, "markets": [{"key": k} for k in keys]} for b, keys in by_bookmaker.items()]}


def odds(**points):
    return {"bookmakers": [{"key": b, "markets": [{"key": emc.TRIES_OVER, "outcomes": [
        {"name": "Over", "description": f"Player {i}", "price": 6.0, "point": p} for i, p in enumerate(ps)]}]}
        for b, ps in points.items()]}


class Service:
    """Stands in for The Odds API and remembers what was asked."""

    def __init__(self, markets_reply, odds_reply, events=EVENTS):
        self.markets_reply, self.odds_reply, self.events, self.urls = markets_reply, odds_reply, events, []

    def get(self, url):
        self.urls.append(url)
        reply = self.markets_reply if "/markets?" in url else self.odds_reply
        if isinstance(reply, Exception):
            raise reply
        return reply

    def ask(self, api_key, now):
        return emc.ask(api_key, now, get=self.get, get_events=lambda _key: self.events)


class ExtraMarketsCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        self.path = Path(tmp.name) / "predictions_history" / emc.RESULT_NAME

    def run_check(self, service):
        with redirect_stdout(io.StringIO()):
            return emc.check_once(KEY, self.dir, now=NOW, ask=service.ask)

    def outcome(self, markets_reply, odds_reply):
        return self.run_check(Service(markets_reply, odds_reply))["attempts"][-1]["two_plus_tries"]

    def test_sportsbet_prices_two_plus(self):
        service = Service(markets(sportsbet=["h2h", emc.ANYTIME]), odds(sportsbet=[1.5, 1.5, 2.5]))
        result = self.run_check(service)
        self.assertTrue(result["answered"])
        self.assertEqual(result["attempts"][0]["two_plus_tries"], "sportsbet")
        self.assertEqual(result["attempts"][0]["tries_over_lines"], {"sportsbet": {"1.5": 2, "2.5": 1}})
        self.assertEqual(json.loads(self.path.read_text()), result)

    def test_asks_about_the_next_match_only_with_two_paid_calls(self):
        service = Service(markets(sportsbet=[emc.ANYTIME]), odds())
        self.run_check(service)
        self.assertEqual(len(service.urls), 2)
        self.assertTrue(all("/events/next/" in u and "regions=au" in u for u in service.urls))
        self.assertIn(f"markets={emc.TRIES_OVER}&", service.urls[1])

    def test_over_half_a_try_is_not_two_plus(self):
        self.assertEqual(self.outcome(markets(sportsbet=[emc.ANYTIME]), odds(sportsbet=[0.5])), "not_priced")

    def test_only_other_bookmakers(self):
        self.assertEqual(self.outcome(markets(sportsbet=[emc.ANYTIME]), odds(tab=[1.5])), "other_bookmakers_only")

    def test_too_early_tries_again_then_gives_up(self):
        service = Service(markets(sportsbet=["h2h"], tab=[emc.ANYTIME]), odds())
        for n in range(1, emc.MAX_TRIES + 1):
            result = self.run_check(service)
            self.assertFalse(result["answered"])
            self.assertEqual(len(result["attempts"]), n)
        self.assertIsNone(self.run_check(service))
        self.assertEqual(len(service.urls), 2 * emc.MAX_TRIES)

    def test_never_asks_again_once_answered(self):
        self.run_check(Service(markets(sportsbet=[emc.ANYTIME]), odds()))
        again = Service(markets(), odds())
        self.assertIsNone(self.run_check(again))
        self.assertEqual(again.urls, [])

    def test_margin_markets_are_reported(self):
        result = self.run_check(Service(markets(sportsbet=[emc.ANYTIME], tab=["winning_margin", "h2h"]), odds()))
        self.assertEqual(result["attempts"][0]["margin_markets"], ["winning_margin"])

    def test_an_error_is_saved_without_the_key(self):
        result = self.run_check(Service(RuntimeError(f"HTTP 401 for apiKey={KEY}"), odds()))
        self.assertFalse(result["answered"])
        self.assertEqual(result["attempts"][0]["two_plus_tries"], "error")
        self.assertNotIn(KEY, self.path.read_text())

    def test_no_upcoming_match_uses_no_try(self):
        self.assertIsNone(self.run_check(Service(markets(), odds(), events=[])))
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
