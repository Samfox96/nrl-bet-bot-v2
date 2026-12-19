"""Last season's player data in rounds 1 to 5 (19 Dec 2026).

Round 1 used to give no try-scorer chances because the model only used this season's games. Now each player's own
last-season games feed his base try rate while predicting rounds 1 to 5, with a vote that fades out as this season's
games build up, and nothing from round 6.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import xtry_model as xm  # noqa: E402
from generate_predictions import build_raw_scores  # noqa: E402


def row(player, team, season, rnd, tries=0, mins="80:00", position="Winger"):
    return {
        "player_name": player, "team": team, "opponent": "Opp", "round": str(rnd), "season": str(season),
        "position": position, "mins_played": mins, "tries": str(tries),
        "line_breaks": "1", "tackle_breaks": "2", "all_run_metres": "100", "all_runs": "10",
        "inside_10_metres": "0", "kick_return_metres": "0",
    }


def season_rows(player, team, season, n_games, tries_each, first_round=1):
    return [row(player, team, season, first_round + i, tries_each) for i in range(n_games)]


class WeightsByRound(unittest.TestCase):
    def test_last_season_is_worth_six_games_at_round_one_and_fades_by_a_fifth(self):
        worths = [xm.prior_season_worth(r) for r in range(1, 8)]
        for got, want in zip(worths, [6.0, 4.8, 3.6, 2.4, 1.2, 0.0, 0.0]):
            self.assertAlmostEqual(got, want)

    def test_share_shrinks_as_this_seasons_games_build_up(self):
        self.assertEqual(xm.prior_season_share(1, 0, 20), 1.0)               # round 1: all last season
        self.assertAlmostEqual(xm.prior_season_share(3, 2, 20), 3.6 / 5.6)   # about 64%
        self.assertAlmostEqual(xm.prior_season_share(5, 4, 20), 1.2 / 5.2)   # about 23%
        self.assertLess(xm.prior_season_share(3, 2, 20), xm.prior_season_share(3, 0, 20))

    def test_nothing_from_round_six(self):
        for rnd in (6, 7, 15, 27, 31):
            self.assertEqual(xm.prior_season_share(rnd, 0, 25), 0.0)

    def test_last_season_never_counts_for_more_games_than_he_played(self):
        self.assertEqual(xm.prior_season_share(1, 0, 2), 1.0)
        self.assertAlmostEqual(xm.prior_season_share(2, 1, 2), 2 / 3)        # worth min(4.8, 2) = 2


class GameLog(unittest.TestCase):
    def setUp(self):
        # Veteran: 10 games last season for the Storm, 1 try a game; moved to the Eels, 1 game this season, no try.
        self.rows = (season_rows("Vet", "Storm", 2026, 10, 1)
                     + [row("Vet", "Eels", 2027, 1, 0)]
                     # Rookie: never played last season.
                     + season_rows("Rookie", "Eels", 2027, 1, 1))

    def test_round_two_carries_last_season_with_a_faded_vote(self):
        log = xm.build_model_game_log(self.rows, 2027, 2)
        vet = log["Vet"]
        self.assertEqual(len(vet), 11)
        self.assertEqual(len(xm.current_season_games(vet)), 1)
        self.assertAlmostEqual(xm.effective_games(vet), 4.8 + 1)
        self.assertAlmostEqual(xm.prior_season_share_from_games(vet), xm.prior_season_share(2, 1, 10))

    def test_a_player_who_changed_clubs_keeps_his_own_record(self):
        vet = xm.build_model_game_log(self.rows, 2027, 2)["Vet"]
        self.assertEqual({g["team"] for g in vet}, {"Storm", "Eels"})

    def test_a_new_player_has_only_this_seasons_games(self):
        log = xm.build_model_game_log(self.rows, 2027, 2)
        self.assertEqual(xm.effective_games(log["Rookie"]), 1)
        self.assertNotIn("Rookie", xm.build_model_game_log(self.rows, 2027, 1))

    def test_round_six_is_exactly_the_old_log(self):
        rows = self.rows + [row("Vet", "Eels", 2027, r, 1) for r in range(2, 6)]
        self.assertEqual(xm.build_model_game_log(rows, 2027, 6), xm.build_player_game_log(rows, 2027, 6))

    def test_the_csv_rows_are_not_changed(self):
        xm.build_model_game_log(self.rows, 2027, 1)
        self.assertFalse(any(xm.PRIOR_WEIGHT_KEY in r for r in self.rows))


class BaseRate(unittest.TestCase):
    TPG = {"WG": 0.5}

    def test_round_one_uses_last_seasons_rate(self):
        games = xm.build_model_game_log(season_rows("Vet", "Storm", 2026, 20, 1), 2027, 1)["Vet"]
        raw, _, _ = xm.component_1_base_tpg(games, "WG", self.TPG)
        self.assertAlmostEqual(raw, 1.0)

    def test_blend_follows_the_pseudo_count(self):
        rows = season_rows("Vet", "Storm", 2026, 20, 1) + season_rows("Vet", "Eels", 2027, 2, 0)
        games = xm.build_model_game_log(rows, 2027, 3)["Vet"]
        raw, _, _ = xm.component_1_base_tpg(games, "WG", self.TPG)
        self.assertAlmostEqual(raw, 3.6 / (3.6 + 2))        # last season's 1.0 a game, this season's 0

    def test_tries_for_last_seasons_club_do_not_count_as_attack_share_at_the_new_club(self):
        rows = season_rows("Vet", "Storm", 2026, 20, 1) + season_rows("Vet", "Eels", 2027, 2, 0)
        games = xm.build_model_game_log(rows, 2027, 3)["Vet"]
        out = xm.calculate_player_xtry_raw("Vet", games, "WG", "Eels", "Storm", True, self.TPG, {}, {}, 6, {}, {},
                                           team_games_played=2)
        alone = xm.component_7_attack_share(xm.current_season_games(games), "Eels", 6, 2)
        self.assertEqual(out["components"]["attack_share_multiplier"], round(alone[2], 4))
        self.assertEqual(out["components"]["n_games_this_season"], 2)
        self.assertAlmostEqual(out["components"]["n_games"], 5.6)

    def test_no_effect_after_the_fade(self):
        rows = (season_rows("Vet", "Storm", 2026, 20, 2)
                + [row("Vet", "Eels", 2027, r, r % 2) for r in range(1, 8)])
        for rnd in (6, 8):
            with_prior = xm.build_model_game_log(rows, 2027, rnd)["Vet"]
            without = xm.build_player_game_log(rows, 2027, rnd)["Vet"]
            a = xm.calculate_player_xtry_raw("Vet", with_prior, "WG", "Eels", "Storm", True, self.TPG, {}, {}, 5, {}, {})
            b = xm.calculate_player_xtry_raw("Vet", without, "WG", "Eels", "Storm", True, self.TPG, {}, {}, 5, {}, {})
            self.assertEqual(a, b)


class AverageTries(unittest.TestCase):
    def rows(self):
        # Last season: every team-game had 4 tries. This season round 1: 2 tries a team-game.
        return ([row("A", "Storm", 2026, r, 4) for r in range(1, 11)]
                + [row("B", "Eels", 2027, 1, 2)])

    def test_round_one_uses_last_seasons_average(self):
        self.assertEqual(xm.compute_real_avg_tries_per_team_per_game(self.rows(), 2027, 1), None)
        self.assertEqual(xm.compute_model_avg_tries_per_team_per_game(self.rows(), 2027, 1), 4.0)

    def test_round_two_blends(self):
        self.assertAlmostEqual(xm.compute_model_avg_tries_per_team_per_game(self.rows(), 2027, 2),
                               (4.8 * 4 + 1 * 2) / 5.8)

    def test_unchanged_from_round_six_or_without_last_season(self):
        rows = self.rows() + [row("B", "Eels", 2027, r, 2) for r in range(2, 6)]
        self.assertEqual(xm.compute_model_avg_tries_per_team_per_game(rows, 2027, 6), 2.0)
        only_now = [r for r in rows if r["season"] == "2027"]
        self.assertEqual(xm.compute_model_avg_tries_per_team_per_game(only_now, 2027, 3), 2.0)


class WhoGetsAChance(unittest.TestCase):
    def test_round_one_veteran_gets_a_chance_and_a_debutant_does_not(self):
        rows = season_rows("Vet", "Storm", 2026, 20, 1)
        by_player = xm.build_model_game_log(rows, 2027, 1)
        baselines = {"position_aliases": {"Winger": "WG"}, "weighted_tpg": {"WG": 0.5}, "weighted_zcr": {},
                     "league_avg_zcr_by_position": {}, "team_overall_zcr": {}, "league_avg_overall_zcr": None}
        squad = {"Vet": "Winger", "Debut": "Winger"}
        scores = build_raw_scores(baselines, by_player, {}, {}, {}, {}, squad, "Eels", "Storm", True)
        self.assertEqual([s["player_name"] for s in scores], ["Vet"])
        # His last game was last season, so the "scored last game" discount is not applied.
        self.assertEqual(scores[0]["components"]["context_notes"],
                         xm.component_8_context("WG", True)[1])

    def test_chances_keep_the_three_percent_floor(self):
        rows = season_rows("Star", "Storm", 2026, 20, 1) + season_rows("Prop", "Storm", 2026, 20, 0)
        by_player = xm.build_model_game_log(rows, 2027, 1)
        tpg = {"WG": 0.5}
        raws = [xm.calculate_player_xtry_raw(p, by_player[p], "WG", "Storm", "Eels", True, tpg, {}, {}, 0, {}, {})
                for p in ("Star", "Prop")]
        probs = xm.normalise_match_xtry(raws, [], 4.0, calibrate=False)
        self.assertGreaterEqual(probs["Prop"]["display_probability"], xm.MIN_TRY_CHANCE)
        self.assertGreater(probs["Star"]["display_probability"], probs["Prop"]["display_probability"])


if __name__ == "__main__":
    unittest.main()
