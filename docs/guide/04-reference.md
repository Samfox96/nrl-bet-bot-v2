# 4. Reference

## Weekly schedule (Sydney time, in season; one hour later in daylight saving)

| When | Workflow (GitHub → Actions) | Does |
|---|---|---|
| Tue ~4:10 pm | Team List Polling (Job B) | First team lists of the round |
| Wed and Thu ~6:17 am | Schedule Kickoff Triggers | Books a trigger 1 hour before each match (cron-job.org) |
| Thu ~6 am | Weekly NRL Round Update | Last round's stats and results: scrape, check, merge; scores the picks; heartbeat |
| Thu ~9 am | Weekly NRL Predictions | Predictions, picks file, email digest |
| 1 h before each kickoff | Team List Polling (triggered) | Late team changes and closing prices (closing prices start once the [waiting change](../handover/README.md) is applied) |
| Thu and Fri ~10:37 am | Studio OS: NRL summary | Reads the public files into the BetBot app |
| Any time | Backfill rounds | Manual catch-up for a range of rounds |

Off-season, every job skips quietly. From 1 Feb, the weekly update goes **red on purpose** if next season's draw still isn't in.

## Key files (`data/`)

| File | What it is |
|---|---|
| `weekly_picks.json` | This week's top 20 picks (feeds the app) |
| `picks_history/` | Every week's picks and prices, scored once results are in |
| `predictions_current.json`, `predictions_history/` | Each round's predictions, kept unchanged |
| `predictions_history/extra_markets_check.json` | The one-off check on whether "2+ tries" is really priced (appears around 2027 round 1) |
| `closing_odds/` | Sportsbet's try-scorer prices an hour before each match, one file a round (none yet) |
| `accuracy_ledger.json` | How each scored round went, and whether prices moved our way after we picked |
| `backtest_2026.json` | The no-money replay of 2026 |
| `nrl_master.csv`, `match_data_FINAL_fixed.csv` | Player stats (2026) and match results (2021–2026) |
| `season_draw_<year>.json` | Each season's draw, picked up by itself |
| `manual_notes.json` | Openly declared manual adjustments |

## Numbers

| Thing | Value |
|---|---|
| Picks shown in the app | Top 8 of the 20 in the file |
| Markets | Anytime try scorer, match winner, home team on the points line |
| Lowest try-scorer chance shown | 3% |
| Staking (advisory) | Quarter Kelly, 5% cap per bet, 20% per round |
| Pretend weekly amount | $100 (adjustable); no pick over 40% of it |
| Price service budget | 500 credits a month free; 27 for a full 9-match round, 54 once closing prices are on |
| Trends sample rule | 5+ games for a player; 15+ attempts for a rate |
| Last season's data counts in | Rounds 1–5 only, fading out |

## Secrets (GitHub → Settings → Secrets; names only)

`ODDS_API_KEY`, `RESEND_API_KEY`, `DIGEST_TO_EMAIL`, `CRONJOB_API_KEY`, `WORKFLOW_DISPATCH_TOKEN`, `STUDIO_OS_HEARTBEAT_URL`, `STUDIO_OS_HEARTBEAT_SECRET`, `HEALTHCHECKS_NRL_URL`.
