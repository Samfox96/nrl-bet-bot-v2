"""
schedule_kickoff_triggers.py
==============================
Replaces Job B's unreliable hourly GitHub Actions cron with precise,
per-match triggers fired by cron-job.org.

Why this exists: GitHub's native `schedule:` cron is well-documented to be
imprecise for shared-runner workflows -- confirmed both by official sources
(queueing delays, worst at the top of the hour) and by Sam's own observed
real gaps (1h, 3h, 3h, 5h between supposedly-hourly runs, 2026-06-22). For
catching late lineup changes "within 1 hour of kickoff," that imprecision
defeats the purpose.

This script runs ONCE PER WEEK (triggered by a normal, imprecise GitHub
cron is fine here -- "sometime Tuesday/Wednesday" is an acceptable window
for *creating* next week's exact triggers; only the actual trigger moment
itself needs precision). It:

  1. Reuses Job B's already-tested discovery + kickoff-extraction logic to
     find the current round's matches and their exact AEST kickoff times.
  2. For each match, creates ONE cron-job.org scheduled job via their REST
     API, set to fire exactly 1 hour before that match's kickoff.
  3. Each cron-job.org job's action is an HTTP POST to GitHub's
     workflow_dispatch endpoint for team-list-polling.yml -- so at the
     precise moment, cron-job.org (not GitHub's congested scheduler) is
     what triggers Job B.

Credentials: both CRONJOB_API_KEY and a GitHub PAT with Actions:
read-and-write (here: GH_DISPATCH_TOKEN) are read from environment
variables -- set as GitHub Actions repository secrets, never hardcoded or
passed as plain arguments. See README/PROJECT_BRIEF for the exact secret
names configured in the repo (CRONJOB_API_KEY, WORKFLOW_DISPATCH_TOKEN).

NOT YET LIVE-TESTED. Built against real, documented APIs (cron-job.org's
official REST API docs and GitHub's official REST API docs, both fetched
and read directly -- not assumed), but the actual end-to-end chain (real
API call -> real scheduled job -> real fire -> real workflow_dispatch ->
real Job B run) has not yet been exercised. Follow the same test plan used
for every other piece of this project: verify with one near-future test
job before trusting this with real match data.
"""

import os
import sys
import time
import json
import argparse
import requests
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).parent))
from find_team_list_url import find_latest_team_list_url
from parse_draw_link_text import extract_kickoffs_from_html

CRONJOB_API_BASE = "https://api.cron-job.org"
GITHUB_API_BASE = "https://api.github.com"
GITHUB_OWNER = "Samfox96"
GITHUB_REPO = "nrl-bet-bot-v2"
TARGET_WORKFLOW_FILE = "team-list-polling.yml"
HOURS_BEFORE_KICKOFF = 1
# kickoff_aest is always UTC+10. The triggers are booked in Sydney time, which is UTC+11 in daylight saving
# (rounds 1-5 or so), so without converting they fired two hours before kickoff, not one.
AEST = timezone(timedelta(hours=10))
SYDNEY = ZoneInfo("Australia/Sydney")
TEAM_ALIASES_PATH = Path(__file__).resolve().parent.parent / "data" / "team_aliases.json"

REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def trigger_time(kickoff_aest):
    """When to fire, as a Sydney time with its timezone: HOURS_BEFORE_KICKOFF before kickoff."""
    return (kickoff_aest.replace(tzinfo=AEST) - timedelta(hours=HOURS_BEFORE_KICKOFF)).astimezone(SYDNEY)


def full_team_names(kickoffs, aliases_path=TEAM_ALIASES_PATH):
    """The team-list page gives short names ("Knights"); the saved predictions use full ones."""
    with open(aliases_path) as f:
        aliases = json.load(f)["aliases"]
    return [{**k, "home_team": aliases.get(k["home_team"], k["home_team"]),
             "away_team": aliases.get(k["away_team"], k["away_team"])} for k in kickoffs]


def get_required_env(name):
    value = os.environ.get(name)
    if not value:
        print(f"ERROR: required environment variable {name} is not set. "
              f"This must be supplied as a GitHub Actions secret, never hardcoded.")
        sys.exit(1)
    return value


def token_problem(github_token):
    """Why the triggers couldn't start a run with this key, or None. An expired key is only refused at kickoff, on
    cron-job.org, where nobody sees it, so ask GitHub now and let this run go red instead."""
    try:
        r = requests.get(
            f"{GITHUB_API_BASE}/repos/{GITHUB_OWNER}/{GITHUB_REPO}/actions/workflows/{TARGET_WORKFLOW_FILE}",
            headers={"Authorization": f"Bearer {github_token}", "Accept": "application/vnd.github+json"}, timeout=30)
    except requests.RequestException as e:
        print(f"WARNING: couldn't check WORKFLOW_DISPATCH_TOKEN ({e}). Carrying on.")
        return None
    if r.status_code in (401, 404):
        return f"GitHub refused WORKFLOW_DISPATCH_TOKEN (HTTP {r.status_code}). It has probably expired."
    return None


