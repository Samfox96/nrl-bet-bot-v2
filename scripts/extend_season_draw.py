"""
extend_season_draw.py

Real, production script for season_draw_2026.json -- added 2026-06-25
after confirming a second real automation gap, structurally identical
to match_data_FINAL_fixed.csv's: this file genuinely needs to grow
week-on-week (every real consumer in the codebase -- due_flags_v2.py,
generate_predictions.py -- only ever READS it, nothing writes or
extends it), but it's been locked at rounds 17-18 with no real
mechanism to add future rounds.

Built from CONFIRMED real selectors (not guessed): an unplayed
fixture's real page text doesn't have a score or "FULL TIME" marker
(confirmed 2026-06-25 via Sam's real Round 19 capture -- the existing
.match--highlighted text for an unplayed match reads "FRIDAY 10TH
JULY\\nKick off:\\n8:00pm\\nhome Team\\nWests Tigers\\n10th\\nPosition\\n
away Team\\nWarriors\\n2nd\\nPosition" -- no score field exists yet,
confirming the existing MATCH_TEXT_PATTERN regex genuinely cannot be
reused here). Real fix: use the SIMPLER `.match.o-rounded-box` cards
instead, which show clean "Match: TeamA vs TeamB" text regardless of
whether the match has been played -- confirmed via the same real
Round 19 capture (all 7 real matches read correctly, e.g. "Match:
Wests Tigers vs Warriors"), and this is genuinely all
season_draw_2026.json needs (team pairings only, no scores).

REAL TEAM-NAME RESOLUTION: every real short name scraped (e.g.
"Wests Tigers", "Warriors") is resolved through team_aliases.json to
the full canonical form BEFORE writing, matching season_draw_2026.json's
own documented real convention (its own _comment field: "Team names
use FULL CANONICAL form... converted from short-form labels via
team_aliases.json, NOT hand-typed"). An unmapped name is a real, loud
failure here too -- never silently skipped or guessed, same discipline
as merge_match_results_backfill.py.

PER SEASON, AND PICKS UP A NEW SEASON BY ITSELF (19 Dec 2026): the draw
file is now data/season_draw_<season>.json (created if missing), so the
weekly job can look for next season's round 1 all summer without anyone
editing a file name. The page is read once (Selenium, as before) and parsed
by parse_draw_page(), a plain function the tests run on saved HTML. It also
keeps each match's kickoff time (the page's <time datetime="..."> UTC
stamp) as "kickoffs_utc", which season_status.py uses to tell when round 1
has been played. Safety checks:
  - Wrong season: before a new season's draw is published, nrl.com may
    show another season. If any match link (".../nrl-premiership/<year>/")
    or kickoff year names a different season, nothing is written. With
    --require-season-evidence (used for the new-season look-up) a page
    with no link or kickoff year at all is refused too.
  - Not published / not decided yet: with --quiet-if-unpublished (new
    season look-up) and for finals rounds, an empty page or "TBA"-style
    team names leave the file alone and exit 0 instead of going red.

Usage:
    python3 extend_season_draw.py --round 19 --season 2026
    python3 extend_season_draw.py --round 1 --season 2027 \\
        --quiet-if-unpublished --require-season-evidence
"""

import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import season_draw  # noqa: E402

MATCH_TEXT = re.compile(r"^\s*match:\s*(.+?)\s+vs?\.?\s+(.+?)\s*$", re.IGNORECASE)
SEASON_IN_LINK = re.compile(r"/nrl-premiership/(\d{4})/")


def load_team_aliases(path):
    import json
    with open(path) as f:
        return json.load(f)["aliases"]


def _utc_iso(value):
    from datetime import datetime, timezone
    try:
        dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_draw_page(page_html):
    """
    nrl.com draw page HTML -> {"fixtures": [(home, away, kickoff_utc or None)],
    "seasons_seen": set of years from match links and kickoff times}.
    Team names are as shown on the page (short form, e.g. "Warriors").
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(page_html, "html.parser")
    cards = soup.select(".match.o-rounded-box") or soup.select("div.match")
    fixtures, seen_pairs, seasons = [], set(), set()
    for card in cards:
        pair = None
        for h3 in card.find_all("h3"):
            m = MATCH_TEXT.match(h3.get_text(" ", strip=True))
            if m:
                pair = (m.group(1).strip(), m.group(2).strip())
                break
        if not pair or pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        time_el = card.find("time", attrs={"datetime": True})
        kickoff = _utc_iso(time_el["datetime"]) if time_el else None
        if kickoff:
            seasons.add(int(kickoff[:4]))
        for link in card.find_all("a", href=True):
            found = SEASON_IN_LINK.search(link["href"])
            if found:
                seasons.add(int(found.group(1)))
        fixtures.append((pair[0], pair[1], kickoff))
    return {"fixtures": fixtures, "seasons_seen": seasons}


def fetch_draw_page(round_num, season):
    """The draw page's HTML after its scripts have run (Selenium, as before)."""
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from webdriver_manager.chrome import ChromeDriverManager

    url = f"https://www.nrl.com/draw/?competition=111&season={season}&round={round_num}"
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    try:
        print(f"Fetching real draw page: {url}")
        driver.get(url)
        time.sleep(5)
        return driver.page_source
    finally:
        driver.quit()


