"""
season_review.py
================
Writes the end-of-season review from the repo's own data, so every number in
it can be re-made with one command:

    python3 scripts/season_review.py --season 2026

Reads (nothing else, no network):
  data/match_data_FINAL_fixed.csv   scores, venues, crowds
  data/nrl_master.csv               player stats per match
  data/backtest_<season>.json       how the bot would have done every round
  data/accuracy_ledger.json         rounds the bot really predicted ahead of time
  data/picks_history/<season>_round_*.json   the pretend-money picks
  data/team_aliases.json, scripts/bye_schedule_<season>.json (or the draw)

Writes:
  docs/reviews/<season>-season.md          the review (plain English + tables)
  docs/reviews/<season>-season-summary.txt under 1,500 characters, for Telegram

Rules it follows: the ladder is rounds 1 to the last regular round (27), two
points a win, one a draw and two a bye, as the NRL does; "games" for a player
means matches where he got on the field; anything the data can't say is said
plainly instead of guessed.
"""

import argparse
import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import season_draw  # noqa: E402

SUMMARY_LIMIT = 1500
MIN_GAMES = 10  # a player needs this many games to be in a "best at his position" table


# ------------------------------------------------------------------ loading

def load_matches(data_dir, season, aliases):
    out = []
    with open(Path(data_dir) / "match_data_FINAL_fixed.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["season"] != str(season):
                continue
            out.append({
                "round": int(r["round"]),
                "home": aliases.get(r["home_team"], r["home_team"]),
                "away": aliases.get(r["away_team"], r["away_team"]),
                "hs": int(r["home_score"]), "as": int(r["away_score"]),
                "venue": (r.get("venue") or "").split("\n")[0].strip(),
                "crowd": int(r["attendance"]) if (r.get("attendance") or "").isdigit() else None,
                "date": r.get("date") or "",
            })
    return sorted(out, key=lambda m: m["round"])


def minutes(value):
    m = re.match(r"^(\d+):(\d+)$", str(value).strip())
    return int(m.group(1)) + int(m.group(2)) / 60 if m else 0.0


def num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def load_players(data_dir, season):
    out = []
    with open(Path(data_dir) / "nrl_master.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["season"] != str(season):
                continue
            r["_mins"] = minutes(r["mins_played"])
            r["_round"] = int(r["round"])
            out.append(r)
    return out


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


# ------------------------------------------------------------------ helpers

def pct(a, b):
    return 100.0 * a / b if b else 0.0


def table(headers, rows):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def short(team):
    """Display name: 'Penrith Panthers' -> 'Panthers' (keeps one-word clubs)."""
    special = {"New Zealand Warriors": "Warriors", "Wests Tigers": "Wests Tigers",
               "St George Illawarra Dragons": "Dragons", "Dolphins": "Dolphins",
               "Canterbury-Bankstown Bulldogs": "Bulldogs", "Cronulla-Sutherland Sharks": "Sharks",
               "Manly-Warringah Sea Eagles": "Sea Eagles", "North Queensland Cowboys": "Cowboys",
               "South Sydney Rabbitohs": "Rabbitohs", "Gold Coast Titans": "Titans"}
    return special.get(team, team.split()[-1])


def result_for(m, team):
    """(points for, points against, 'W'/'L'/'D') for a team in a match, else None."""
    if m["home"] == team:
        pf, pa = m["hs"], m["as"]
    elif m["away"] == team:
        pf, pa = m["as"], m["hs"]
    else:
        return None
    return pf, pa, "W" if pf > pa else "L" if pf < pa else "D"


# ------------------------------------------------------------------ the numbers

def ladder(matches, teams, last_regular, byes_by_round):
    rows = {t: {"team": t, "p": 0, "w": 0, "d": 0, "l": 0, "byes": 0, "pf": 0, "pa": 0} for t in teams}
    for m in matches:
        if m["round"] > last_regular:
            continue
        for t in (m["home"], m["away"]):
            pf, pa, res = result_for(m, t)
            r = rows[t]
            r["p"] += 1
            r["pf"] += pf
            r["pa"] += pa
            r[{"W": "w", "D": "d", "L": "l"}[res]] += 1
    for rnd, byes in byes_by_round.items():
        if rnd <= last_regular:
            for t in byes:
                if t in rows:
                    rows[t]["byes"] += 1
    for r in rows.values():
        r["diff"] = r["pf"] - r["pa"]
        r["pts"] = 2 * r["w"] + r["d"] + 2 * r["byes"]
    ordered = sorted(rows.values(), key=lambda r: (-r["pts"], -r["diff"], -r["pf"]))
    for i, r in enumerate(ordered, 1):
        r["pos"] = i
    return ordered


def streaks(matches, teams):
    out = {}
    for t in teams:
        seq = [(m["round"], result_for(m, t)[2]) for m in matches if result_for(m, t)]
        best = {"W": (0, None, None), "L": (0, None, None)}
        run_kind, run_len, run_start = None, 0, None
        for rnd, res in seq:
            if res == run_kind:
                run_len += 1
            else:
                run_kind, run_len, run_start = res, 1, rnd
            if res in best and run_len > best[res][0]:
                best[res] = (run_len, run_start, rnd)
        out[t] = best
    return out


def team_tries(players):
    """{(round, team): tries scored} from the player rows."""
    tries = defaultdict(int)
    opp = {}
    for r in players:
        tries[(r["_round"], r["team"])] += int(num(r["tries"]))
        opp[(r["_round"], r["team"])] = r["opponent"]
    return tries, opp


def attack_defence(matches, players, teams, last_regular):
    tries, opp = team_tries(players)
    stats = {t: {"games": 0, "pf": 0, "pa": 0, "tf": 0, "ta": 0} for t in teams}
    for m in matches:
        if m["round"] > last_regular:
            continue
        for t, o in ((m["home"], m["away"]), (m["away"], m["home"])):
            pf, pa, _ = result_for(m, t)
            s = stats[t]
            s["games"] += 1
            s["pf"] += pf
            s["pa"] += pa
            s["tf"] += tries.get((m["round"], t), 0)
            s["ta"] += tries.get((m["round"], o), 0)
    for s in stats.values():
        g = s["games"] or 1
        s.update(pfpg=s["pf"] / g, papg=s["pa"] / g, tfpg=s["tf"] / g, tapg=s["ta"] / g)
    return stats


def player_seasons(players):
    by = defaultdict(lambda: {"games": 0, "tries": 0, "metres": 0.0, "tb": 0.0, "lb": 0.0, "ta": 0.0, "lba": 0.0,
                              "tackles": 0.0, "missed": 0.0, "offloads": 0.0, "kick_m": 0.0, "mins": 0.0,
                              "positions": Counter(), "teams": Counter()})
    for r in players:
        if r["_mins"] <= 0:
            continue
        p = by[r["player_name"]]
        p["games"] += 1
        p["mins"] += r["_mins"]
        p["tries"] += int(num(r["tries"]))
        p["metres"] += num(r["all_run_metres"])
        p["tb"] += num(r["tackle_breaks"])
        p["lb"] += num(r["line_breaks"])
        p["ta"] += num(r["try_assists"])
        p["lba"] += num(r["line_break_assists"])
        p["tackles"] += num(r["tackles_made"])
        p["missed"] += num(r["missed_tackles"])
        p["offloads"] += num(r["offloads"])
        p["kick_m"] += num(r["kicking_metres"])
        p["positions"][r["position"]] += 1
        p["teams"][r["team"]] += 1
    for name, p in by.items():
        starting = Counter({k: v for k, v in p["positions"].items() if k != "IC"})
        p["main"] = (starting or p["positions"]).most_common(1)[0][0]
        p["team"] = p["teams"].most_common(1)[0][0]
        p["name"] = name
    return by


POSITION_GROUPS = [
    ("Fullback", ["FB"], "metres", "run metres a game", "tries"),
    ("Wingers", ["WG"], "tries", "tries", "metres"),
    ("Centres", ["CE"], "tries", "tries", "lb"),
    ("Halves (five-eighth and halfback)", ["FE", "HB"], "ta", "try assists", "lba"),
    ("Hookers", ["HK"], "tackles", "tackles a game", "ta"),
    ("Props", ["PR"], "metres", "run metres a game", "offloads"),
    ("Back-rowers (second row and lock)", ["2RF", "LK"], "metres", "run metres a game", "tb"),
]
LABELS = {"metres": "Run m/game", "tries": "Tries", "lb": "Line breaks", "ta": "Try assists",
          "lba": "Line-break assists", "tackles": "Tackles/game", "offloads": "Offloads", "tb": "Tackle breaks"}
PER_GAME = {"metres", "tackles"}


def stat_value(p, key):
    return p[key] / p["games"] if key in PER_GAME else p[key]


def fmt_stat(p, key):
    v = stat_value(p, key)
    return f"{v:.0f}" if key in PER_GAME or float(v).is_integer() else f"{v:.1f}"


def phase_records(matches, teams, rounds):
    rec = {t: [0, 0] for t in teams}  # wins, games
    for m in matches:
        if m["round"] not in rounds:
            continue
        for t in (m["home"], m["away"]):
            _, _, res = result_for(m, t)
            rec[t][1] += 1
            rec[t][0] += 1 if res == "W" else 0.5 if res == "D" else 0
    return rec


def neutral_rounds(matches):
    """Rounds where every match was at one ground (Magic Round style) -> neutral venues."""
    by_round = defaultdict(set)
    for m in matches:
        by_round[m["round"]].add(m["venue"].split(",")[0].split()[0].lower() if m["venue"] else "")
    count = Counter(m["round"] for m in matches)
    return {r for r, v in by_round.items() if len(v) == 1 and "" not in v and count[r] >= 4}


def is_neutral(m, magic):
    return m["round"] in magic or "allegiant" in m["venue"].lower()


def compute(season, data_dir):
    data_dir = Path(data_dir)
    aliases = load_json(data_dir / "team_aliases.json")["aliases"]
    matches = load_matches(data_dir, season, aliases)
    players = load_players(data_dir, season)
    draw = season_draw.load_draw(season, data_dir)
    last_regular = season_draw.last_regular_round(draw)
    byes, listed_teams = season_draw.load_bye_schedule(season)
    if not byes:  # no hand-made list: derive from the draw
        byes = {r: season_draw.byes_from_draw(draw, r) or [] for r in range(1, last_regular + 1)}
    teams = sorted(listed_teams or {t for m in matches for t in (m["home"], m["away"])})

    lad = ladder(matches, teams, last_regular, byes)
    finals = [m for m in matches if m["round"] > last_regular]
    regular = [m for m in matches if m["round"] <= last_regular]
    ad = attack_defence(matches, players, teams, last_regular)
    st = streaks(matches, teams)
    ps = player_seasons(players)

    # records
    margins = sorted(matches, key=lambda m: -abs(m["hs"] - m["as"]))
    totals = sorted(matches, key=lambda m: -(m["hs"] + m["as"]))
    one_point = [m for m in matches if abs(m["hs"] - m["as"]) == 1]
    draws = [m for m in matches if m["hs"] == m["as"]]
    team_scores = sorted([(m["hs"], m["home"], m["away"], m["round"]) for m in matches]
                         + [(m["as"], m["away"], m["home"], m["round"]) for m in matches], reverse=True)

    # home advantage
    magic = neutral_rounds(regular)
    home_games = [m for m in regular if not is_neutral(m, magic)]
    home_w = sum(1 for m in home_games if m["hs"] > m["as"])
    home_d = sum(1 for m in home_games if m["hs"] == m["as"])
    home_margin = statistics.mean(m["hs"] - m["as"] for m in home_games) if home_games else 0
    home_by_team = {}
    for t in teams:
        h = [result_for(m, t) for m in home_games if m["home"] == t]
        a = [result_for(m, t) for m in home_games if m["away"] == t]
        home_by_team[t] = (pct(sum(r[2] == "W" for r in h), len(h)), pct(sum(r[2] == "W" for r in a), len(a)),
                           len(h), len(a))

    # Origin: regular rounds where most of the clubs had byes
    origin_rounds = sorted(r for r, b in byes.items() if len(b) >= 5)
    if origin_rounds:
        before = set(range(1, origin_rounds[0]))
        during = set(range(origin_rounds[0], origin_rounds[-1] + 2))
        after = set(range(origin_rounds[-1] + 2, last_regular + 1))
    else:
        before, during, after = set(), set(), set()

    def phase_scoring(rounds):
        ms = [m for m in regular if m["round"] in rounds]
        tries, _ = team_tries(players)
        tr = [tries.get((m["round"], m["home"]), 0) + tries.get((m["round"], m["away"]), 0) for m in ms]
        return {"matches": len(ms), "points": statistics.mean(m["hs"] + m["as"] for m in ms) if ms else 0,
                "tries": statistics.mean(tr) if tr else 0,
                "home_win": pct(sum(1 for m in ms if m["hs"] > m["as"] and not is_neutral(m, magic)),
                                sum(1 for m in ms if not is_neutral(m, magic)))}

    phases = {"before": phase_scoring(before), "during": phase_scoring(during), "after": phase_scoring(after)}
    rec_before = phase_records(regular, teams, before)
    rec_after = phase_records(regular, teams, after)
    origin_swing = sorted(
        ((pct(*rec_after[t]) - pct(*rec_before[t]), t, rec_before[t], rec_after[t]) for t in teams
         if rec_before[t][1] and rec_after[t][1]), reverse=True)

    late = set(range(last_regular - 7, last_regular + 1))
    early = set(range(1, last_regular - 7))
    rec_late = phase_records(regular, teams, late)
    rec_early = phase_records(regular, teams, early)

    crowds = [m["crowd"] for m in matches if m["crowd"]]
    biggest_crowd = max((m for m in matches if m["crowd"]), key=lambda m: m["crowd"], default=None)

    played = [r for r in players if r["_mins"] > 0]
    top_scorers = sorted(ps.values(), key=lambda p: (-p["tries"], p["games"]))[:10]

    backtest = load_json(data_dir / f"backtest_{season}.json", {}) or {}
    ledger = [e for e in (load_json(data_dir / "accuracy_ledger.json", []) or []) if e.get("season") == season]
    picks = []
    for f in sorted((data_dir / "picks_history").glob(f"{season}_round_*.json"),
                    key=lambda p: int(p.stem.rsplit("_", 1)[1])):
        p = load_json(f, {})
        if p.get("scoring"):
            picks.append((int(f.stem.rsplit("_", 1)[1]), p["scoring"]))
    archived = sorted(int(p.stem.rsplit("_", 1)[1]) for p in (data_dir / "predictions_history").glob(f"{season}_round_*.json"))

    missing = {
        "venue": [m["round"] for m in matches if not m["venue"]],
        "crowd": [m["round"] for m in matches if not m["crowd"]],
        "try_minutes_rows": sum(1 for r in players if r.get("try_minutes")),
        "player_rows": len(players),
        "ptb_zero": all(num(r.get("play_the_ball")) == 0 for r in players),
    }

    return {
        "season": season, "last_regular": last_regular, "teams": teams, "matches": matches, "regular": regular,
        "finals": finals, "ladder": lad, "ad": ad, "streaks": st, "players": ps, "played_rows": len(played),
        "margins": margins, "totals": totals, "one_point": one_point, "draws": draws, "team_scores": team_scores,
        "home": {"games": len(home_games), "wins": home_w, "draws": home_d, "margin": home_margin,
                 "neutral_rounds": sorted(magic), "neutral_games": len(regular) - len(home_games),
                 "by_team": home_by_team},
        "origin_rounds": origin_rounds, "phase_rounds": (before, during, after), "phases": phases,
        "origin_swing": origin_swing, "rec_late": rec_late, "rec_early": rec_early, "late": late,
        "crowds": crowds, "biggest_crowd": biggest_crowd, "top_scorers": top_scorers,
        "backtest": backtest, "ledger": ledger, "picks": picks, "archived": archived, "missing": missing,
    }


# ------------------------------------------------------------------ writing

def upset_score(u):
    """'Roosters 24-25 Wests Tigers' from a backtest upset (its score is home first)."""
    away = u["loser"] if u["home_team"] == u["winner"] else u["winner"]
    return f"{short(u['home_team'])} {u['score']} {short(away)}"


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def rng(rounds):
    rounds = sorted(rounds)
    return f"{rounds[0]}-{rounds[-1]}" if rounds else "none"


def score_line(m):
    return f"{short(m['home'])} {m['hs']}-{m['as']} {short(m['away'])} (round {m['round']})"


def render(c):
    s = c["season"]
    lad, ad, last = c["ladder"], c["ad"], c["last_regular"]
    gf = next((m for m in c["finals"] if m["round"] == max(f["round"] for f in c["finals"])), None) if c["finals"] else None
    champion = (gf["home"] if gf["hs"] > gf["as"] else gf["away"]) if gf else None
    runner_up = (gf["away"] if gf["hs"] > gf["as"] else gf["home"]) if gf else None
    minor = lad[0]
    spoon = lad[-1]
    by_attack = sorted(ad.items(), key=lambda kv: -kv[1]["pfpg"])
    by_defence = sorted(ad.items(), key=lambda kv: kv[1]["papg"])
    regular = c["regular"]
    all_m = c["matches"]
    pts_pg = statistics.mean(m["hs"] + m["as"] for m in all_m)
    total_tries = sum(p["tries"] for p in c["players"].values())
    finals_teams = {t for m in c["finals"] if m["round"] == last + 1 for t in (m["home"], m["away"])}
    top8 = {r["team"] for r in lad[:8]}
    finals_pos = {r["team"]: r["pos"] for r in lad}
    out = []
    w = out.append

    w(f"# The {s} NRL season in numbers\n")
    w(f"_Written by `scripts/season_review.py --season {s}` from the repo's own data only "
      f"(`data/match_data_FINAL_fixed.csv`, `data/nrl_master.csv`, `data/backtest_{s}.json`, "
      f"`data/accuracy_ledger.json`, `data/picks_history/`). Re-run it to rebuild every number. "
      f"The ladder is worked out from the scores (2 points a win, 1 a draw, 2 a bye), so if the "
      f"NRL took points off a club, it won't show here._\n")

    w("## The short version\n")
    if gf:
        w(f"- **Premiers: {champion}**, who beat {runner_up} {max(gf['hs'], gf['as'])}-{min(gf['hs'], gf['as'])} "
          f"in the Grand Final (round {gf['round']}).")
    w(f"- **Minor premiers: {minor['team']}** on {minor['pts']} points ({minor['w']} wins, {minor['d']} draws, "
      f"{minor['l']} losses, points difference {minor['diff']:+d}). Wooden spoon: {spoon['team']} "
      f"({spoon['w']} wins).")
    w(f"- {len(all_m)} matches ({len(regular)} regular season, {len(c['finals'])} finals), "
      f"{total_tries} tries, {pts_pg:.1f} points a match.")
    w(f"- Best attack: {by_attack[0][0]} ({by_attack[0][1]['pfpg']:.1f} points a game). "
      f"Best defence: {by_defence[0][0]} ({by_defence[0][1]['papg']:.1f} conceded a game).")
    ts = c["top_scorers"][0]
    w(f"- Top try scorer: {ts['name']} ({short(ts['team'])}), {ts['tries']} tries in {ts['games']} games.")
    bt = c["backtest"].get("teams", {})
    if bt:
        w(f"- The bot, replayed over the whole season with only what it knew before each round, picked "
          f"{bt['winners_correct']} of {bt['matches']} winners ({bt['correct_pct']:.1f}%).")
    w("")

    w(f"## Ladder after round {last}\n")
    w(table(["#", "Team", "P", "W", "D", "L", "Byes", "For", "Against", "Diff", "Pts"],
            [[r["pos"], r["team"], r["p"], r["w"], r["d"], r["l"], r["byes"], r["pf"], r["pa"],
              f"{r['diff']:+d}", r["pts"]] for r in lad]))
    if finals_teams:
        if finals_teams == top8:
            w("\nThe eight teams in finals week 1 are the top eight above, which checks the ladder maths.")
        else:
            w(f"\nNote: the teams in finals week 1 ({', '.join(sorted(map(short, finals_teams)))}) are not exactly "
              f"the top eight worked out here, so this ladder may differ from the official one (for example "
              f"points deducted, or a result recorded differently).")
    w("")

    w("## The finals\n")
    if c["finals"]:
        names = {1: "Finals week 1", 2: "Semi finals", 3: "Preliminary finals", 4: "Grand Final"}
        rows = []
        for m in c["finals"]:
            winner = m["home"] if m["hs"] > m["as"] else m["away"]
            rows.append([names.get(m["round"] - last, f"Round {m['round']}"), f"{m['home']} ({finals_pos[m['home']]})",
                         f"{m['hs']}-{m['as']}", f"{m['away']} ({finals_pos[m['away']]})", short(winner)])
        w(table(["Week", "Home (ladder spot)", "Score", "Away (ladder spot)", "Winner"], rows))
        if champion:
            w(f"\n{champion} won it from {ordinal(finals_pos[champion])} on the ladder; "
              f"{runner_up} had finished {ordinal(finals_pos[runner_up])}.")
    w("")

    w("## Records\n")
    rec = [
        ["Biggest win", score_line(c["margins"][0]), f"{abs(c['margins'][0]['hs'] - c['margins'][0]['as'])} points"],
        ["Most points in a match", score_line(c["totals"][0]), f"{c['totals'][0]['hs'] + c['totals'][0]['as']} points"],
        ["Fewest points in a match", score_line(c["totals"][-1]), f"{c['totals'][-1]['hs'] + c['totals'][-1]['as']} points"],
        ["Highest team score", f"{c['team_scores'][0][1]} v {short(c['team_scores'][0][2])} (round {c['team_scores'][0][3]})",
         f"{c['team_scores'][0][0]} points"],
        ["One-point games", f"{len(c['one_point'])} of {len(all_m)}", f"{pct(len(c['one_point']), len(all_m)):.0f}%"],
        ["Draws", f"{len(c['draws'])}", ", ".join(score_line(m) for m in c["draws"]) or "none"],
    ]
    if c["biggest_crowd"]:
        bc = c["biggest_crowd"]
        rec.append(["Biggest crowd", score_line(bc) + (f" at {bc['venue']}" if bc["venue"] else ""), f"{bc['crowd']:,}"])
        rec.append(["Average crowd", f"{len(c['crowds'])} matches with a crowd figure", f"{statistics.mean(c['crowds']):,.0f}"])
    w(table(["Record", "Match", "Number"], rec))
    if c["missing"]["crowd"]:
        w(f"\n_Crowd figures exist for only {len(c['crowds'])} of {len(all_m)} matches, so the crowd records are for those._")
    w("")

    w("## Streaks\n")
    win_streaks = sorted(((v["W"][0], t, v["W"][1], v["W"][2]) for t, v in c["streaks"].items()), reverse=True)[:5]
    loss_streaks = sorted(((v["L"][0], t, v["L"][1], v["L"][2]) for t, v in c["streaks"].items()), reverse=True)[:5]
    w("Counted over every game the team played, finals included (byes don't break a streak).\n")
    w(table(["Longest winning runs", "Games", "Rounds"], [[t, n, f"{a}-{b}"] for n, t, a, b in win_streaks]))
    w("")
    w(table(["Longest losing runs", "Games", "Rounds"], [[t, n, f"{a}-{b}"] for n, t, a, b in loss_streaks]))
    w("")

    w(f"## Attack and defence (rounds 1-{last})\n")
    w("Tries are counted from the player stats (`nrl_master.csv`).\n")
    rows = []
    for t, v in sorted(ad.items(), key=lambda kv: -(kv[1]["pfpg"] - kv[1]["papg"])):
        rows.append([t, v["games"], f"{v['pfpg']:.1f}", f"{v['tfpg']:.1f}", f"{v['papg']:.1f}", f"{v['tapg']:.1f}",
                     f"{v['pfpg'] - v['papg']:+.1f}"])
    w(table(["Team", "Games", "Points for/game", "Tries for/game", "Points against/game",
             "Tries against/game", "Margin/game"], rows))
    w(f"\nBest attack: **{by_attack[0][0]}**, then {by_attack[1][0]} and {by_attack[2][0]}. "
      f"Worst attack: **{by_attack[-1][0]}**. Best defence: **{by_defence[0][0]}**, then {by_defence[1][0]} "
      f"and {by_defence[2][0]}. Leakiest defence: **{by_defence[-1][0]}**.\n")

    w("## Standout players by position\n")
    w(f"Players with at least {MIN_GAMES} games, grouped by the position they started in most "
      f"(\"games\" = matches where they got on the field; bench players are grouped by their usual starting spot if they had one).\n")
    for title, codes, key, label, second in POSITION_GROUPS:
        pool = [p for p in c["players"].values() if p["main"] in codes and p["games"] >= MIN_GAMES]
        top = sorted(pool, key=lambda p: -stat_value(p, key))[:5]
        w(f"**{title}**, by {label}\n")
        keys = [k for k in dict.fromkeys([key, second, "tries"])]
        w(table(["Player", "Team", "Games"] + [LABELS[k] for k in keys],
                [[p["name"], short(p["team"]), p["games"]] + [fmt_stat(p, k) for k in keys] for p in top]))
        w("")
    w("**Top try scorers (any position)**\n")
    w(table(["Player", "Team", "Position", "Games", "Tries"],
            [[p["name"], short(p["team"]), p["main"], p["games"], p["tries"]] for p in c["top_scorers"]]))
    w("")

    w("## Trends\n")
    h = c["home"]
    w(f"**Home advantage.** Leaving out {h['neutral_games']} games at neutral grounds "
      f"(the Las Vegas opener and rounds played at one ground: {', '.join(map(str, h['neutral_rounds'])) or 'none'}), "
      f"home teams won {h['wins']} of {h['games']} regular-season games ({pct(h['wins'], h['games']):.1f}%, "
      f"{h['draws']} draws) and won by {h['margin']:+.1f} points a game on average.\n")
    hb = sorted(h["by_team"].items(), key=lambda kv: -(kv[1][0] - kv[1][1]))
    w(table(["Team", "Home win %", "Away win %", "Home minus away"],
            [[t, f"{v[0]:.0f}% ({v[2]})", f"{v[1]:.0f}% ({v[3]})", f"{v[0] - v[1]:+.0f}"] for t, v in hb[:5] + hb[-3:]]))
    w("\n_(Biggest home-over-away gaps first, then the three teams that did relatively better away; games in brackets.)_\n")

    b, d, a = c["phase_rounds"]
    ph = c["phases"]
    if c["origin_rounds"]:
        w(f"**Before, during and after State of Origin.** The Origin weeks are the rounds where most clubs "
          f"had a bye ({', '.join(map(str, c['origin_rounds']))}). Before Origin = rounds {rng(b)}, "
          f"the Origin period = rounds {rng(d)}, after Origin = rounds {rng(a)}.\n")
        w(table(["Stretch", "Matches", "Points a match", "Tries a match", "Home win %"],
                [[n, ph[k]["matches"], f"{ph[k]['points']:.1f}", f"{ph[k]['tries']:.1f}", f"{ph[k]['home_win']:.0f}%"]
                 for n, k in (("Before Origin", "before"), ("Origin period", "during"), ("After Origin", "after"))]))
        sw = c["origin_swing"]
        w("\nWho got better or worse after Origin (win % after minus before):\n")
        w(table(["Team", "Before Origin", "After Origin", "Change"],
                [[t, f"{rb[0]:g}/{rb[1]}", f"{ra[0]:g}/{ra[1]}", f"{diff:+.0f} pts"]
                 for diff, t, rb, ra in sw[:3] + sw[-3:]]))
        w("")

    late, early = c["rec_late"], c["rec_early"]
    form = sorted(((pct(*late[t]) - pct(*early[t]), t) for t in c["teams"] if late[t][1] and early[t][1]), reverse=True)
    w(f"**Late-season form (rounds {rng(c['late'])}, the last eight before the finals).**\n")
    w(table(["Team", f"Rounds 1-{min(c['late']) - 1}", f"Rounds {rng(c['late'])}", "Change"],
            [[t, f"{early[t][0]:g}/{early[t][1]}", f"{late[t][0]:g}/{late[t][1]}", f"{dlt:+.0f} pts"]
             for dlt, t in form[:4] + form[-3:]]))
    w("")

    w("## Surprises\n")
    upsets = c["backtest"].get("biggest_upsets", [])
    if upsets:
        w("Biggest upsets, by the chance the bot (replayed) gave the winner before the game:\n")
        w(table(["Round", "Winner", "Loser", "Score (home first)", "Bot gave the winner"],
                [[u["round"], u["winner"], u["loser"], upset_score(u), f"{u['bot_gave_winner_pct']:.0f}%"] for u in upsets]))
        w("")
    surprises = c["backtest"].get("against_the_bot", {}).get("biggest_surprises", [])
    if surprises:
        w("Try-scoring surprises (players the bot gave the least chance who scored the most):\n")
        w(table(["Round", "Player", "Team", "Bot said", "Tries"],
                [[x["round"], x["player_name"], short(x["team"]), f"{x['bot_said_pct']:.0f}%", x["tries"]] for x in surprises]))
        w("")
    if c["finals"] and champion:
        w(f"And the ladder: {champion} won the premiership from {ordinal(finals_pos[champion])} on the ladder, "
          f"and the minor premiers {minor['team']} "
          + ("won it too." if champion == minor["team"] else "did not.") + "\n")

    w("## How the bot did\n")
    bt, tr = c["backtest"].get("teams", {}), c["backtest"].get("try_scorers", {})
    if bt:
        w(f"**Replayed season (`data/backtest_{s}.json`).** For every round the bot's two models were rebuilt "
          f"from data before that round and compared with what happened. No prices and no money "
          f"(prices weren't saved before round 18).\n")
        rows = [["Winners picked", f"{bt['winners_correct']} of {bt['matches']} ({bt['correct_pct']:.1f}%)", "50% is a coin flip"],
                ["Margin error", f"{bt['margin_mae']:.1f} points a game", "the bot's own estimate is 14"],
                ["Winner Brier score", f"{bt['brier']:.3f}", "0.250 is a coin flip; lower is better"]]
        if tr:
            rows += [["Try-scorer Brier score", f"{tr['brier']:.4f}",
                      f"{tr['brier_if_everyone_at_base_rate']:.4f} if every player got the average chance"],
                     ["Bot's top 3 try scorers a match scored", f"{tr['top3_hit_pct']:.1f}%",
                      f"an average player scored {100 * tr['base_rate']:.1f}%"]]
        w(table(["Measure", f"{s}", "For comparison"], rows))
        w("")
        cal = c["backtest"].get("try_scorer_calibration", [])
        if cal:
            w("**xTry calibration** (after the 17-18 Oct fixes): what the bot said against what happened.\n")
            w(table(["Bot's chance", "Players", "Bot said", "Really scored"],
                    [[f"{100 * x['from']:.0f}-{100 * x['to']:.0f}%" if x['to'] < 1 else f"{100 * x['from']:.0f}%+",
                      x["players"], f"{x['bot_says_pct']:.1f}%", f"{x['really_scored_pct']:.1f}%"] for x in cal]))
            w("")
        best, worst = c["backtest"].get("best_rounds", []), c["backtest"].get("worst_rounds", [])
        if best and worst:
            w(f"Best round: {best[0]['round']} ({best[0]['winners_correct']}/{best[0]['matches']} winners). "
              f"Worst round: {worst[0]['round']} ({worst[0]['winners_correct']}/{worst[0]['matches']}).\n")
        gfb = c["backtest"].get("grand_final")
        if gfb:
            w(f"Grand Final: the bot gave {gfb['home_team']} {100 * gfb['our_home_win_prob']:.0f}% and "
              f"{'was right' if gfb['bot_was_right'] else 'was wrong'}.\n")
    w("**Predictions made ahead of time (the real thing).**\n")
    scored = [e for e in c["ledger"] if e.get("fixtures_scored_for_winner")]
    if scored:
        rows = [[e["round"], e["fixtures_scored_for_winner"], f"{e['correct_winner_pct']:.0f}%", f"{e['margin_mae']:.1f}",
                 f"{e['brier_tryscorer_ours']:.3f} v {e['brier_tryscorer_market']:.3f}"] for e in scored]
        w(f"Only rounds {', '.join(str(r) for r in c['archived'])} have saved predictions, and only "
          f"{len(scored)} of them could be scored against prices and results (the predictions pipeline was stuck "
          f"behind the round 20 scrape problem for weeks, and nothing was saved before round 18). Too few to "
          f"judge the bot on.\n")
        w(table(["Round", "Matches", "Winners right", "Margin error", "Try-scorer Brier (bot v bookies)"], rows))
        w("")
    if c["picks"]:
        total = sum(sc["return_multiplier"] for _, sc in c["picks"]) / len(c["picks"])
        w(f"**Pretend-money picks.** Scored for rounds {', '.join(str(r) for r, _ in c['picks'])} only: "
          + "; ".join(f"round {r} returned ${sc['return_multiplier']:.2f} per $1 ({sc['won']} won, {sc['lost']} lost)"
                      for r, sc in c["picks"])
          + f". Average ${total:.2f} per $1, from {len(c['picks'])} weeks: far too few to say anything.\n")

    w("## What's missing from the data\n")
    mi = c["missing"]
    w(f"- Venue is blank for {len(mi['venue'])} matches (rounds {', '.join(sorted(set(map(str, mi['venue']))))}) "
      f"and the crowd for {len(mi['crowd'])}, so crowd numbers leave those out.")
    w(f"- Try times (`try_minutes`) exist for only {mi['try_minutes_rows']} of {mi['player_rows']} player rows, "
      f"so there is no first-try or late-try analysis.")
    if mi["ptb_zero"]:
        w("- `play_the_ball` is 0 for every row (the known scraper gap), so no ruck-speed counts.")
    w("- No odds or picks were saved before round 18, and rounds 20-31 had no prices, so the bot's "
      "money side can't be judged for this season.")
    w("- Neutral grounds are spotted from the venue (Las Vegas) or a round played at one ground; any other "
      "neutral or swapped home game still counts as a home game.\n")

    w(f"## What to improve for {s + 1}\n")
    w("1. **Save prices and picks every week from round 1.** Most of the season has no prices, so the "
      "bot's real edge is still unknown. The new-season pick-up (this pull request) should make round 1 run by itself.")
    w("2. **Give rounds 1-5 last season's player data.** The predictions model only looks at the current season's "
      "player stats, so in round 1 it has no try-scorer chances at all (checked on 19 Dec 2026 with a pretend "
      f"{s + 1} round 1). New clubs (the Perth Bears) need a starting rating too.")
    if bt:
        w(f"3. **The margin model is off by {bt['margin_mae']:.1f} points a game**, more than it claims (14). "
          f"Worth re-tuning the Elo margin with {s}'s results.")
    w(f"4. **Use home advantage and Origin as measured**: home teams won {pct(h['wins'], h['games']):.0f}% "
      f"here; check the Elo home bonus matches, and whether the Origin weeks need a weaker-team adjustment.")
    w("5. **Re-fit the try-scorer calibration** after round 5 of the new season, as planned, and keep the "
      "out-of-sample check honest.")
    w("6. **Fill the data gaps above** (finals venues and crowds, try times, play-the-ball) so next year's "
      "review can say more.")
    return "\n".join(out) + "\n"


def render_summary(c):
    s = c["season"]
    lad = c["ladder"]
    gf = max(c["finals"], key=lambda m: m["round"]) if c["finals"] else None
    ad = c["ad"]
    att = max(ad.items(), key=lambda kv: kv[1]["pfpg"])
    dfn = min(ad.items(), key=lambda kv: kv[1]["papg"])
    ts = c["top_scorers"][0]
    h = c["home"]
    bt = c["backtest"].get("teams", {})
    tr = c["backtest"].get("try_scorers", {})
    ws = max(((v["W"][0], t) for t, v in c["streaks"].items()))
    up = (c["backtest"].get("biggest_upsets") or [None])[0]
    lines = [f"NRL {s} season review"]
    if gf:
        champ, other = (gf["home"], gf["away"]) if gf["hs"] > gf["as"] else (gf["away"], gf["home"])
        lines.append(f"Premiers: {champ}, {max(gf['hs'], gf['as'])}-{min(gf['hs'], gf['as'])} over {short(other)} in the GF.")
    lines.append(f"Minor premiers: {lad[0]['team']} ({lad[0]['pts']} pts). Spoon: {short(lad[-1]['team'])}.")
    lines.append(f"Best attack: {short(att[0])} {att[1]['pfpg']:.1f} pts/game. Best defence: {short(dfn[0])} "
                 f"{dfn[1]['papg']:.1f} conceded.")
    lines.append(f"Top try scorer: {ts['name']} ({short(ts['team'])}) {ts['tries']}.")
    lines.append(f"Longest win streak: {short(ws[1])}, {ws[0]} in a row.")
    lines.append(f"Home teams won {pct(h['wins'], h['games']):.0f}% (neutral grounds left out).")
    if up:
        hs, as_ = (int(x) for x in up["score"].split("-"))
        lines.append(f"Biggest upset: {short(up['winner'])} beat {short(up['loser'])} {max(hs, as_)}-{min(hs, as_)} "
                     f"(round {up['round']}), bot gave them {up['bot_gave_winner_pct']:.0f}%.")
    if bt:
        lines.append(f"Bot, replayed: {bt['winners_correct']}/{bt['matches']} winners ({bt['correct_pct']:.0f}%), "
                     f"margins off by {bt['margin_mae']:.0f} pts.")
    if tr:
        lines.append(f"xTry: its top 3 per match scored {tr['top3_hit_pct']:.0f}% v {100 * tr['base_rate']:.0f}% "
                     f"for an average player: a useful ranking; top-end chances recalibrated in Oct.")
    lines.append("Real prices were only saved for rounds 18-19, so the money side is still unproven.")
    lines.append(f"For {s + 1}: save prices from round 1, give early rounds last season's player data, "
                 f"retune margins.")
    lines.append(f"Full review: docs/reviews/{s}-season.md")
    text = "\n".join(lines) + "\n"
    if len(text) > SUMMARY_LIMIT:
        raise ValueError(f"summary is {len(text)} characters, over {SUMMARY_LIMIT}")
    return text


def main(argv=None):
    p = argparse.ArgumentParser(description="Write the end-of-season review from the repo's data.")
    p.add_argument("--season", type=int, required=True)
    p.add_argument("--data-dir", default=str(REPO / "data"))
    p.add_argument("--out-dir", default=str(REPO / "docs" / "reviews"))
    args = p.parse_args(argv)
    c = compute(args.season, args.data_dir)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{args.season}-season.md").write_text(render(c), encoding="utf-8")
    summary = render_summary(c)
    (out / f"{args.season}-season-summary.txt").write_text(summary, encoding="utf-8")
    print(f"Wrote {out / f'{args.season}-season.md'} and the summary ({len(summary)} characters).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
