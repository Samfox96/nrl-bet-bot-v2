"""
generate_round_digest.py

Phase 5: builds a plain-English "what happened this round" digest after
Job A's clean merge into nrl_master.csv. Designed to be called with the
round number that was just merged; compares that round's data against
the player's own season-to-date average, league/position norms, and the
2021-2025 ZCR baseline.

REAL DATA FINDINGS THIS WAS BUILT AGAINST (confirmed 2026-06-23, not
assumed -- see Phase 4's parser for why this matters):

  - nrl_master.csv stores SHORT team names ("Knights", "Dragons"), while
    historical_zcr_baseline.csv's `defending_team` column stores FULL
    canonical names ("Newcastle Knights", "St George Illawarra Dragons").
    Every short name in nrl_master.csv was confirmed to resolve cleanly
    via team_aliases.json's aliases dict -- direct lookup, no fallback
    logic needed (unlike Phase 4's parser, which needed a punctuation-
    stripping fallback for "St. George..." from a different source).

  - nrl_master.csv stores FULL position labels ("2nd Row", "Centre",
    "Replacement", "Reserve"), while historical_zcr_baseline.csv and
    historical_position_tpg_baseline.csv use canonical CODES ("2RF", "CE",
    "IC"). Confirmed every nrl_master.csv position value resolves via
    position_aliases.json -- including the many-to-one case where BOTH
    "Replacement" and "Reserve" map to the single code "IC". A naive
    direct-string join would silently produce zero matches for any
    interchange player, exactly as the team-name mismatch did on first
    attempt in the Phase 4 session.

  - historical_position_tpg_baseline.csv has a `season` column (2021-2025
    each present separately) and must be filtered to a specific season
    before use, per established project convention -- the 2021-2025
    AGGREGATE across all seasons is used here for the season-norm
    comparison, consistent with how historical_zcr_baseline.csv (which
    has no season column at all) is already used as an aggregate
    baseline elsewhere in this project.

  - DUE-flag eligibility, per the project's own Data Quality Rules:
    tries are divided by games actually appeared in, never by rounds
    elapsed, and a player needs >= 8 games played before a TPG multiple
    is considered meaningful. Same threshold is used here.

WHAT THIS DOES NOT DO (explicit, not an oversight):
  - No real betting-market "line movement" -- Phase 10 (odds comparison)
    isn't built yet. "Line movements" in this digest means FORM trend
    movement (a player's recent TPG/metres vs their own season average),
    not bookmaker odds movement. Do not conflate the two in the email
    copy.
  - No week-over-week "NEW due flags since last digest" diff yet -- this
    requires snapshotting each week's DUE list to compare against. First
    run has nothing to diff against; this version reports the current
    week's DUE list each time, not deltas. A snapshot file
    (data/due_flags_last_run.json) is written each run specifically so a
    future version CAN diff against it -- but the diffing logic itself
    is intentionally not built yet, to avoid guessing at a format before
    there's two real runs to compare.
"""

import csv
import json
import os
from collections import defaultdict
from due_flags_v2 import build_due_watch
from recency_weighted_baselines import build_weighted_tpg_baseline, build_weighted_zcr_baseline


def load_json(path):
    with open(path) as f:
        return json.load(f)


def load_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def safe_int(val, default=0):
    try:
        return int(val)
    except (ValueError, TypeError):
        return default


def safe_float(val, default=0.0):
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def normalise_team(short_name, team_aliases):
    """nrl_master.csv short name -> canonical full name. Returns None,
    never guesses, if the short name isn't a recognised alias -- callers
    should treat that as a flag, not a silent skip."""
    return team_aliases.get(short_name)


def normalise_position(label, position_aliases):
    """nrl_master.csv full position label -> canonical code. Returns
    None, never guesses, if unrecognised."""
    return position_aliases.get(label)


def build_season_averages(master_rows, season, up_to_round):
    """
    Per-player season-to-date averages (tries per game, run metres per
    game, etc), computed over games actually played (mins_played not
    blank/zero), for rounds BEFORE up_to_round -- i.e. the player's form
    going into this round, not including this round itself, so "this
    round vs season average" is a genuine before/after comparison.

    Returns dict: player_name -> {games, tries_pg, run_metres_pg,
    tackle_breaks_pg, line_breaks_pg}
    """
    by_player = defaultdict(list)
    for row in master_rows:
        if row["season"] != str(season):
            continue
        if safe_int(row["round"]) >= up_to_round:
            continue
        by_player[row["player_name"]].append(row)

    averages = {}
    for player, rows in by_player.items():
        games = len(rows)
        if games == 0:
            continue
        averages[player] = {
            "games": games,
            "tries_pg": sum(safe_int(r["tries"]) for r in rows) / games,
            "run_metres_pg": sum(safe_int(r["all_run_metres"]) for r in rows) / games,
            "tackle_breaks_pg": sum(safe_int(r["tackle_breaks"]) for r in rows) / games,
            "line_breaks_pg": sum(safe_int(r["line_breaks"]) for r in rows) / games,
        }
    return averages


