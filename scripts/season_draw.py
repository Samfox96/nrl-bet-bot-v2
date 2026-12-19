"""
season_draw.py
==============
One place that knows, for ANY season, which teams should play in a round.

Before December 2026 this knowledge was spread over hard-coded 2026 facts:
`data/season_draw_2026.json`, a 17-team list in validate_round.py, a fixed
`(17 - byes) // 2` match count, and `scripts/bye_schedule.json` (2026 only).
From 2027 there are 18 teams (the Perth Bears join), and nobody will hand-type
a bye list every summer, so the rule is now:

  1. The season's draw (`data/season_draw_<season>.json`, filled in round by
     round from nrl.com by extend_season_draw.py) lists the round's fixtures
     -> the exact teams expected. This covers finals rounds too once nrl.com
     shows who plays.
  2. Otherwise a hand-made bye list for that season, if one exists
     (`scripts/bye_schedule_<season>.json`; only 2026 has one) -> every team
     in the season except the teams on bye.
  3. Otherwise, a finals round (the four rounds after the last regular round,
     27 unless the draw says otherwise) -> only HOW MANY teams: 8, 4, 4, 2.
  4. Otherwise there is no rule, and callers must refuse to guess.

So the bye list is per season and derived from the draw when there is no
hand-made one: the teams on bye in a round are the season's teams that
aren't in that round's fixtures (`byes_from_draw`).

Draw file shape (unchanged for existing readers, one optional key added):
    {"_comment": ..., "season": 2027, "last_regular_round": 27,   # optional
     "rounds": {"1": {"fixtures": [[home, away], ...],
                      "kickoffs_utc": ["2027-03-05T09:00:00Z", ...]}}}  # optional

Command line (used by the workflows):
    python3 scripts/season_draw.py path --season 2027
    python3 scripts/season_draw.py missing-rounds --season 2027 --from 1 --to 3
"""

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SCRIPTS_DIR = REPO_ROOT / "scripts"

DEFAULT_LAST_REGULAR_ROUND = 27
# How many teams play in finals weeks 1-4 (8-team finals series, unchanged
# since 2012): Finals Week 1, Semi Finals, Preliminary Finals, Grand Final.
FINALS_TEAMS_BY_WEEK = (8, 4, 4, 2)


# ---------------------------------------------------------------- the draw

def draw_path(season, data_dir=DATA_DIR):
    return Path(data_dir) / f"season_draw_{int(season)}.json"


def empty_draw(season):
    return {
        "_comment": (f"{season} NRL draw, team pairings by round, filled in from nrl.com's draw page "
                     f"(?competition=111&season={season}&round=N) by scripts/extend_season_draw.py. "
                     f"Team names are canonical (team_aliases.json)."),
        "season": int(season),
        "rounds": {},
    }


def load_draw(season, data_dir=DATA_DIR):
    """The season's draw, or an empty one if there is no file yet (never raises for a missing file)."""
    path = draw_path(season, data_dir)
    if not path.exists():
        return empty_draw(season)
    with open(path, encoding="utf-8") as f:
        draw = json.load(f)
    draw.setdefault("rounds", {})
    return draw