def fetch_current_round_kickoffs():
    """
    Reuses Job B's existing, already-tested discovery logic: fetch the
    team-lists topic listing page, find the latest published round's
    article, fetch that article, extract every match's kickoff time.

    Returns (round_num, list_of_kickoff_dicts) where each dict has
    'home_team', 'away_team', 'kickoff_aest' (a datetime).
    """
    listing_resp = requests.get(
        "https://www.nrl.com/news/topic/team-lists/",
        headers=REQUEST_HEADERS, timeout=30
    )
    listing_resp.raise_for_status()

    discovery = find_latest_team_list_url(listing_resp.text)
    if discovery is None:
        print("No team-list article found on the listing page.")
        return None, []

    round_num, url = discovery
    print(f"Found round {round_num} team-list article: {url}")

    page_resp = requests.get(url, headers=REQUEST_HEADERS, timeout=30)
    page_resp.raise_for_status()

    kickoffs = full_team_names(extract_kickoffs_from_html(page_resp.text))
    print(f"Extracted {len(kickoffs)} kickoff times for round {round_num}.")

    return round_num, kickoffs


def create_cronjob_trigger(api_key, github_token, round_num, match, trigger_dt, season=None):
    """
    Creates one cron-job.org scheduled job that will fire a single POST to
    GitHub's workflow_dispatch endpoint at the given AEST datetime.

    Per cron-job.org's documented schedule format, each of hours/minutes/
    mdays/months/wdays is a list -- a single-element list pins it to that
    exact value, making this effectively a one-time trigger (it would only
    repeat if the same hour/minute/day/month combination ever recurred,
    which for a specific date does not happen again for a full year).
    """
    dispatch_url = (
        f"{GITHUB_API_BASE}/repos/{GITHUB_OWNER}/{GITHUB_REPO}"
        f"/actions/workflows/{TARGET_WORKFLOW_FILE}/dispatches"
    )

    job_title = (
        f"R{round_num} kickoff trigger: "
        f"{match['home_team']} v {match['away_team']} ({trigger_dt.strftime('%a %H:%M')})"
    )

    payload = {
        "job": {
            "title": job_title[:128],  # cron-job.org may cap title length; truncate defensively
            "url": dispatch_url,
            "enabled": True,
            "saveResponses": True,
            "requestMethod": 1,  # POST, per cron-job.org's RequestMethod enum
            "schedule": {
                "timezone": "Australia/Sydney",
                "expiresAt": 0,
                "hours": [trigger_dt.hour],
                "minutes": [trigger_dt.minute],
                "mdays": [trigger_dt.day],
                "months": [trigger_dt.month],
                "wdays": [-1],  # not used for date-pinning; every weekday allowed
            },
            "extendedData": {
                "headers": {
                    "Authorization": f"Bearer {github_token}",
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28",
                },
                "body": json.dumps({
                    "ref": "main",
                    "inputs": {
                        # Passed to team-list-polling.yml's closing odds
                        # capture step (capture_closing_odds.py, Stage 4
                        # CLV capture, added 2026-07-04). Canonical team
                        # names so capture_closing_odds.py can pass them
                        # straight to resolve_event_for_fixture().
                        "fixture": f"{match['home_team']} v {match['away_team']}",
                        "round": str(round_num),
                        # The match's own year (an NRL season never crosses
                        # New Year), so a new season needs no edit here.
                        "season": str(season or match["kickoff_aest"].year),
                    },
                }),
            },
        }
    }

    response = requests.put(
        f"{CRONJOB_API_BASE}/jobs",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=30,
    )

    # Safety net beyond the fixed inter-call delay: if we still hit the
    # rate limit (e.g. due to request latency variance), wait out a full
    # minute window and retry once rather than silently losing this
    # match's trigger. One retry is enough given the fixed delay between
    # calls already keeps us comfortably under the limit in normal cases.
    if response.status_code == 429:
        print(f"  Rate limited creating trigger for {match['home_team']} v "
              f"{match['away_team']} -- waiting 60s and retrying once.")
        time.sleep(60)
        response = requests.put(
            f"{CRONJOB_API_BASE}/jobs",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=30,
        )

    if response.status_code == 200:
        job_id = response.json().get("jobId")
        print(f"  Created cron-job.org job {job_id}: {job_title}")
        return job_id
    else:
        print(f"  FAILED to create trigger for {match['home_team']} v {match['away_team']}: "
              f"HTTP {response.status_code} -- {response.text}")
        return None


