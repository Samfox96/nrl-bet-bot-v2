# Changes waiting to be applied (26 Dec 2026)

The Engineer can't edit workflow files or the studio-os repo, so these are ready for a Claude session to apply. **None is live yet.** Delete each file here once it's in.

| File | Apply in | What it does |
|---|---|---|
| `studio-os-nrl-read-token.patch` | studio-os | The BetBot summary reads this repo with `NRL_READ_TOKEN` (whitespace stripped, falling back to the job's own key), and goes red when files can't be read |
| `team-list-polling.patch` | this repo | Lets the kickoff triggers start a run, and saves the closing prices. **Needed before 28 Feb 2027** |
| `studio-os-extra-markets-card.sql` | studio-os, as a migration | The "2+ tries / winner with margin" decision card, unless one already exists |

To apply a patch, from the top of the repo it belongs to: `git apply <path to the patch>`. Then run that repo's checks.

**Order for going private:** the studio-os patch, then the `NRL_READ_TOKEN` secret, then the switch.

## What was checked

- **studio-os patch**, made against studio-os `c4f43ce`: the updated `run.test.mjs` passes (12 tests, on a small stand-in for vitest, so run `npm test` there). The workflow step was run with a padded, an empty and a blank token. Not run on GitHub or with a real key.
- **Polling patch**: its closing-price and save steps were run on a copy of this repo with made-up prices. Not run on GitHub.
- **SQL**: run on a throwaway database after all of studio-os's migrations at `c4f43ce`; it makes one card. The database suite's own checks were not run (pgTAP isn't installed here).

## The dry-run step in "Shut the door" (part 3, step 4)

The summary was run in dry-run mode against this repo's real files, with GitHub played by a stand-in. The guide's list is right for now: the log shows `picks_history`, `backtest`, `ledger`, `runs` and `trends`.

The guide is on the "shut the door" branch, not this one, so make these three edits once both are merged:

1. Step 4: add that `picks` is listed too once the season's first picks file exists.
2. Step 4: after the patch, the log also says which key it used. It should say "Reading the bot's files with NRL_READ_TOKEN". If it says the secret "isn't set", part 1 isn't finished.
3. Part 1: before the patch, a key with no access at all already turns the run red. The quiet failure is a key that can read the runs but not the files: the run stays green and lists only `runs`.
