# 10. Shut the door: make this repo private

**Today anyone can open this repo.** Sam chose "Shut the door" to end that: one GitHub setting that hides the files, their old versions and the run logs together. **Not switched yet.** Do the three parts in order.

| What a stranger can open today | How much |
|---|---|
| Weekly picks with prices | 40 picks, 2 rounds |
| The bot's chances against the bookies | 1,665 try-scorer comparisons, 2 rounds |
| Run logs | Each Thursday run prints its picks |
| Player stats and match results | 37,030 player rows, 1,254 matches |
| Old versions | Everything ever saved, even if deleted since |

(Counted 25 Dec 2026.) Two things it can't undo: copies people already took, and any public fork (another account's copy), which stays public.

## Part 1. Studio OS gets a read-only key

Without it, the BetBot app keeps its last saved picks and stops updating. Watch for the quiet failure: a key that can read the runs but not the files still shows a green run, listing only `runs`.

**Claude, in the studio-os repo first:** in `nrl-summary.yml`, use a secret called `NRL_READ_TOKEN` in place of the job's own `GITHUB_TOKEN`, falling back to that one when it isn't set, with whitespace stripped (`tr -d '[:space:]'`). `scripts/nrl/run.mjs` already sends whichever token it's given. Also make it fail when a private repo's files can't be read: a "not found" there counts as "not saved yet" and is skipped quietly.

**Then Sam, on github.com in a browser (3 minutes):**

1. Tap your profile picture → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. Token name: `BetBot read only`. Expiration: 1 year.
3. Repository access: **Only select repositories** → **nrl-bet-bot-v2**.
4. Repository permissions: **Contents: Read-only** and **Actions: Read-only**. Nothing else.
5. **Generate token**, then copy it. GitHub shows it once.
6. Open **studio-os → Settings → Secrets and variables → Actions → New repository secret**. Name: `NRL_READ_TOKEN`. Paste the token → **Add secret**.

## Part 2. The run minutes

A public repo runs free. A private one spends the same monthly minutes as studio-os and Sam's other private repos: 3,000 on GitHub Pro (not the 2,000 on the card). **December's ran out on 23 December**, so switch on or after **1 January**.

| A five-week month | At least | At most |
|---|---|---|
| Off-season | 30 | 175 |
| In season, 9 matches a round | 140 | 1,035 |

The real figure is somewhere between: how long each job takes isn't recorded here. "At most" means every job ran until its time limit. Runs started by hand are extra (Backfill rounds: up to 170 minutes each). `python3 scripts/run_minutes.py` works this out again from the current schedules.

**What changes:** if the shared minutes and Sam's own budget run out in season, the bot stops until the 1st and can miss a round's picks. After the first full month in season, check the real number at GitHub → **Settings → Billing and licensing → Usage**.

## Part 3. The switch (Sam, 2 minutes)

1. Open **github.com/Samfox96/nrl-bet-bot-v2** in a browser → **Settings** → **General**.
2. Scroll to the bottom, **Danger Zone** → **Change visibility** → **Change to private**, and follow the prompts.
3. **Check the door is shut:** open the same address in a private browsing tab, signed out. "Page not found" means it worked.
4. **Check the app still updates:** **studio-os → Actions → NRL BetBot summary → Run workflow**, tick **dry run**. Open the run's log. It should list `picks_history`, `backtest`, `ledger`, `runs` and `trends` (and `picks` too, once the season's first picks file exists), and say "Reading the bot's files with NRL_READ_TOKEN". If it's red, anything is missing, or it says the secret "isn't set", the key is wrong. (Testing the key before the switch proves nothing: anyone can read the files then.)
5. Tell Claude it's done, so the guide can say "private".

**To undo it:** the same setting, **Change to public**. That shows everything again.

## What else touches this repo

| Thing | After the switch |
|---|---|
| The bot's own jobs, saving files and opening issues | Carry on: GitHub gives each run its own key |
| The Engineer and the Merge button | Should carry on: their keys were made for this repo by name |
| Kickoff triggers (cron-job.org) | Should carry on: the key needs Actions read and write on this repo. Check that a **Team List Polling** run appears before the first match of 2027 |
| "Open the run" links in the BetBot app | Work for Sam; invited viewers get "not found" |