def save_draw(draw, season, data_dir=DATA_DIR):
    path = draw_path(season, data_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(draw, f, indent=2)
        f.write("\n")
    return path


def draw_seasons(data_dir=DATA_DIR):
    out = []
    for p in Path(data_dir).glob("season_draw_*.json"):
        try:
            out.append(int(p.stem.rsplit("_", 1)[1]))
        except ValueError:
            continue
    return sorted(out)


def round_fixtures(draw, rnd):
    entry = (draw or {}).get("rounds", {}).get(str(int(rnd))) or {}
    return [list(f) for f in entry.get("fixtures", []) if len(f) == 2]


def round_kickoffs(draw, rnd):
    """Known kickoff times (ISO strings, UTC) for a round; unknown ones are left out."""
    entry = (draw or {}).get("rounds", {}).get(str(int(rnd))) or {}
    return [k for k in entry.get("kickoffs_utc", []) if k]


def round_teams(draw, rnd):
    return {team for fixture in round_fixtures(draw, rnd) for team in fixture}


def season_teams(draw, last_regular=None):
    """Every team in the draw's regular-season rounds."""
    last = last_regular or last_regular_round(draw)
    teams = set()
    for key in (draw or {}).get("rounds", {}):
        if key.isdigit() and int(key) <= last:
            teams |= round_teams(draw, int(key))
    return teams


def byes_from_draw(draw, rnd):
    """Teams on bye in a regular round, worked out from the draw (None if the round isn't in it)."""
    playing = round_teams(draw, rnd)
    if not playing:
        return None
    return sorted(season_teams(draw) - playing)


def last_regular_round(draw):
    try:
        return int((draw or {}).get("last_regular_round", DEFAULT_LAST_REGULAR_ROUND))
    except (TypeError, ValueError):
        return DEFAULT_LAST_REGULAR_ROUND


def finals_week(draw, rnd):
    """1-4 for a finals round, else None."""
    week = int(rnd) - last_regular_round(draw)
    return week if 1 <= week <= len(FINALS_TEAMS_BY_WEEK) else None


def grand_final_round(draw):
    return last_regular_round(draw) + len(FINALS_TEAMS_BY_WEEK)


# ------------------------------------------------------- hand-made bye lists

def bye_schedule_path(season, scripts_dir=SCRIPTS_DIR):
    return Path(scripts_dir) / f"bye_schedule_{int(season)}.json"


def load_bye_schedule(season, scripts_dir=SCRIPTS_DIR):
    """(byes {round: [teams]}, season teams or None) from a hand-made list; ({}, None) if there is none."""
    path = bye_schedule_path(season, scripts_dir)
    if not path.exists():
        return {}, None
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    byes = {int(k): v for k, v in raw.items() if not k.startswith("_")}
    teams = set(raw["_teams"]) if raw.get("_teams") else None
    return byes, teams


# --------------------------------------------------------------- the answer

def expected_round(season, rnd, data_dir=DATA_DIR, scripts_dir=SCRIPTS_DIR, draw=None):
    """
    What a round should look like, or None if nothing is known (callers refuse to guess).
    -> {"teams": set or None, "team_count": int, "match_count": int, "source": str}
    """
    rnd = int(rnd)
    draw = draw if draw is not None else load_draw(season, data_dir)

    teams = round_teams(draw, rnd)
    if teams:
        return {"teams": teams, "team_count": len(teams), "match_count": len(round_fixtures(draw, rnd)),
                "source": f"the {season} draw ({draw_path(season, data_dir).name})"}

    byes, listed_teams = load_bye_schedule(season, scripts_dir)
    if rnd in byes:
        all_teams = listed_teams or season_teams(draw)
        if all_teams:
            playing = set(all_teams) - set(byes[rnd])
            return {"teams": playing, "team_count": len(playing), "match_count": len(playing) // 2,
                    "source": f"the {season} bye list ({bye_schedule_path(season, scripts_dir).name})"}

    week = finals_week(draw, rnd)
    if week:
        count = FINALS_TEAMS_BY_WEEK[week - 1]
        return {"teams": None, "team_count": count, "match_count": count // 2,
                "source": f"finals week {week} of {season} (who plays depends on the ladder, so only the count is checked)"}
    return None


# -------------------------------------------------------------- command line

def missing_rounds(draw, first, last):
    """Rounds in [first, last] the draw doesn't have yet, never past the Grand Final."""
    stop = min(int(last), grand_final_round(draw))
    return [r for r in range(max(1, int(first)), stop + 1) if not round_fixtures(draw, r)]


def main(argv=None):
    p = argparse.ArgumentParser(description="Per-season draw helper.")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("path", help="print the season's draw file path")
    a.add_argument("--season", type=int, required=True)
    b = sub.add_parser("missing-rounds", help="print the rounds in a range the draw doesn't have yet")
    b.add_argument("--season", type=int, required=True)
    b.add_argument("--from", dest="first", type=int, required=True)
    b.add_argument("--to", dest="last", type=int, required=True)
    for s in (a, b):
        s.add_argument("--data-dir", default=str(DATA_DIR))
    args = p.parse_args(argv)
    if args.cmd == "path":
        print(draw_path(args.season, args.data_dir).relative_to(REPO_ROOT)
              if Path(args.data_dir).resolve() == DATA_DIR else draw_path(args.season, args.data_dir))
    else:
        print(" ".join(str(r) for r in missing_rounds(load_draw(args.season, args.data_dir), args.first, args.last)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