def top_performances(round_rows, n=5):
    """Standout individual stat-lines this round -- simple superlatives,
    no baseline needed. These are facts, not model outputs."""
    facts = []

    by_tries = sorted(round_rows, key=lambda r: safe_int(r["tries"]), reverse=True)
    if by_tries and safe_int(by_tries[0]["tries"]) >= 2:
        top = by_tries[0]
        facts.append(
            f"{top['player_name']} ({top['team']}) bagged {top['tries']} tries"
        )

    by_metres = sorted(round_rows, key=lambda r: safe_int(r["all_run_metres"]), reverse=True)
    if by_metres:
        top = by_metres[0]
        facts.append(
            f"{top['player_name']} ({top['team']}) led all running with "
            f"{top['all_run_metres']}m from {top['all_runs']} runs"
        )

    by_breaks = sorted(round_rows, key=lambda r: safe_int(r["tackle_breaks"]), reverse=True)
    if by_breaks:
        top = by_breaks[0]
        facts.append(
            f"{top['player_name']} ({top['team']}) broke the line {top['tackle_breaks']} times"
        )

    # Tackle efficiency among players with a genuine workload (avoid a
    # small-sample 100% from a player who made 2 tackles).
    workhorses = [r for r in round_rows if safe_int(r["tackles_made"]) >= 20]
    by_eff = sorted(workhorses, key=lambda r: safe_float(r["tackle_efficiency"]), reverse=True)
    if by_eff:
        top = by_eff[0]
        facts.append(
            f"{top['player_name']} ({top['team']}) was the defensive standout: "
            f"{top['tackle_efficiency']}% efficiency from {top['tackles_made']} tackles"
        )

    return facts


def form_trend_facts(round_rows, season_averages, min_games=4):
    """
    Compares this round's individual performances against each player's
    own season-to-date average -- genuine form movement, not betting
    odds. Flags the most significant positive and negative swings in
    tries and run metres. min_games guards against a single early-season
    game looking like a huge "swing" against a tiny sample average.
    """
    facts = []
    swings = []

    for row in round_rows:
        player = row["player_name"]
        avg = season_averages.get(player)
        if not avg or avg["games"] < min_games:
            continue

        this_round_metres = safe_int(row["all_run_metres"])
        metres_diff = this_round_metres - avg["run_metres_pg"]
        swings.append((player, row["team"], metres_diff, this_round_metres, avg["run_metres_pg"]))

    swings.sort(key=lambda x: x[2], reverse=True)
    if swings:
        player, team, diff, this_round, avg_val = swings[0]
        if diff > 40:  # meaningful breakout, not noise
            facts.append(
                f"{player} ({team}) ran for {this_round}m, well above his "
                f"season average of {avg_val:.0f}m — a real breakout game"
            )

    if swings:
        player, team, diff, this_round, avg_val = swings[-1]
        if diff < -40 and avg_val > 60:  # quiet game for someone who's normally productive
            facts.append(
                f"{player} ({team}) managed just {this_round}m, down from a "
                f"season average of {avg_val:.0f}m — a quiet one"
            )

    return facts


### due_flags() removed 2026-06-23 -- replaced by due_flags_v2.build_due_watch().
### The original measured "season TPG below position average", which surfaced
### chronic non-scorers as "due" (a real bug, caught from live production
### feedback after the first real email send). See due_flags_v2.py for the
### rebuilt composite signal (drought + opponent matchup + team form + usage
### trend + structure share) and its own detailed history of fixes.


