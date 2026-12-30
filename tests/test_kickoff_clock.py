"""
Late team changes: the check an hour before kickoff uses the same clock as the kickoff times, and an expired
trigger key is noticed when the triggers are booked. No network.

Run with: python3 -m unittest tests/test_kickoff_clock.py
"""

import contextlib
import io
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import schedule_kickoff_triggers as skt  # noqa: E402
import scrape_team_lists as stl  # noqa: E402
from parse_draw_link_text import extract_kickoffs_from_html  # noqa: E402


def page(utc):
    return (f'<div class="match"><a href="/draw/nrl-premiership/2027/round-1/knights-v-dragons/">'
            f'<time datetime="{utc}">x</time></a></div>')


class KickoffClock(unittest.TestCase):
    def saved(self, kickoff_utc, now_utc, hours=1):
        rows = [{"player_name": "A Player", "team": "Knights", "round": 1, "season": 2027}]
        real = stl.aest_now
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(stl, "parse_team_list_page", return_value=rows), \
                mock.patch.object(stl, "aest_now", lambda: real(now_utc)):
            out = Path(d) / "lists.csv"
            stl.run(1, extract_kickoffs_from_html(page(kickoff_utc)), "", str(out), hours_before=hours)
            return out.exists()

    def test_the_run_an_hour_before_kickoff_saves_the_list(self):
        at = lambda h, m: datetime(2027, 6, 18, h, m, tzinfo=timezone.utc)
        self.assertTrue(self.saved("2027-06-18T10:00:00Z", at(9, 1)))
        self.assertFalse(self.saved("2027-06-18T10:00:00Z", at(8, 30)))
        self.assertFalse(self.saved("2027-06-18T10:00:00Z", at(10, 5)))

    def test_it_holds_in_daylight_saving_and_across_midnight(self):
        self.assertTrue(self.saved("2027-02-28T05:00:00Z", datetime(2027, 2, 28, 4, 2, tzinfo=timezone.utc)))
        self.assertTrue(self.saved("2027-02-28T14:30:00Z", datetime(2027, 2, 28, 13, 40, tzinfo=timezone.utc)))

    def test_the_tuesday_run_still_sees_the_round(self):
        self.assertTrue(self.saved("2027-06-17T09:50:00Z", datetime(2027, 6, 15, 6, 10, tzinfo=timezone.utc), 96))

    def test_the_trigger_and_the_check_agree(self):
        k = extract_kickoffs_from_html(page("2027-02-28T05:00:00Z"))[0]["kickoff_aest"]
        fires = skt.trigger_time(k)
        self.assertEqual(fires.astimezone(timezone.utc), datetime(2027, 2, 28, 4, 0, tzinfo=timezone.utc))
        self.assertTrue(self.saved("2027-02-28T05:00:00Z", fires))


class TriggerKey(unittest.TestCase):
    def ask(self, **kw):
        with mock.patch.object(skt.requests, "get", **kw), contextlib.redirect_stdout(io.StringIO()):
            return skt.token_problem("made-up")

    def test_an_expired_key_is_reported(self):
        self.assertIn("expired", self.ask(return_value=mock.Mock(status_code=401)))

    def test_a_good_key_or_no_answer_carries_on(self):
        self.assertIsNone(self.ask(return_value=mock.Mock(status_code=200)))
        self.assertIsNone(self.ask(side_effect=skt.requests.ConnectionError("down")))


if __name__ == "__main__":
    unittest.main()
