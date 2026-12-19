"""
validate_round.py
==================
Phase 3 automation gatekeeper.

Takes a freshly-scraped nrl_round_X_new.csv and decides whether it's safe
to auto-merge into data/nrl_master.csv, or whether it needs human review.

Exit code 0  = PASSED, safe to merge (caller proceeds with merge)
Exit code 1  = FAILED, do NOT merge (caller opens an issue / flags for review)

This mirrors the validation checklist already documented in STATUS.md:
- Row count sanity (no empty/near-empty scrape)
- Zero unmapped team names
- Zero duplicate (player, team, round, season) rows
- Team coverage matches the season's draw or bye list exactly (finals: team count)
- No team has a suspiciously low row count (partial scrape per team)
- Round number in the data matches the round we asked for

Never silently merges on failure. Never assumes "no news is good news."
"""

import sys
import json
import pandas as pd
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"

MIN_ROWS_PER_TEAM = 10  # a full team sheet is ~17 players; <10 suggests partial scrape

# Which teams should play a round now comes from scripts/season_draw.py, per
# season (19 Dec 2026): the season's draw first, then a hand-made bye list
# (only 2026 has one: scripts/bye_schedule_2026.json), then for finals rounds
# just how many teams play (8, 4, 4, 2 -- which ones depends on the ladder).
# Before this, a 17-team list and the 2026 bye list were written in here, so
# 2027 (18 teams, Perth Bears) would have failed every round.
import season_draw  # noqa: E402  (scripts/ is on sys.path when run as a script)


def load_aliases():
    with open(DATA_DIR / "team_aliases.json") as f:
        return json.load(f)["aliases"]


def normalize_team(name, aliases):
    return aliases.get(name, None)


def validate(new_csv_path, expected_round, season=None, data_dir=None, scripts_dir=None):
    """season: taken from the file's own season column when not given."""
    failures = []
    warnings = []

    if not Path(new_csv_path).exists():
        return False, [f"File not found: {new_csv_path}"], []

    df = pd.read_csv(new_csv_path)

    # --- 1. Basic emptiness check ---
    if len(df) == 0:
        return False, ["Scrape produced zero rows. Aborting — nothing to validate."], []

    # --- 2. Round number consistency ---
    rounds_present = set(df["round"].unique())
    if rounds_present != {expected_round}:
        failures.append(
            f"Round mismatch: expected only round {expected_round}, "
            f"found rounds {sorted(rounds_present)} in the data."
        )

    # --- 3. Team name normalization check ---
    aliases = load_aliases()
    raw_teams = set(df["team"].unique())
    unmapped = [t for t in raw_teams if normalize_team(t, aliases) is None]
    if unmapped:
        failures.append(f"Unmapped team names found (not in team_aliases.json): {unmapped}")

    canonical_teams_present = {normalize_team(t, aliases) for t in raw_teams if normalize_team(t, aliases)}

    # --- 4. Duplicate check ---
    dup_subset = ["player_name", "team", "round", "season"]
    dupes = df[df.duplicated(subset=dup_subset, keep=False)]
    if len(dupes) > 0:
        failures.append(
            f"Found {len(dupes)} duplicate rows on {dup_subset}. "
            f"Example: {dupes[dup_subset].iloc[0].to_dict()}"
        )

    # --- 5. Team coverage check (per season: draw, bye list, or finals count) ---
    if season is None:
        seasons_present = set(pd.to_numeric(df["season"], errors="coerce").dropna().astype(int))
        if len(seasons_present) == 1:
            season = seasons_present.pop()
        else:
            failures.append(f"Expected one season in the file, found {sorted(seasons_present)}.")
    expectation = None
    if season is not None:
        expectation = season_draw.expected_round(
            season, expected_round,
            data_dir=data_dir or DATA_DIR,
            scripts_dir=scripts_dir or season_draw.SCRIPTS_DIR,
        )
    if season is not None and expectation is None:
        failures.append(
            f"No validation rule exists for round {expected_round} of {season} -- it isn't in "
            f"the {season} draw (data/season_draw_{season}.json), there is no bye list for it, "
            f"and it isn't one of the four finals rounds. Refusing to guess at validity."
        )
    elif expectation is not None and expectation["teams"] is not None:
        expected_playing = expectation["teams"]
        missing_teams = expected_playing - canonical_teams_present
        unexpected_teams = canonical_teams_present - expected_playing
        if missing_teams:
            failures.append(
                f"Missing data for teams expected to play in round {expected_round} "
                f"(per {expectation['source']}): {sorted(missing_teams)}"
            )
        if unexpected_teams:
            failures.append(
                f"Data present for teams not expected to play in round {expected_round} "
                f"(per {expectation['source']}): {sorted(unexpected_teams)}. Either the draw/bye "
                f"list is wrong or the scrape pulled in the wrong round."
            )
    elif expectation is not None:
        # Finals: which teams survive is ladder-dependent, so we can only
        # check how MANY teams played, not which ones by name. The
        # unmapped-name check (#3) above already catches a genuinely bogus
        # team value; this catches a partial or wrong-round finals scrape.
        expected_count = expectation["team_count"]
        if len(canonical_teams_present) != expected_count:
            failures.append(
                f"Round {expected_round} is a finals round expected to have "
                f"{expected_count} teams playing, but {len(canonical_teams_present)} "
                f"teams were found in the data: {sorted(canonical_teams_present)}."
            )

    # --- 6. Per-team row count sanity (partial scrape detection) ---
    for raw_team in raw_teams:
        canon = normalize_team(raw_team, aliases)
        team_rows = len(df[df["team"] == raw_team])
        if team_rows < MIN_ROWS_PER_TEAM:
            warnings.append(
                f"Team '{canon or raw_team}' has only {team_rows} rows "
                f"(expected ~13-20 for a full squad sheet) — possible partial scrape."
            )

    # Row-count warnings are downgraded to failures if there are multiple,
    # since one short-staffed bench is plausible but several is a scrape problem.
    if len(warnings) >= 2:
        failures.append(
            f"{len(warnings)} teams have suspiciously low row counts — "
            f"this pattern suggests a systemic scrape failure, not individual short benches."
        )

    passed = len(failures) == 0
    return passed, failures, warnings


def main():
    if len(sys.argv) not in (3, 4):
        print("Usage: validate_round.py <path_to_new_csv> <expected_round_number> [season]")
        sys.exit(2)

    csv_path = sys.argv[1]
    expected_round = int(sys.argv[2])
    season = int(sys.argv[3]) if len(sys.argv) == 4 else None

    passed, failures, warnings = validate(csv_path, expected_round, season=season)

    print(f"\n{'='*60}")
    print(f"VALIDATION REPORT — Round {expected_round}")
    print(f"{'='*60}\n")

    if warnings:
        print("WARNINGS (did not block merge, but worth a look):")
        for w in warnings:
            print(f"  - {w}")
        print()

    if passed:
        print("RESULT: PASSED — safe to auto-merge.\n")
        sys.exit(0)
    else:
        print("RESULT: FAILED — merge blocked. Human review required.\n")
        print("Failures:")
        for f in failures:
            print(f"  - {f}")
        print()
        sys.exit(1)


if __name__ == "__main__":
    main()
