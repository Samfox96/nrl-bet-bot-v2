"""
capture_closing_odds.py
=======================
Saves Sportsbet's try-scorer prices about an hour before one match kicks off,
so the bot can check later whether the price it picked at was a good one.

team-list-polling.yml runs this once per match, from the cron-job.org trigger
that schedule_kickoff_triggers.py books. The prices have to be saved before the
match: afterwards they are gone.

WHERE THE PRICES GO (changed 26 Dec 2026)
  data/closing_odds/{season}_round_{N}.json, one entry per match.
  score_predictions.py reads that file after the round and puts each player's
  closing price next to the bet it logged in accuracy_ledger.json.

  Until then this script tried to write into a list called `ev_log` inside the
  round's saved predictions. That list never existed there (the bets are only
  logged after the round, in the ledger), so it never captured a price. The
  saved predictions are now never touched.

WHEN IT ASKS FOR NOTHING (and spends no credits)
  - the round has no saved predictions, or this match has no logged bet to
    compare (no try-scorer the bot rated above the bookie);
  - this match's prices are already saved (a repeated trigger);
  - the match has kicked off: prices during play aren't closing prices;
  - the match the price service lists is in another season. cron-job.org
    triggers have a day and month but no year, so a 2026 one left there fires
    again in 2027, when the same two teams may be about to meet again.

CREDITS
  3 per match (the same three-market call as the predictions), 27 for a
  9-match round. With the predictions' 27 that is up to 270 in a five-round
  month, out of 500 free ones. If they run out the service refuses the call.

Best effort: a price that can't be fetched is printed and left out. It never
stops the team-list update.

Usage:
    python3 scripts/capture_closing_odds.py --season 2027 --round 1 \\
        --home-team "Melbourne Storm" --away-team "Wests Tigers"
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

# Sibling scripts/ directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from odds_fetcher import (
    get_upcoming_events,
    resolve_event_for_fixture,
    fetch_h2h_and_tryscorer_odds,
    extract_try_scorer_odds,
)
from odds_probability import yes_no_market_probability

PREFERRED_BOOKMAKER = "sportsbet"


def _sportsbet_tryscorer_probs(odds_response):
    """
    Extract {player_name: closing_probability} from the raw odds response,
    using Sportsbet's prices only. If Sportsbet doesn't have the market,
    returns an empty dict rather than falling back to another bookmaker --
    CLV must be computed against the book you actually bet at, not a
    different one.
    """
    all_odds = extract_try_scorer_odds(odds_response)
    sportsbet_prices = all_odds.get(PREFERRED_BOOKMAKER, {})
    return {
        player: yes_no_market_probability(price)
        for player, price in sportsbet_prices.items()
        if price and price > 1.0
    }


def closing_odds_path(season, round_num, data_dir="data"):
    return os.path.join(data_dir, "closing_odds", f"{season}_round_{round_num}.json")


def load_closing_odds(season, round_num, data_dir="data"):
    """The round's saved closing prices: {"Home v Away": {"captured_at", "commence_time", "try_scorer"}}."""
    path = closing_odds_path(season, round_num, data_dir)
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return json.load(f)["matches"]


def _save(season, round_num, matches, data_dir):
    path = closing_odds_path(season, round_num, data_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"season": season, "round": round_num, "bookmaker": PREFERRED_BOOKMAKER,
                   "matches": matches}, f, indent=2)
        f.write("\n")
    return path