def update_draw(draw, round_num, season, parsed, team_aliases, require_season_evidence=False,
                quiet_if_unpublished=False):
    """
    Pure logic: decide what to do with one parsed draw page.
    -> (exit_code, message, changed). Mutates `draw` only when it returns changed=True.
    """
    fixtures = parsed["fixtures"]
    finals = season_draw.finals_week(draw, round_num) is not None
    lenient = quiet_if_unpublished or finals
    what = f"round {round_num} of {season}"

    wrong = sorted(y for y in parsed["seasons_seen"] if y != season)
    if wrong:
        return 1 if not lenient else 0, (
            f"The page for {what} shows matches from {wrong} -- nrl.com probably hasn't published "
            f"the {season} draw yet. Not writing anything."), False
    if not fixtures:
        if lenient:
            return 0, f"No fixtures on the page for {what} yet (not published or not decided). Nothing to do.", False
        return 1, f"ERROR: zero real fixtures scraped for {what} -- not modifying the draw.", False
    if require_season_evidence and season not in parsed["seasons_seen"]:
        return 0, (f"The page for {what} has fixtures but no link or kickoff time saying which season they "
                   f"are from, so they are not trusted. Not writing anything."), False

    resolved, kickoffs, problems = [], [], []
    for home, away, kickoff in fixtures:
        h, a = team_aliases.get(home), team_aliases.get(away)
        if h is None:
            problems.append(f"Unmapped real home_team '{home}' -- add to team_aliases.json first.")
        if a is None:
            problems.append(f"Unmapped real away_team '{away}' -- add to team_aliases.json first.")
        if h and a:
            resolved.append([h, a])
            kickoffs.append(kickoff)
    if problems:
        if finals:
            return 0, (f"Finals {what} isn't decided yet ({len(problems)} team name(s) unknown, "
                       f"e.g. TBA). Nothing to do."), False
        return 1, "VALIDATION FAILED -- NOT modifying the draw.\n  - " + "\n  - ".join(problems), False

    entry = {"fixtures": resolved}
    if any(kickoffs):
        entry["kickoffs_utc"] = kickoffs
    key = str(round_num)
    if draw["rounds"].get(key) == entry:
        return 0, f"The draw already has {what} exactly as nrl.com shows it.", False
    note = "overwriting with" if key in draw["rounds"] else "adding"
    draw["rounds"][key] = entry
    return 0, f"Draw updated: {note} {what}, {len(resolved)} fixtures.", True


def main(argv=None, fetch=fetch_draw_page):
    parser = argparse.ArgumentParser()
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--season", type=int, required=True)
    parser.add_argument("--season-draw", type=str, default=None,
                        help="default: data/season_draw_<season>.json (created if missing)")
    parser.add_argument("--data-dir", type=str, default=str(season_draw.DATA_DIR))
    parser.add_argument("--team-aliases", type=str, default="data/team_aliases.json")
    parser.add_argument("--quiet-if-unpublished", action="store_true",
                        help="an empty or wrong-season page is not an error (new-season look-up)")
    parser.add_argument("--require-season-evidence", action="store_true",
                        help="only trust fixtures whose links or kickoff times name this season")
    args = parser.parse_args(argv)

    import json
    team_aliases = load_team_aliases(args.team_aliases)
    path = args.season_draw or str(season_draw.draw_path(args.season, args.data_dir))
    if os.path.exists(path):
        with open(path) as f:
            draw = json.load(f)
        draw.setdefault("rounds", {})
    else:
        draw = season_draw.empty_draw(args.season)

    parsed = parse_draw_page(fetch(args.round, args.season))
    print(f"Fixtures found on the page: {len(parsed['fixtures'])}; seasons named: {sorted(parsed['seasons_seen'])}")
    code, message, changed = update_draw(
        draw, args.round, args.season, parsed, team_aliases,
        require_season_evidence=args.require_season_evidence,
        quiet_if_unpublished=args.quiet_if_unpublished,
    )
    print(message)
    if changed:
        with open(path, "w") as f:
            json.dump(draw, f, indent=2)
            f.write("\n")
        print(f"Saved {path}. Rounds now covered: {sorted(draw['rounds'], key=int)}")
    return code


if __name__ == "__main__":
    sys.exit(main())