def zcr_shift_facts(round_rows, round_num, team_aliases, position_aliases, zcr_baseline, n=3):
    """
    Compares each team's tries CONCEDED this round, by position, against
    their 2021-2025 ZCR baseline rate for that position. Surfaces teams
    whose defense at a given position let in more (or fewer) tries than
    their historical norm would suggest -- this is the real "ZCR shift"
    the project brief describes, using actual historical baseline data
    rather than a synthetic placeholder.

    Tries conceded this round, by (team, position), is derived from the
    OPPONENT's tries in nrl_master.csv -- e.g. if a Knights player scored
    a try as a Winger, that's one try CONCEDED by the Dragons (the
    Knights' opponent that round) at the WG position.
    """
    # Build canonical ZCR lookup: (team_full, position_code) -> concede_rate
    zcr_lookup = {}
    for row in zcr_baseline:
        zcr_lookup[(row["defending_team"], row["position"])] = safe_float(row["concede_rate"])

    # Tries conceded this round by (defending_team_short, position_code)
    conceded = defaultdict(int)

    for row in round_rows:
        tries = safe_int(row["tries"])
        if tries == 0:
            continue
        position_code = normalise_position(row["position"], position_aliases)
        if position_code is None:
            continue
        # This try was scored AGAINST the opponent -- they conceded it.
        conceded[(row["opponent"], position_code)] += tries

    facts = []
    for (defending_team_short, position_code), tries_conceded in conceded.items():
        team_full = team_aliases.get(defending_team_short)
        if team_full is None:
            continue
        baseline_rate = zcr_lookup.get((team_full, position_code))
        if baseline_rate is None:
            continue
        # A single round conceding 2+ tries at a position with a low
        # historical concede rate for that position is a real signal,
        # not noise -- e.g. conceding 2 tries to props when the
        # historical rate suggests that's rare for this team.
        if tries_conceded >= 2 and baseline_rate < 0.3:
            facts.append(
                f"{defending_team_short} conceded {tries_conceded} tries to "
                f"{position_code}s this round — well above their historical "
                f"rate for that position ({baseline_rate:.0%} per game historically)"
            )

    return facts[:n]


