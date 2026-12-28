"""
extra_markets_check.py
======================
Answers one question with real prices: does The Odds API really price "2 or
more tries" for the NRL, and does Sportsbet? The service's pages list the
market (docs/research/odds-api-extra-markets-2026-12.md), but nobody has seen
a real price for it yet.

generate_predictions.py calls check_once() at the end of its weekly run, after
the predictions are saved. Nothing here can change or stop the predictions,
the picks or the email.

What it asks, for the next match only:
  1. which markets each bookmaker has (1 credit). This also shows whether
     anything like "winner with margin" exists;
  2. the prices for player_try_scorer_over (1 credit; none if nothing is
     priced, as the service only charges for markets it returns).
So at most 2 credits a run. It stops for good as soon as it has an answer, and
after MAX_TRIES runs whatever happens: 6 credits at the very most, out of the
500 free ones. If the credits run out the service refuses the call; it can't
bill anything.

The answer is saved to data/predictions_history/extra_markets_check.json.
It is in that folder because the predictions job already commits it.

"2 or more tries" is the 1.5 line. An "over 0.5" price is just the anytime try
scorer under another name, so it doesn't count.

Usage (by hand; ODDS_API_KEY must be set):
    python3 scripts/extra_markets_check.py
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from odds_fetcher import BASE_URL, SPORT_KEY, _get, get_upcoming_events  # noqa: E402

RESULT_NAME = "extra_markets_check.json"
TRIES_OVER = "player_try_scorer_over"
ANYTIME = "player_try_scorer_anytime"
TWO_PLUS_LINE = 1.5
SAMS_BOOKMAKER = "sportsbet"
MAX_TRIES = 3


def next_event(events, now):
    """The soonest match that hasn't kicked off: the one most likely to have player prices up."""
    upcoming = [e for e in events if _when(e["commence_time"]) > now]
    return min(upcoming, key=lambda e: _when(e["commence_time"]), default=None)


def _when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def markets_by_bookmaker(response):
    """{bookmaker: [market keys]} from the event markets endpoint."""
    return {b["key"]: sorted(m["key"] for m in b.get("markets", []))
            for b in response.get("bookmakers", [])}


def tries_over_lines(response):
    """{bookmaker: {"1.5": number of players priced over that line}} from the event odds endpoint."""
    found = {}
    for bookmaker in response.get("bookmakers", []):
        for market in bookmaker.get("markets", []):
            if market["key"] != TRIES_OVER:
                continue
            for outcome in market.get("outcomes", []):
                if outcome.get("name") == "Over":
                    lines = found.setdefault(bookmaker["key"], {})
                    line = str(outcome.get("point"))
                    lines[line] = lines.get(line, 0) + 1
    return found


def verdict(markets, lines):
    """
    What the replies mean for 2+ tries: "sportsbet", "other_bookmakers_only",
    "not_priced", or "too_early" when Sportsbet has no player prices up yet
    (so a missing market proves nothing).
    """
    with_two_plus = [b for b, ls in lines.items() if str(TWO_PLUS_LINE) in ls]
    if SAMS_BOOKMAKER in with_two_plus:
        return "sportsbet"
    if ANYTIME not in markets.get(SAMS_BOOKMAKER, []):
        return "too_early"
    return "other_bookmakers_only" if with_two_plus else "not_priced"


def ask(api_key, now, get=_get, get_events=get_upcoming_events):
    """One run's worth of questions. Returns a dict for the result file, or None if there's no match to ask about."""
    event = next_event(get_events(api_key), now)
    if event is None:
        return None
    attempt = {"checked_at": now.isoformat(), "match": f"{event['home_team']} v {event['away_team']}"}
    base = f"{BASE_URL}/sports/{SPORT_KEY}/events/{event['id']}"
    try:
        markets = markets_by_bookmaker(get(f"{base}/markets?apiKey={api_key}&regions=au"))
        odds = get(f"{base}/odds?apiKey={api_key}&regions=au&markets={TRIES_OVER}&oddsFormat=decimal")
    except Exception as e:
        # The key is part of the address, so make sure it can never reach a committed file.
        attempt.update(two_plus_tries="error", error=str(e).replace(api_key, "[key]")[:300])
        return attempt
    lines = tries_over_lines(odds)
    attempt.update(
        two_plus_tries=verdict(markets, lines),
        tries_over_lines=lines,
        margin_markets=sorted({k for keys in markets.values() for k in keys if "margin" in k}),
        markets_by_bookmaker=markets,
    )
    return attempt


def check_once(api_key, data_dir="data", now=None, ask=ask):
    """Ask unless it's already answered (or tried MAX_TRIES times). Returns the saved result, or None if nothing ran."""
    path = Path(data_dir) / "predictions_history" / RESULT_NAME
    result = json.loads(path.read_text()) if path.exists() else {"answered": False, "attempts": []}
    if result["answered"] or len(result["attempts"]) >= MAX_TRIES:
        return None
    attempt = ask(api_key, now or datetime.now(timezone.utc))
    if attempt is None:
        print("Extra markets check: no upcoming match, nothing asked.")
        return None
    result["attempts"].append(attempt)
    result["answered"] = attempt["two_plus_tries"] not in ("too_early", "error")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Extra markets check ({attempt['match']}): 2+ tries = {attempt['two_plus_tries']}, "
          f"margin markets = {attempt.get('margin_markets', 'not known')}. Saved to {path}")
    return result


if __name__ == "__main__":
    key = os.environ.get("ODDS_API_KEY")
    if not key:
        sys.exit("ODDS_API_KEY is not set.")
    check_once(key)