def list_existing_job_titles(api_key):
    """
    Real idempotency check, added 2026-06-25 after a confirmed real bug:
    schedule-kickoffs.yml runs this script on BOTH Tuesday and Wednesday
    (the Wednesday run is a deliberate "second chance in case Tuesday's
    list isn't out yet") -- but with no check for already-existing jobs,
    a successful Tuesday run was blindly duplicated by Wednesday's run
    every single week, confirmed via a real cron-job.org screenshot
    showing all 8 Round 17 triggers present TWICE (16 real jobs, exact
    duplicate titles/times). This would keep compounding indefinitely --
    Round 18 would add its own duplicate pair on top, etc.

    Real, confirmed-via-cron-job.org's-own-docs endpoint: GET /jobs,
    rate limit 5/sec (no special handling needed for one call). Returns
    a real set of every existing job's exact title string, since this
    script's own job titles are fully deterministic (round + matchup +
    day/time, no random component) -- an exact title match means "this
    exact trigger already exists," safe to skip recreating.
    """
    resp = requests.get(
        f"{CRONJOB_API_BASE}/jobs",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    return {job["title"] for job in data.get("jobs", [])}


def main():
    parser = argparse.ArgumentParser(
        description="Schedule precise per-match kickoff triggers via cron-job.org."
    )
    parser.add_argument("--dry-run", action="store_true",
                         help="Print what would be created without calling cron-job.org's API.")
    args = parser.parse_args()

    cronjob_api_key = get_required_env("CRONJOB_API_KEY")
    github_token = get_required_env("WORKFLOW_DISPATCH_TOKEN")

    round_num, kickoffs = fetch_current_round_kickoffs()
    if not kickoffs:
        print("No kickoffs found -- nothing to schedule this run.")
        sys.exit(0)

    problem = token_problem(github_token)
    if problem:
        print(f"::error::{problem} No team changes or closing prices will be saved until it is replaced.")
        sys.exit(1)

    # Real idempotency check -- fetched ONCE before the loop, not
    # per-match, since the real job list doesn't change mid-run and
    # re-fetching per match would multiply real API calls for no benefit.
    existing_titles = set()
    if not args.dry_run:
        try:
            existing_titles = list_existing_job_titles(cronjob_api_key)
            print(f"Real existing cron-job.org jobs found: {len(existing_titles)}")
        except Exception as e:
            print(f"WARNING: could not fetch real existing job list ({e}) -- "
                  f"proceeding WITHOUT duplicate protection this run. "
                  f"Check cron-job.org manually afterward for real duplicates.")

    now = datetime.now(timezone.utc)
    created_count = 0
    skipped_duplicate_count = 0

    for match in kickoffs:
        trigger_dt = trigger_time(match["kickoff_aest"])

        if trigger_dt < now:
            print(f"Skipping {match['home_team']} v {match['away_team']}: "
                  f"trigger time {trigger_dt} is already in the past.")
            continue

        job_title = (
            f"R{round_num} kickoff trigger: "
            f"{match['home_team']} v {match['away_team']} ({trigger_dt.strftime('%a %H:%M')})"
        )[:128]

        if job_title in existing_titles:
            print(f"Real SKIP (already exists): {job_title}")
            skipped_duplicate_count += 1
            continue

        if args.dry_run:
            print(f"[DRY RUN] Would schedule trigger for "
                  f"{match['home_team']} v {match['away_team']} at {trigger_dt} "
                  f"(kickoff {match['kickoff_aest']})")
            created_count += 1
            continue

        job_id = create_cronjob_trigger(
            cronjob_api_key, github_token, round_num, match, trigger_dt,
            season=match["kickoff_aest"].year,
        )
        if job_id:
            created_count += 1

        # cron-job.org's job-creation rate limit is TWO separate caps:
        # 1 request/second AND 5 requests/minute. A 2-second delay only
        # respects the per-second cap -- for a round with 8 matches, the
        # 6th call still lands inside the same 60-second window and gets
        # rejected with HTTP 429. CONFIRMED via a real run (2026-06-23):
        # exactly the 6th, 7th, and 8th calls failed with 429, matching
        # this exact math (5 succeeded within one minute, then 3 more
        # arrived too soon). Fixed by spacing calls 13 seconds apart,
        # comfortably under 5/minute (12s would be the exact limit; 13s
        # leaves margin for request latency).
        time.sleep(13)

    print(f"\nDone. {created_count}/{len(kickoffs)} triggers "
          f"{'would be ' if args.dry_run else ''}created for round {round_num} "
          f"({skipped_duplicate_count} real duplicate(s) skipped).")


if __name__ == "__main__":
    main()
