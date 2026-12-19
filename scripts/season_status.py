"""
season_status.py
================
Tells the scheduled jobs whether the NRL season is on, over, or starting, and
which season and round they are working on.

Why this exists: the weekly jobs work out their round as "the highest round of
the latest season, plus one". When the Grand Final is in, that is round 32,
which does not exist, so every Wednesday of the summer would fail. They should
stay quiet instead, but never silently: if the next season is close and the bot
still isn't set up for it, that must go red. And when the next season's draw
appears on nrl.com (the weekly job looks for it all summer, see
extend_season_draw.py), the bot must move on to it by itself.

States printed (key=value lines, ready for $GITHUB_OUTPUT):
    in_season           run normally
    off_season          the Grand Final of the latest season is in and next
                        season's draw isn't out yet: skip quietly
    off_season_overdue  as off_season, but from 1 February of the next year:
                        go red, nrl.com's new draw hasn't been picked up
    pre_season          next season's round 1 draw is in, round 1 is more than
                        a week away: skip quietly
    season_starting     round 1 starts within a week: team lists, kickoff
                        triggers and predictions run for round 1; the weekly
                        stats scrape waits until round 1 has been played

Other keys: season (latest season with data), last_round (its latest round),
next_season and next_round (what to scrape or predict next), reason.

The Grand Final is spotted from the data, not a hard-coded round: the latest
round of the latest season has exactly one match (a regular round never does).
Round 1 counts as played 4 hours after its last kickoff in the draw; if the
draw has no kickoff times, from 15 March. If anything can't be read, the
answer is in_season, so real work is never skipped by a bug here.

Usage:
    python3 scripts/season_status.py            # prints state=... etc.
    python3 scripts/season_status.py --next-round
    python3 scripts/season_status.py --next-season
"""

import argparse
import csv
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import season_draw  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data"
MIN_GRAND_FINAL_ROUND = 27  # a one-match round before this can't be a Grand Final
OVERDUE_MONTH, OVERDUE_DAY = 2, 1  # 1 Feb of the next year
ROUND_ONE_FALLBACK = (3, 15)  # no kickoff times in the draw: round 1 counts as played from 15 March
ROUND_DONE_AFTER = timedelta(hours=4)  # after the last kickoff of a round
STARTING_WINDOW = timedelta(days=7)  # round 1 jobs (team lists, predictions) start a week out


def read_rounds(path):
    """(season, round) for every row, skipping rows that aren't whole numbers."""
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                out.append((int(row["season"]), int(row["round"])))
            except (KeyError, TypeError, ValueError):
                continue
    return out


def latest_season_and_round(master_rows):
    if not master_rows:
        return None, None
    season = max(s for s, _ in master_rows)
    return season, max(r for s, r in master_rows if s == season)


def matches_in_round(match_rows, season, rnd):
    return sum(1 for s, r in match_rows if s == season and r == rnd)


def _parse_utc(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def round_one_timing(draw, season, now):
    """-> (played, starts_within_a_week, first_kickoff or None) for a draw's round 1."""
    kickoffs = [k for k in (_parse_utc(x) for x in season_draw.round_kickoffs(draw, 1)) if k]
    if kickoffs and len(kickoffs) == len(season_draw.round_fixtures(draw, 1)):
        first, last = min(kickoffs), max(kickoffs)
        return now >= last + ROUND_DONE_AFTER, now >= first - STARTING_WINDOW, first
    fallback = datetime(season, *ROUND_ONE_FALLBACK, tzinfo=timezone.utc)
    first = min(kickoffs) if kickoffs else None
    soon = now >= (first or fallback) - STARTING_WINDOW
    return now >= fallback, soon, first


def status(master_rows, match_rows, today, draws=None, now=None):
    """
    -> dict(state, season, last_round, next_season, next_round, reason).
    draws: function season -> draw dict (season_draw.load_draw); None = no draws known.
    now: aware datetime for kickoff comparisons (defaults to the end of `today`, UTC).
    """
    now = now or datetime(today.year, today.month, today.day, 23, 59, tzinfo=timezone.utc)
    season, last = latest_season_and_round(master_rows)
    if season is None:
        return {"state": "in_season", "season": None, "last_round": None, "next_season": today.year,
                "next_round": 1, "reason": "no data yet"}
    base = {"season": season, "last_round": last}
    grand_final_in = last >= MIN_GRAND_FINAL_ROUND and matches_in_round(match_rows, season, last) == 1
    if not grand_final_in:
        return {**base, "state": "in_season", "next_season": season, "next_round": last + 1,
                "reason": "season in progress"}

    new = season + 1
    base.update(next_season=new, next_round=1)
    draw = draws(new) if draws else None
    if draw and season_draw.round_fixtures(draw, 1):
        played, soon, first = round_one_timing(draw, new, now)
        when = f" (first kickoff {first:%d %b %Y %H:%M} UTC)" if first else " (no kickoff times yet)"
        if played:
            return {**base, "state": "in_season",
                    "reason": f"the {new} season has started: round 1{when} has been played"}
        if soon:
            return {**base, "state": "season_starting",
                    "reason": f"the {new} draw is in and round 1 starts within a week{when}"}
        return {**base, "state": "pre_season",
                "reason": f"the {new} draw is in; round 1{when} is more than a week away"}

    overdue_from = date(new, OVERDUE_MONTH, OVERDUE_DAY)
    if today >= overdue_from:
        return {**base, "state": "off_season_overdue",
                "reason": f"the {season} season ended at round {last} and the next one is close ({overdue_from} or later), "
                          f"but the {new} draw hasn't been picked up from nrl.com (data/season_draw_{new}.json has no round 1)"}
    return {**base, "state": "off_season",
            "reason": f"season over: the {season} Grand Final (round {last}) is in; "
                      f"waiting for the {new} draw on nrl.com"}


def load(path):
    try:
        return read_rounds(path)
    except OSError:
        return []


def compute(data_dir=DATA, today=None, now=None):
    today = today or date.today()
    d = Path(data_dir)
    try:
        return status(load(d / "nrl_master.csv"), load(d / "match_data_FINAL_fixed.csv"), today,
                      draws=lambda s: season_draw.load_draw(s, d), now=now)
    except Exception as e:  # never let a bug here skip real work
        return {"state": "in_season", "season": None, "last_round": None, "next_season": None,
                "next_round": None, "reason": f"could not work out the season state ({e}); running normally"}


def default_season(data_dir=DATA, today=None):
    """The season the next round belongs to, for scripts whose --season wasn't given."""
    result = compute(data_dir, today)
    return result["next_season"] or (today or date.today()).year


def main(argv=None, today=None, now=None):
    p = argparse.ArgumentParser()
    p.add_argument("--next-round", action="store_true", help="print only the next round number")
    p.add_argument("--next-season", action="store_true", help="print only the season of the next round")
    p.add_argument("--data-dir", default=str(DATA))
    args = p.parse_args(argv)
    result = compute(args.data_dir, today, now)
    for flag, key in ((args.next_round, "next_round"), (args.next_season, "next_season")):
        if flag:
            if result[key] is None:
                return 1
            print(result[key])
            return 0
    for k in ("state", "season", "last_round", "next_season", "next_round", "reason"):
        print(f"{k}={'' if result[k] is None else result[k]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
