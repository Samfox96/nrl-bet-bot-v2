"""
late_changes.py
===============
Has a player the bot picked been ruled out? Compares the week's try-scorer picks (data/weekly_picks.json) with the
team list just saved (data/team_lists_current.csv) and tells Studio OS, which warns Sam and marks the pick in BetBot.

Runs twice in a pick's life: after the picks are made (every match), and about an hour before each kickoff (that
match). The NRL locks the match-day squads about 90 minutes before kickoff.

A player is out when his team's list no longer has him ("left_out"), or only names him as a reserve ("reserve").
It says nothing rather than guess: a list from another round, or a team with too few names on it, is "not checked",
and a name that is nearly the same (Matt / Matthew) counts as him.

Usage:
    python3 scripts/late_changes.py                                          # every match
    python3 scripts/late_changes.py --fixture "Newcastle Knights v Dolphins" --send
"""

import argparse
import csv
import json
import os
import sys
import unicodedata
import urllib.request
from datetime import datetime, timezone

MIN_NAMED = 17      # fewer than a full side on the page means it didn't load properly


def plain(name):
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return " ".join("".join(c if c.isalpha() or c == " " else "" for c in s.replace("-", " ")).split())


def same_player(a, b):
    a, b = plain(a), plain(b)
    if a == b:
        return True
    a, b = a.split(), b.split()
    return bool(a and b) and a[-1] == b[-1] and a[0][0] == b[0][0]


def status(player, team_rows):
    """None (he plays), "reserve" or "left_out"."""
    his = [r for r in team_rows if plain(r["player_name"]) == plain(player)] \
        or [r for r in team_rows if same_player(r["player_name"], player)]
    if not his:
        return "left_out"
    return "reserve" if all(r["position"] == "Reserve" for r in his) else None


def check(picks, rows, aliases, fixture=None, now=None):
    """-> what Studio OS is told, or None when there is nothing to check."""
    season, rnd = picks.get("season"), picks.get("round")
    wanted = [p for p in picks.get("picks", []) if p.get("market") == "try_scorer" and p.get("player_name")
              and (fixture is None or p["fixture"] == fixture)]
    if not wanted:
        return None
    teams = {}
    for r in rows:
        if str(r["round"]) == str(rnd) and str(r["season"]) == str(season):
            teams.setdefault(aliases.get(r["team"], r["team"]), []).append(r)

    matches = {}
    for p in wanted:
        m = matches.setdefault(p["fixture"], {"checked": 0, "not_checked": 0, "out": []})
        team = teams.get(p.get("team"), [])
        if sum(r["position"] != "Reserve" for r in team) < MIN_NAMED:
            m["not_checked"] += 1
            continue
        m["checked"] += 1
        why = status(p["player_name"], team)
        if why:
            m["out"].append({"player": p["player_name"], "team": p["team"], "why": why, "rank": p["rank"],
                             "key": f"{p['market']}|{p['fixture']}|{p['selection']}"})
    # Not called "round": Studio OS reads three reports of the same round as a stuck job.
    return {"season": season, "for_round": rnd, "checked_at": (now or datetime.now(timezone.utc)).isoformat(),
            "matches": matches}


def send(result, url, secret, run_url=None):
    body = json.dumps({"module": "nrl-late-changes", "ok": True, "progress": result, "run_url": run_url}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "x-heartbeat-secret": secret, "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", default="data")
    p.add_argument("--fixture", default="", help='"Home v Away"; blank checks every match')
    p.add_argument("--send", action="store_true", help="tell Studio OS")
    a = p.parse_args(argv)
    try:
        with open(os.path.join(a.data_dir, "weekly_picks.json")) as f:
            picks = json.load(f)
        with open(os.path.join(a.data_dir, "team_lists_current.csv"), newline="") as f:
            rows = list(csv.DictReader(f))
        with open(os.path.join(a.data_dir, "team_aliases.json")) as f:
            aliases = json.load(f)["aliases"]
    except FileNotFoundError as e:
        print(f"Nothing to check: {e.filename} isn't there.")
        return 0
    fixture = " v ".join(aliases.get(t, t) for t in a.fixture.split(" v ")) if a.fixture else None
    result = check(picks, rows, aliases, fixture)
    if result is None:
        print("No try-scorer picks to check.")
        return 0
    for name, m in result["matches"].items():
        print(f"{name}: {m['checked']} checked, {m['not_checked']} not checked, "
              f"out: {', '.join(o['player'] for o in m['out']) or 'nobody'}")
    if not a.send:
        return 0
    url = "".join(os.environ.get("HEARTBEAT_URL", "").split())
    secret = "".join(os.environ.get("HEARTBEAT_SECRET", "").split())
    if not url or not secret:
        print("::warning::Studio OS isn't connected, so nobody was told.")
        return 0
    try:
        send(result, url, secret, os.environ.get("RUN_URL"))
        print("Told Studio OS.")
    except Exception as e:  # never the secret, only what went wrong
        print(f"::warning::Couldn't tell Studio OS: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
