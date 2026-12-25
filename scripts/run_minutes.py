"""How many GitHub run minutes would the bot use if this repo were private?

A public repo runs free. A private one spends the account's monthly minutes, which all of Sam's private repos
share. How long each job really takes isn't recorded in the repo, so this gives the two ends it must fall between:
  least: every job counts as one minute (GitHub rounds each job up to a whole minute)
  most:  every job runs until its own time limit stops it
Schedules, jobs and limits are read from .github/workflows, so the answer follows any change there.
Not counted: runs started by hand, such as Backfill rounds.

Run: python3 scripts/run_minutes.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import season_draw  # noqa: E402

WORKFLOWS = Path(__file__).resolve().parent.parent / ".github" / "workflows"
KICKOFF_WORKFLOW = "team-list-polling.yml"  # cron-job.org also starts this one before every match
SEASON_JOB = "season"  # the short job that always runs first and decides whether the rest do
WEEKS = 5  # the busiest month has five of any weekday
ALLOWANCE = 3000  # GitHub Pro, a month, shared by every private repo (Studio OS ADR-104)
GITHUB_LIMIT = 360  # what a job gets when it sets no limit of its own


def read_workflow(text):
    """(weekly starts, {job: time limit}) from a workflow file, without needing a YAML library."""
    schedules = re.findall(r"^\s*- cron: ['\"]\d+ \d+ \* \* ([0-7](?:,[0-7])*)['\"]", text, re.M)
    if len(schedules) != len(re.findall(r"^\s*- cron:", text, re.M)):
        raise ValueError("A schedule isn't once a day on named weekdays, so this can't count it")
    starts = sum(len(days.split(",")) for days in schedules)
    jobs, job = {}, None
    for line in text.split("\njobs:", 1)[-1].splitlines():
        if m := re.match(r"  ([\w-]+):\s*(#.*)?$", line):
            job = m.group(1)
            jobs[job] = GITHUB_LIMIT
        elif job and (m := re.match(r"    timeout-minutes: (\d+)", line)):
            jobs[job] = int(m.group(1))
    return starts, jobs


def week(workflows, matches):
    """(least, most) minutes in one week. matches=0 means the off-season."""
    least = most = 0
    for name, text in workflows.items():
        starts, jobs = read_workflow(text)
        if matches and name == KICKOFF_WORKFLOW:
            starts += matches
        skipped = "off-season" if matches else None
        for job, limit in jobs.items():
            runs = job != skipped if matches else job in (SEASON_JOB, "off-season")
            if runs:
                least += starts
                most += starts * limit
    return least, most


def matches_a_round(data_dir=season_draw.DATA_DIR):
    """The most matches in any round of the newest draw."""
    seasons = season_draw.draw_seasons(data_dir)
    rounds = season_draw.load_draw(max(seasons), data_dir)["rounds"] if seasons else {}
    return max((len(r.get("fixtures", [])) for r in rounds.values()), default=0) or 8


def main():
    workflows = {p.name: p.read_text(encoding="utf-8") for p in sorted(WORKFLOWS.glob("*.yml"))}
    matches = matches_a_round()
    print(f"A month of {WEEKS} weeks, against {ALLOWANCE} shared minutes:")
    for label, n in ((f"In season ({matches} matches a round)", matches), ("Off-season", 0)):
        least, most = (WEEKS * m for m in week(workflows, n))
        print(f"  {label}: at least {least}, at most {most} ({100 * most / ALLOWANCE:.0f}% of the allowance)")


if __name__ == "__main__":
    main()