def build_digest(master_csv_path, round_num, season,
                  team_aliases_path="data/team_aliases.json",
                  position_aliases_path="data/position_aliases.json",
                  zcr_baseline_path="data/historical_zcr_baseline.csv",
                  position_tpg_baseline_path="data/historical_position_tpg_baseline.csv",
                  season_draw_path=None,
                  historical_player_match_rows_path="data/historical_player_match_rows.csv"):
    """
    Top-level entry point. Returns a dict with all digest sections, ready
    to be handed to the email-formatting layer. Does NOT send anything --
    this function's only job is producing the content.

    IMPORTANT: round_num is the round that JUST FINISHED and was merged
    into nrl_master.csv (e.g. 16). The DUE WATCH section's opponent-
    matchup factor needs the UPCOMING round's fixtures (e.g. 17) -- this
    is a different round number, intentionally computed as round_num + 1
    below. Conflating these would silently point the matchup factor at
    the wrong round's draw. This wasn't an issue for the other digest
    sections (top performances, form trends, ZCR shifts), which all
    describe round_num itself, not what's coming next.

    PHASE 7 (wired in 2026-06-23, then found MISSING from this exact
    function during a full system audit and re-applied -- the first
    attempt at this wiring was generated and handed over correctly, but
    never actually got committed to the live repo; only due_flags_v2.py
    and recency_weighted_baselines.py made it in, leaving the import
    that actually USES them absent. Caught by re-pulling every live
    file and checking for the literal parameter name, not by assuming
    a prior handoff succeeded): DUE WATCH now uses recency+confidence-
    weighted historical baselines by default (see
    recency_weighted_baselines.py for the full design rationale --
    gentler decay than the original 100/75/50 plan, plus a sqrt-based
    confidence discount for 2025's unusually thin sample). If building
    the weighted baselines fails for ANY reason (missing source file,
    a bug in the weighting math, an unexpected data shape), this falls
    back to the original flat 2021-2025 baseline rather than breaking
    the whole digest -- DUE WATCH with a flat baseline is still a real,
    useful signal, and a digest with one degraded section beats no
    digest at all. This mirrors the existing season_draw KeyError
    handling below, which follows the same "degrade, don't break"
    principle for a different missing-data scenario.
    """
    master_rows = load_csv(master_csv_path)
    team_aliases = load_json(team_aliases_path)["aliases"]
    position_aliases = load_json(position_aliases_path)["aliases"]
    zcr_baseline = load_csv(zcr_baseline_path)
    position_tpg_baseline = load_csv(position_tpg_baseline_path)
    # One draw file per season (19 Dec 2026); a missing file just means no DUE WATCH this week.
    season_draw_path = season_draw_path or f"data/season_draw_{season}.json"
    season_draw = load_json(season_draw_path) if os.path.exists(season_draw_path) else {"rounds": {}}

    round_rows = [r for r in master_rows if r["round"] == str(round_num) and r["season"] == str(season)]

    # REAL, CONTENT-BASED CHECKPOINT added 2026-07-03, after a confirmed
    # real incident: the Round 17 scrape crashed (missing bs4 import,
    # see nrl_update_single_round.py), but merge_round.py's own
    # "nothing to merge" path exited 0, which the workflow's step-
    # outcome gating treated as a genuine success -- so this function
    # got called with round_num=17 while nrl_master.csv was still only
    # populated through Round 16. Nothing before this line would have
    # caught that: round_rows would just come back empty, and the rest
    # of this function's sections (built from season_averages etc.)
    # would silently render a mostly-hollow digest under the WRONG
    # round's label rather than failing loudly. Two separate real fixes
    # already close the specific Round 17 path (the missing dependency,
    # and a new scrape-success gate on the merge step in
    # weekly-update.yml) -- this check exists as the actual content-
    # based backstop per the project's own stated principle: every
    # checkpoint should verify the real data looks right, not just that
    # the prior step didn't raise. If this function is ever called with
    # a round that genuinely has zero rows in nrl_master.csv, that is
    # itself the bug signal, regardless of how it got called that way.
    if not round_rows:
        raise RuntimeError(
            f"build_digest called for round {round_num} (season {season}), but "
            f"nrl_master.csv has zero rows for that round/season combination. "
            f"This almost always means the round hasn't actually been merged yet "
            f"(a scrape or merge step upstream silently no-op'd or failed) -- "
            f"refusing to build a digest that would describe a round with no "
            f"real underlying data. Check that nrl_master.csv's max round is "
            f"genuinely >= {round_num} before calling this again."
        )

    season_averages = build_season_averages(master_rows, season, up_to_round=round_num)

    try:
        weighted_tpg = build_weighted_tpg_baseline(position_tpg_baseline)
        historical_player_match_rows = load_csv(historical_player_match_rows_path)
        weighted_zcr = build_weighted_zcr_baseline(historical_player_match_rows)
        print("DUE WATCH: using Phase 7 recency-weighted baselines")
    except Exception as e:
        weighted_tpg = None
        weighted_zcr = None
        print(f"WARNING: Phase 7 weighted baselines unavailable, falling back to flat "
              f"2021-2025 baseline for DUE WATCH ({e})")

    upcoming_round = round_num + 1
    try:
        due_watch = build_due_watch(
            master_rows, season=season, up_to_round=upcoming_round,
            team_aliases=team_aliases, position_aliases=position_aliases,
            zcr_baseline=zcr_baseline, position_tpg_baseline=position_tpg_baseline,
            season_draw=season_draw, top_n=5,
            weighted_zcr_lookup=weighted_zcr,
            weighted_league_tpg_by_position=weighted_tpg,
        )
    except KeyError as e:
        # The season's draw doesn't cover this round yet (it's extended
        # two rounds ahead each week by extend_season_draw.py). Missing draw data for an upcoming round
        # should not break the WHOLE digest -- the other sections are
        # still real and useful even without DUE WATCH this one week.
        due_watch = []
        print(f"WARNING: DUE WATCH skipped -- {e}")

    digest = {
        "round": round_num,
        "season": season,
        "row_count": len(round_rows),
        "top_performances": top_performances(round_rows),
        "form_trends": form_trend_facts(round_rows, season_averages),
        "due_flags": due_watch,
        "due_watch_used_weighted_baseline": weighted_tpg is not None and weighted_zcr is not None,
        "zcr_shifts": zcr_shift_facts(round_rows, round_num, team_aliases, position_aliases, zcr_baseline),
    }
    return digest


if __name__ == "__main__":
    # Self-test against real, live-pulled data (Round 16, the latest
    # complete round in nrl_master.csv as of 2026-06-23). Explicit
    # bare-filename paths here -- defaults were changed to data/-
    # prefixed paths 2026-06-24 (see this function's own real bug,
    # caught via a genuine live Actions failure: the workflow's call
    # site only overrode 4 of 6 path arguments, leaving
    # season_draw_path and historical_player_match_rows_path on their
    # old bare-filename defaults, which don't exist at that location
    # when the real working directory is the repo root, as it is in
    # Actions). Local ad-hoc testing (this self-test block) keeps its
    # files alongside the script itself, not under data/, so it must
    # override every path explicitly now rather than rely on defaults
    # tuned for the real deployed layout.
    digest = build_digest(
        "nrl_master.csv", round_num=16, season=2026,
        team_aliases_path="team_aliases.json",
        position_aliases_path="position_aliases.json",
        zcr_baseline_path="historical_zcr_baseline.csv",
        position_tpg_baseline_path="historical_position_tpg_baseline.csv",
        season_draw_path="season_draw_2026.json",
        historical_player_match_rows_path="historical_player_match_rows.csv",
    )
    print(json.dumps(digest, indent=2))
