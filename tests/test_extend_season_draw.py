"""
test_extend_season_draw.py
==========================
The draw is picked up from nrl.com's draw page per season, by itself
(19 Dec 2026), including next season's round 1 during the summer.

The page is never fetched here: main() takes an injected fetch function and
the HTML below is built from the markup documented in parse_draw_link_text.py
and extend_season_draw.py ("Match: A vs B" headings in .match.o-rounded-box
cards, a <time datetime="...Z"> per match, links to
/draw/nrl-premiership/<year>/round-N/...).

Run with: python3 -m unittest tests/test_extend_season_draw.py
"""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import extend_season_draw as esd  # noqa: E402

ALIASES = json.loads((REPO_ROOT / "data" / "team_aliases.json").read_text())["aliases"]


def card(home, away, season=2027, rnd=1, kickoff="2027-03-05T09:00:00Z", joiner="vs"):
    slug = f"{home.lower().replace(' ', '-')}-v-{away.lower().replace(' ', '-')}"
    time_el = f'<time class="js-local-datetime" datetime="{kickoff}">Friday</time>' if kickoff else ""
    link = f'<a href="/draw/nrl-premiership/{season}/round-{rnd}/{slug}/">' if season else "<a href='#'>"
    return (f'<div class="match o-rounded-box"><h3 class="u-visually-hidden">Match: {home} {joiner} {away}</h3>'
            f'{link}<div class="match-header"><p class="match-header__title">Round {rnd} - {time_el}</p></div></a></div>')


def page(*cards):
    return "<html><body><section>" + "".join(cards) + "</section></body></html>"


ROUND_1 = page(card("Bears", "Rabbitohs", kickoff="2027-03-05T09:00:00Z"),
               card("Storm", "Panthers", kickoff="2027-03-06T08:00:00Z"),
               card("Warriors", "Knights", kickoff=None, joiner="v"))


class Parse(unittest.TestCase):
    def test_reads_teams_kickoffs_and_season(self):
        parsed = esd.parse_draw_page(ROUND_1)
        self.assertEqual(parsed["fixtures"], [
            ("Bears", "Rabbitohs", "2027-03-05T09:00:00Z"),
            ("Storm", "Panthers", "2027-03-06T08:00:00Z"),
            ("Warriors", "Knights", None),
        ])
        self.assertEqual(parsed["seasons_seen"], {2027})

    def test_a_card_seen_twice_counts_once(self):
        html = page(card("Storm", "Panthers"), card("Storm", "Panthers"))
        self.assertEqual(len(esd.parse_draw_page(html)["fixtures"]), 1)

    def test_empty_page(self):
        self.assertEqual(esd.parse_draw_page(page())["fixtures"], [])


class Update(unittest.TestCase):
    def draw(self):
        return {"rounds": {}}

    def test_new_season_round_is_written_with_canonical_names_and_kickoffs(self):
        d = self.draw()
        code, msg, changed = esd.update_draw(d, 1, 2027, esd.parse_draw_page(ROUND_1), ALIASES)
        self.assertEqual((code, changed), (0, True), msg)
        self.assertEqual(d["rounds"]["1"]["fixtures"][0], ["Perth Bears", "South Sydney Rabbitohs"])
        self.assertEqual(d["rounds"]["1"]["kickoffs_utc"], ["2027-03-05T09:00:00Z", "2027-03-06T08:00:00Z", None])

    def test_same_page_twice_changes_nothing(self):
        d = self.draw()
        esd.update_draw(d, 1, 2027, esd.parse_draw_page(ROUND_1), ALIASES)
        code, _, changed = esd.update_draw(d, 1, 2027, esd.parse_draw_page(ROUND_1), ALIASES)
        self.assertEqual((code, changed), (0, False))

    def test_page_showing_last_season_is_never_saved_as_the_new_one(self):
        old = page(card("Storm", "Panthers", season=2026, kickoff="2026-03-06T08:00:00Z"))
        d = self.draw()
        code, _, changed = esd.update_draw(d, 1, 2027, esd.parse_draw_page(old), ALIASES, quiet_if_unpublished=True)
        self.assertEqual((code, changed, d["rounds"]), (0, False, {}))
        code, _, changed = esd.update_draw(d, 5, 2027, esd.parse_draw_page(old), ALIASES)
        self.assertEqual((code, changed), (1, False))

    def test_unpublished_new_season_is_quiet_but_an_empty_regular_round_is_an_error(self):
        empty = esd.parse_draw_page(page())
        self.assertEqual(esd.update_draw(self.draw(), 1, 2027, empty, ALIASES, quiet_if_unpublished=True)[0], 0)
        self.assertEqual(esd.update_draw(self.draw(), 5, 2027, empty, ALIASES)[0], 1)

    def test_no_season_evidence_is_not_trusted_for_the_new_season_look_up(self):
        bare = esd.parse_draw_page(page(card("Storm", "Panthers", season=None, kickoff=None)))
        d = self.draw()
        code, _, changed = esd.update_draw(d, 1, 2027, bare, ALIASES, require_season_evidence=True,
                                           quiet_if_unpublished=True)
        self.assertEqual((code, changed), (0, False))
        code, _, changed = esd.update_draw(d, 1, 2027, bare, ALIASES)  # in-season: trusted as before
        self.assertEqual((code, changed), (0, True))

    def test_undecided_finals_round_is_quiet_unknown_regular_team_is_an_error(self):
        tba = esd.parse_draw_page(page(card("TBA", "TBA", season=2027, rnd=29)))
        code, _, changed = esd.update_draw(self.draw(), 29, 2027, tba, ALIASES)
        self.assertEqual((code, changed), (0, False))
        code, msg, _ = esd.update_draw(self.draw(), 5, 2027, tba, ALIASES)
        self.assertEqual(code, 1)
        self.assertIn("Unmapped", msg)


class CommandLine(unittest.TestCase):
    def test_creates_the_new_season_file_by_itself(self):
        with tempfile.TemporaryDirectory() as d:
            with redirect_stdout(io.StringIO()):
                code = esd.main(["--round", "1", "--season", "2027", "--data-dir", d,
                                 "--team-aliases", str(REPO_ROOT / "data" / "team_aliases.json"),
                                 "--quiet-if-unpublished", "--require-season-evidence"],
                                fetch=lambda rnd, season: ROUND_1)
            saved = json.loads((Path(d) / "season_draw_2027.json").read_text())
        self.assertEqual(code, 0)
        self.assertEqual(saved["season"], 2027)
        self.assertEqual(len(saved["rounds"]["1"]["fixtures"]), 3)

    def test_nothing_published_leaves_no_file(self):
        with tempfile.TemporaryDirectory() as d:
            with redirect_stdout(io.StringIO()):
                code = esd.main(["--round", "1", "--season", "2027", "--data-dir", d,
                                 "--team-aliases", str(REPO_ROOT / "data" / "team_aliases.json"),
                                 "--quiet-if-unpublished"], fetch=lambda rnd, season: page())
            self.assertEqual(code, 0)
            self.assertFalse((Path(d) / "season_draw_2027.json").exists())


if __name__ == "__main__":
    unittest.main()