def capture_closing_odds(season, round_num, home_team, away_team,
                          data_dir="data", api_key=None, now=None):
    """
    Main entry point. Team names can be short ("Knights", as the kickoff
    triggers send them) or full. Returns {"status", "saved"}: saved is how many
    players' prices were stored.
    """
    now = now or datetime.now(timezone.utc)
    archive_path = os.path.join(
        data_dir, "predictions_history", f"{season}_round_{round_num}.json"
    )
    if not os.path.exists(archive_path):
        print(f"No saved predictions at {archive_path}: nothing to compare closing prices with.")
        return {"status": "no_archive", "saved": 0}
    with open(archive_path) as f:
        results = json.load(f)["results"]
    with open(os.path.join(data_dir, "team_aliases.json")) as f:
        team_aliases = json.load(f)["aliases"]

    home_team = team_aliases.get(home_team, home_team)
    away_team = team_aliases.get(away_team, away_team)
    fixture_label = f"{home_team} v {away_team}"

    fixture = next((r for r in results
                    if (r.get("home_team"), r.get("away_team")) == (home_team, away_team)), None)
    if fixture is None:
        print(f"{fixture_label} isn't in round {round_num}'s saved predictions. Nothing captured.")
        return {"status": "not_in_archive", "saved": 0}
    # The same bets score_predictions.py logs: the ones the bot rated above the bookie.
    if not any((e.get("edge") or 0) > 0 for e in fixture.get("try_scorer_edges", [])):
        print(f"No logged bets on {fixture_label}, so no closing prices needed.")
        return {"status": "no_bets", "saved": 0}

    matches = load_closing_odds(season, round_num, data_dir)
    if fixture_label in matches:
        print(f"Closing prices for {fixture_label} are already saved.")
        return {"status": "already_done", "saved": 0}

    api_key = api_key or os.environ.get("ODDS_API_KEY")
    if not api_key:
        print("ODDS_API_KEY not set -- cannot fetch closing odds.")
        return {"status": "no_api_key", "saved": 0}

    try:
        event = resolve_event_for_fixture(
            get_upcoming_events(api_key), home_team, away_team, team_aliases)
        if event is None:
            print(f"The price service doesn't list {fixture_label}. Nothing captured.")
            return {"status": "event_not_found", "saved": 0}
        kickoff = datetime.fromisoformat(event["commence_time"].replace("Z", "+00:00"))
        # An NRL season never crosses New Year, so the match's year is its season.
        if kickoff.year != season:
            print(f"The {fixture_label} match listed is in {kickoff.year}, not {season}: "
                  f"probably an old trigger firing again. Nothing captured.")
            return {"status": "wrong_season", "saved": 0}
        if kickoff <= now:
            print(f"{fixture_label} has already kicked off. Nothing captured.")
            return {"status": "already_started", "saved": 0}
        closing_probs = _sportsbet_tryscorer_probs(
            fetch_h2h_and_tryscorer_odds(api_key, event["id"]))
    except Exception as e:
        print(f"Closing odds fetch failed for {fixture_label}: {e} (best-effort, non-fatal).")
        return {"status": "fetch_failed", "saved": 0, "error": str(e)}

    if not closing_probs:
        # Not saved, so a later trigger for the same match can still try again.
        print(f"Sportsbet has no try-scorer prices for {fixture_label}. Nothing captured.")
        return {"status": "no_prices", "saved": 0}

    matches[fixture_label] = {
        "captured_at": now.isoformat(),
        "commence_time": event["commence_time"],
        "try_scorer": {player: round(p, 4) for player, p in sorted(closing_probs.items())},
    }
    path = _save(season, round_num, matches, data_dir)
    print(f"Saved {len(closing_probs)} closing prices for {fixture_label} to {path}")
    return {"status": "ok", "saved": len(closing_probs)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Save Sportsbet's closing try-scorer prices for one match"
    )
    parser.add_argument("--season", type=int, required=True)
    parser.add_argument("--round", type=int, required=True, dest="round_num")
    parser.add_argument("--home-team", required=True)
    parser.add_argument("--away-team", required=True)
    parser.add_argument("--data-dir", default="data")
    args = parser.parse_args()

    result = capture_closing_odds(
        season=args.season,
        round_num=args.round_num,
        home_team=args.home_team,
        away_team=args.away_team,
        data_dir=args.data_dir,
    )
    sys.exit(1 if result["status"] in ("no_api_key", "fetch_failed") else 0)
