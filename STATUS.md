# NRL V2 SYSTEM STATUS
_This file is the single source of truth for "is the data trustworthy right now." Read this first, every session._

---

## Last Updated
**2026-12-30 (three ways to get the terms read: sketches only)** — `docs/directions/terms-reading/` holds three throwaway directions for the part of "Terms checked" that's left: paste and tap, the bot fetches them, or ask both companies. Nothing the bot does has changed. **Neither set of terms has been read**; every quoted line in the sketches is made up.

**2026-12-30 (closing prices refuse another season's match)** — `capture_closing_odds.py` now checks the listed match's year against the season it was asked for, before the 3-credit price call. cron-job.org triggers have no year, so a 2026 one still booked would fire again in 2027 and could have saved 2027 prices in a 2026 file.
- The old trigger itself still fires and starts a (harmless) run. Whether any are still booked hasn't been checked: that needs the cron-job.org account.
- The other half of this job, the kickoff check being 10 hours out, was already fixed (next entries). 1 new test in `tests/test_closing_odds.py`.

**2026-12-30 (warning when a picked player is out)** — New `scripts/late_changes.py` compares the try-scorer picks with the saved team list, when the picks are made and an hour before each kickoff, and reports to Studio OS (module `nrl-late-changes`), which messages Sam once per player and marks the pick in BetBot.
- Out means missing from his team's list, or only named as "Reserve". A list from another round, or a team with fewer than 17 named, is "not checked", never "out".
- **Not known until round 1:** how fast nrl.com updates the team-list page after squads lock (about 90 minutes before kickoff). If it is slow, a change could be missed.
- Until Studio OS has the matching database update, the report is refused and only a note is printed.

**2026-12-30 (the run before each kickoff works)** — `docs/handover/team-list-polling.patch` is applied, so the kickoff triggers can start a run and closing prices are saved from 2027 round 1.
- **Late team changes:** `scrape_team_lists.py` compared Sydney winter kickoff times with the runner's UTC clock, 10 hours out, so its check never found a match. It now uses the same clock (`aest_now`).
- **If nrl.com is down,** closing prices are still saved. A save that clashes with another job's push tries again.
- **An expired `WORKFLOW_DISPATCH_TOKEN`** now turns the weekly booking run red. Before, only cron-job.org would have seen it. Not known: whether the current key is still good; the last triggered run was 5 July.
- **Not done:** a late change doesn't re-run the picks. (The warning is in the entry above.)
- **Not run live:** the first real test is 2027 round 1 (28 Feb). 6 new tests in `tests/test_kickoff_clock.py`.

**2026-12-26 (closing prices, and changes ready to apply)** — The scripts for closing prices are fixed; **no price is captured until `docs/handover/team-list-polling.patch` is applied** (a workflow edit, needed before 28 Feb 2027).
- **Four things were wrong**, not one: (1) `capture_closing_odds.py` looked for the bets in the wrong file; (2) the triggers sent short team names ("Knights") where the predictions use full ones; (3) `team-list-polling.yml` doesn't declare the inputs the triggers send, and GitHub refuses such a trigger (from GitHub's documented behaviour, not seen in a log; every team-list save since June was a Tuesday one, which fits); (4) the workflow only saved the team lists. 1 and 2 are fixed here, 3 and 4 are in the patch.
- **Now:** prices go to `data/closing_odds/<season>_round_<n>.json`, and `score_predictions.py` copies them into the ledger when it scores the round, with `closing_prices_captured` and `average_clv`. Saved predictions are never touched. Nothing is spent on a match with no logged bets, one already saved or one that has kicked off.
- **`clv` now compares the price when picked with the closing price.** The July formula used the bot's own chance, which is above zero whenever the bot still disagrees with the bookie. No bet had ever been given one.
- **Kickoff triggers fire 1 hour before in daylight saving too** (rounds 1-5 or so were booked 2 hours before).
- The 181 old bets stay without a closing price: those prices are gone.
- **Found, not fixed:** `scrape_team_lists.py` compares kickoffs in Sydney winter time with the runner's clock (UTC), so its "within 1 hour of kickoff" check looks about 10 hours out and late team changes would still be missed.
- **Studio OS reading this repo once private:** the change is in `docs/handover/` for a studio-os session. Not applied, so don't switch the repo to private yet.
- Tests: 12 new in `tests/test_closing_odds.py`.

**2026-12-26 (extra markets: the answer, and a live check)** — Finishes the 19 Dec research (`docs/research/odds-api-extra-markets-2026-12.md`).
- **Winner with margin isn't offered** by The Odds API for the NRL, as far as its documentation shows. **"2+ tries" is listed** (`player_try_scorer_over`), but no real price has been seen. Nothing was added to the picks; Sam decides.
- **New `scripts/extra_markets_check.py`**: called at the end of `generate_predictions.py`, best-effort, it asks for one match whether Sportsbet prices 2+ tries, first at 2027 round 1. At most 2 credits a run and 3 runs, then never again. The answer goes in `data/predictions_history/extra_markets_check.json`. **Not tested against the live service** (made-up replies only).
- **Closing prices have never been captured (scripts fixed in the entry above).** `capture_closing_odds.py` reads `ev_log` from the predictions archive, but `score_predictions.py` writes it to `accuracy_ledger.json`, and `team-list-polling.yml` only commits the team lists. All 181 logged bets (rounds 18 and 19) have no closing price. Needs a fix before round 1 on 28 Feb 2027. It also means the bot spends 27 credits on a 9-match round, not 40.

**2026-12-25 (shut the door: ready, not switched)** — Sam chose to make this repo private. Nothing the bot does has changed.
- Steps in `docs/guide/10-shut-the-door.md`: Studio OS needs a read-only key first (a change in the studio-os repo, not made yet), then Sam flips GitHub's setting on or after 1 January.
- `scripts/run_minutes.py`: a private repo would use 140 to 1,035 of the shared 3,000 minutes in a five-week month in season, 30 to 175 off-season. Bounds, not measurements.
- `docs/terms-of-use.md`: the questions for nrl.com and The Odds API. **Neither set of terms has been read yet.**

**2026-12-19 (last season's player data for rounds 1-5)** — Fixes the known round 1 gap below: round 1 now gets try-scorer chances.
- **What changed.** While predicting rounds 1 to 5, each player's own games from last season now feed his base try rate (`xtry_model.build_model_game_log`). Last season counts as 6 games when predicting round 1, then 4.8, 3.6, 2.4, 1.2, and nothing from round 6 (`prior_season_worth`), and never as more games than he actually played. Like a pseudo-count, its share of his rate is worth / (worth + games this season): all of it in round 1, about 64% in round 3 after 2 games, about 23% in round 5 after 4 games. The rate is the player's own whatever club he played for, so someone who changed teams (or joins the Perth Bears) carries his record. Only the base rate uses last season: form, involvement and attack share stay this-season-only (his tries at his old club must not count as a share of his new club's tries), and "scored last game" only looks at this season. The average tries per team per game also uses last season's in rounds 1 to 5 (round 1 had none, `compute_model_avg_tries_per_team_per_game`). Players with no history (new to the NRL) are still left out until they have 3 games, as before. The small-sample discount stays: in round 1 a player counts as 6 games for it (`n_games`; `n_games_this_season` and `prior_season_share` are new in the output), and the 3% floor and the calibration are unchanged. `generate_predictions.py` and `backtest_season.py` both use it.
- **Pretend 2027 round 1** (2026 as last season, 2026's round 1 line-ups as the team list): 301 players get a chance (before: none). Top of each game are wingers and fullbacks around 35-40% (Braidon Burns 39.4%, Greg Marzhew 37.3%, Will Warbrick 40.3%), front-rowers sit on the 3% floor, median 15%, average 16% (2026's real try rate per player was about 19%). Also run end to end through `generate_round_predictions` with made-up prices: 301 try-scorer chances, each counting as 6 games for the discount.
- **No change from round 6.** Re-ran every 2026 round (1-31) through the backtest before and after: identical, player for player (2026 has no 2025 player data, so rounds 1-5 are identical too). Stronger check: a pretend 2027 that replays 2026 exactly with 2026 also loaded as last season gives identical chances to real 2026 for rounds 6-31, and differs only in rounds 1-5 (rounds 1-3 go from 0 players to about 300; rounds 4-5 move by 2.1 and 1.2 points on average).
- **Not known yet:** whether last season really predicts round 1 well. There is only one season of player data, so this can't be backtested honestly until 2027's first rounds are played; check the round 1-5 try-scorer Brier then.
- Tests: 163 pass (`python3 -m unittest discover tests`; 18 new in `tests/test_early_rounds_prior_season.py`).

**2026-12-19 (ready for 2027, extra-markets research, 2026 review)** — Three Up next items in one pull request.
- **The bot is ready for 2027 without hand edits.** New `scripts/season_draw.py` answers "which teams should play this round" for any season: the season's draw (`data/season_draw_<season>.json`, one file per season now), else a hand-made bye list (only 2026 has one, renamed `scripts/bye_schedule_2026.json`), else for the four rounds after round 27 just how many teams play (8, 4, 4, 2). Byes come from the draw when there's no hand-made list. `validate_round.py`, `merge_match_results_backfill.py`, the scrapers' coverage checks and `scrape_match_results.py` all use it, so 2027's 18 clubs (the Perth Bears, added to `team_aliases.json`) and any season's finals validate. All 31 real 2026 rounds still pass (tested). 2026 is no longer written into the workflows or any script default: the season comes from `season_status.py` (`next_season`), team-list rows and kickoff triggers take the match year, `merge_round.py` takes `--season/--round` (it used to take "highest round + 1" across all seasons, which would have asked for round 32 instead of 2027 round 1).
- **Next season's draw is picked up by itself.** Every off-season week, the weekly update now opens nrl.com's draw page for next season's rounds 1-2 (`extend_season_draw.py --quiet-if-unpublished --require-season-evidence`) and commits `data/season_draw_<year>.json` once it's published. It keeps each match's kickoff time and refuses a page that shows a different season (nrl.com may show last season's draw before the new one is out). `season_status.py` then moves on by itself: `pre_season` (quiet), `season_starting` (round 1 within a week: team lists, kickoff triggers and predictions run for round 1), then `in_season` once round 1 has been played (4 hours after its last kickoff; 15 March if the draw has no times). The 1 Feb red alarm now means "next season's draw still isn't in". **Not tested against the live site**: this session couldn't reach nrl.com, so the page parser is tested on HTML built from the markup the scripts already document; the first real check is the next off-season run's "Look for next season's draw" step log.
- **Finals 2026 (rounds 28-31) were already backfilled** (16 Oct): both data files hold the whole season.
- **Known gap for round 1 (fixed later the same day, see above):** predictions for a new season's round 1 run but give no try-scorer chances, because the model only uses the current season's player stats (checked with a pretend 2027 round 1). Carrying last season's player data into rounds 1-5 is a follow-up (also in the season review's "what to improve").
- **Extra markets research** (`docs/research/odds-api-extra-markets-2026-12.md`): The Odds API's own pages couldn't be read from this session (host not allowed), so nothing is confirmed. Likely: "2+ tries" is offered (`player_try_scorer_over`), "winner with margin" is not. Nothing added to the pipeline; recommendation is to allow the docs host and do one cheap real check when 2027 prices are up.
- **2026 season review**: `docs/reviews/2026-season.md` and a Telegram-sized `docs/reviews/2026-season-summary.txt`, both written by `python3 scripts/season_review.py --season 2026` from the repo's data only.
- Tests: 145 pass (`python3 -m unittest discover tests`; needs selenium installed for the two scraper test files, as before).

**2026-10-18 (no 0% chances)** — The bot could show a player who took the field at 0% (really 0.2-0.5%) because the model gave forwards almost nothing. In the 2026 backtest, players it put under 1% scored 5.7% of the time and 1-2% scored 7.2%. `xtry_model.MIN_TRY_CHANCE` now floors every try-scorer chance at 3% (still under what really happened, so it can't invent edges: a pick needs the bookie to be under 3% to gain from it). Calibration refitted (11 knots), backtest regenerated: Brier 0.1425 to 0.1421, top-three hit rate unchanged at 44.1%.

**2026-10-18 (try-scorer calibration)** — The try-scorer chances above 20% are now pulled down to what such players really did (`xtry_model.calibrate_try_probability`, knots in `data/try_scorer_calibration.json`, fitted by `scripts/fit_try_calibration.py` from the 2026 backtest). It only ever lowers a chance and never touches anything under 20%: the backtest's low end looked too low only because it includes bench players the bot couldn't have known about, and raising longshots would invent edges. Check: fitted on rounds 1-21 and scored on 22-31 the Brier score improved 0.1418 to 0.1402; over the whole season 0.1467 to 0.1425. Players the bot gave 45%+ (it said 57%, 42% scored) now show about 46%. `normalise_match_xtry` keeps the old figure as `uncalibrated_probability`; the backtest file now has `try_scorer_calibration_before_fix`. Picks and stakes use the lower chances from the next run, so top edges shrink and the ranking may shuffle. The fit is on the same season it is reported on, so the 2026 backtest numbers are a little flattering; the out-of-sample check above is the honest one. Re-fit with `python3 scripts/fit_try_calibration.py --season <year>` after there is a lot more data (for example after round 5 next season).

**2026-10-16 (season backtest)** — New `scripts/backtest_season.py` (output `data/backtest_2026.json`): for every round of 2026, rebuilds the Elo team model and the xTry try-scorer model using only data from before that round, and compares with what happened. No odds and no money (prices before round 18 were never saved). Tested for no looking at the future: a round rebuilt from data with every later round removed gives an identical answer. Try scorers are the players who took the field (past team lists are unknown), so it is a little kinder than a real Thursday. Re-run `python3 scripts/backtest_season.py --season <year>` at the end of a season. **2026 results (31 rounds):** winners right 125 of 213 (58.7%), margin error 15.4 points (the bot claims 14), Brier 0.236 (a coin flip is 0.25), so the team model has only a little skill. Try scorers: Brier 0.1467 vs 0.1521 if every player was given the average chance; the bot's top three scorers per match scored 43.8% of the time against 18.7% for an average player, so the ranking is useful. **Finding: the try-scorer chances are overconfident at the top and too low at the bottom.** When the bot says about 57% (45% and up) only 42% scored; at about 37% only 27% scored; at about 3% (under 10%) about 10% scored. That means big "edges" on high-chance players are probably overstated. The calibration map listed below as blocked can now be fitted from these 31 rounds without prices. Not done here: changing the model.

**2026-10-16 (scoring the picks)** — New `scripts/score_picks.py` marks each saved pick won, lost, push or void once a round's results are in (try scorer: scored or not, void if he didn't play; winner; the home team on its points line), and works out the pretend return: the top 8 split the week by the bot's stake weights with no pick over 40% (`share`), `return_multiplier` per $1 staked, plus what the bot expected and what the bookies' own chances imply (about 1.00). `weekly-update.yml` now scores the round's picks right after the ledger and commits `data/picks_history/`. Replayed rounds 18 and 19 from the saved predictions (committed in `picks_history`): round 18 returned $1.38 per $1 (4 won, 4 lost), round 19 returned $0.65 (2 won, 6 lost), so $200 staked would have returned about $202.80. Spot-checked against the real scores and tries. Rounds 20 and 21 had no prices, so they are $0 weeks.

**2026-10-16 (weekly picks file)** — New `scripts/build_weekly_picks.py`, run by `generate-predictions.yml` after the predictions, writes `data/weekly_picks.json` (the week's top 20 picks) and saves every week to `data/picks_history/<season>_round_<n>.json` with the prices seen. It feeds the Studio OS BetBot app. Picks come from three markets the bot already prices (anytime try scorer, match winner, the home team on the points line), ranked by edge (bot's chance minus the bookie's chance) after the bot's own small-sample discount. Nothing is hidden for looking risky: picks get flags (few games, long shot, estimated price). Games played are counted from before the round being predicted, plus last season's while predicting rounds 1 to 5. Try-scorer stakes are halved when the same team is also picked to win or cover, as the decision engine does (`stake_weight`). If the price service has no upcoming games the file says `no_prices`, nothing is archived and the run turns red at the end (after the email and issues), because an empty week must never look like success. Replayed on the saved rounds: 18 and 19 give full lists; 20 and 21 have no prices. Winner prices are the market's fair price, not a bookie's, and say so.

**2026-10-16 (off-season quiet mode)** — The 2026 Grand Final (round 31) is in, so the weekly jobs have nothing left to do until next season. Before this, the weekly update would have asked for "round 32" every Wednesday all summer and failed. New `scripts/season_status.py` spots the Grand Final from the data (the latest round has exactly one match), and the weekly update, predictions, team-list polling and kickoff-trigger workflows now start with a small `season` job: when the season is over they skip quietly. The weekly update still reports in: a normal Studio OS heartbeat marked off-season (so the "same round three runs in a row" alarm is skipped) and a Healthchecks ping. If it is still off-season on 1 February with no new-season data, the weekly run goes red instead, because that means the bot isn't ready for the new season (see the "pick up each new season's draw" job; 2026 is still written into several scripts). A manual run with **force_run** ticked ignores all this. The next round is now worked out per season, not across all seasons.

**2026-10-13 (backfill session)** — Started the "backfill the rest of the 2026 season" catch-up job, now that the Round 20 stall (below) is fixed. This session's real, verified work:
- Finished the Round 20 player-stats merge itself (the fix below only repaired the mechanism; the actual Round 20 pending file still needed running through it once): `nrl_master.csv` 5319 → 5623 rows.
- Found and fixed a second real, independent bug while scoring Round 18/19/20's predictions to fill a gap in the accuracy ledger (only Round 20 had ever actually been scored, even though Round 18 and 19 both had real archived predictions sitting unscored): `score_predictions.py`'s `print_cumulative_summary()` used an f-string with a conditional INSIDE the format spec (`{wb_mkt:.4f if ... else ...}`) — not valid Python; it crashed with "Invalid format specifier" every time a market Brier score was a real float (the normal case once 2+ rounds have market odds data). The round's own ledger entry is written before this runs, so no real data was lost, but the script exited non-zero — which matters a lot for a loop that calls it once per round. Fixed; added `tests/test_score_predictions.py` reproducing the exact crash. Rounds 18, 19, 20 are now all genuinely scored in `accuracy_ledger.json`.
- Built `scripts/backfill_rounds.py` — the one-off, reusable catch-up script the goal asked for: loops the SAME per-round scrape → validate → merge pipeline `weekly-update.yml` already runs (unmodified — this orchestrates the existing, already-proven scripts, it doesn't reimplement them) across a range of rounds instead of one round a week. Added `tests/test_backfill_rounds.py` (orchestration logic only, via an injected fake subprocess runner — no real browser/network in tests, same approach as `test_merge_round.py`).
- Proved the new tool end-to-end against the REAL, live nrl.com for Round 21: `python3 scripts/backfill_rounds.py --start-round 21 --end-round 21 --season 2026` scraped, validated, and merged both player stats (304 rows, `nrl_master.csv` 5623 → 5927) and match results (8 matches, `match_data_FINAL_fixed.csv` 1189 → 1197) in one run. `data/pending/` is empty afterward — no leftover files, confirming the per-round isolated-temp-dir fix for match results actually prevents the kind of cross-round contamination that caused the Round 20 stall in the first place.
- Confirmed via nrl.com's own draw page (`?competition=111&season=2026&round=28..31`) that the 2026 finals use round numbers 28 (Finals Week 1), 29 (Finals Week 2), 30 (Finals Week 3), 31 (Grand Final) — the SAME `round=N` query param every other scrape already uses. **Not yet handled:** `validate_round.py` and `merge_match_results_backfill.py` both cross-check row counts against `scripts/bye_schedule.json`, which only covers rounds 1–27 (the regular season) — a finals round's much smaller, ladder-dependent team count will fail that check as-is. Extending those two checks for finals is a real follow-up step, not yet built.
- **Still to do** (tracked as this big job's remaining steps): backfill rounds 22–27 (regular season — no code changes needed, `backfill_rounds.py` already handles these, just needs to be run); extend validation to support the 2026 finals, then backfill rounds 28–31; re-run `score_predictions.py` for any round that gains an archive along the way. Rounds 21–27 and the finals have NO archived predictions at all right now (the predictions pipeline was stuck behind the same Round 20 stall), so there is currently nothing real to score for them — generating a "prediction" for an already-finished match after the fact would be fabricated, not a real forecast, so the accuracy ledger will honestly stay silent on those rounds unless Sam decides otherwise.

**2026-10-13** — Found and fixed the real Round 20 stall: every weekly run since 19 Aug had committed "Round 20: scrape/validation needs review" while reporting success overall. Root cause: `merge_round.py` picked the first pending file alphabetically (`sorted(PENDING_DIR.glob(...))[0]`) instead of the one the workflow actually expected that week. A stale `data/pending/nrl_round_19_new.csv` was left behind after Round 19's first attempt failed and got committed "for review" — Round 19's later retry merged cleanly, but `weekly-update.yml`'s "Commit changes" step only `git add`s `data/nrl_master.csv` and `STATUS.md`, never `data/pending/`, so the retry's local file deletion was never actually committed. That zombie file sorted before every later round's real pending file, so `merge_round.py` kept handing round 19's data to `validate_round.py` while asking it to validate the current round — an automatic "round mismatch" failure, every single week, while that week's genuinely fine scrape sat right next to it untouched. Fixed `find_pending_file()` in `merge_round.py` to look up the exact filename for the expected round instead of guessing from a sorted list (any other leftover pending file is now logged as a warning, not silently used or ignored-into-invisibility). Deleted the stale `data/pending/nrl_round_19_new.csv` zombie. Added `tests/test_merge_round.py` (stdlib `unittest`, no new dependency) reproducing the exact leftover-file directory state and asserting the right round's file is always chosen. Verified locally end-to-end: with the zombie removed, `merge_round.py` now validates and merges the real Round 20 pending file successfully (304 rows, 5319 → 5623) — reverted that local test merge so the real scrape still runs fresh next Wednesday. **One remaining gap, needs a workflow edit I can't push:** the root enabler (pending-file deletions never being committed on a successful merge) is still present in `weekly-update.yml`'s "Commit changes" step. Recommended one-line fix for Sam: change `git add data/nrl_master.csv STATUS.md` to `git add data/nrl_master.csv STATUS.md data/pending` in that step (and the matching match-results commit step, if it also leaves pending files behind). Without it, this exact zombie-file pattern can recur for a future round; with the `find_pending_file` fix in place it will no longer silently block the pipeline, but tidying it up properly still needs that workflow line.

**2026-07-04** — Model improvement sprint (Stages 1–4 of the architect doc's improvement plan). Full list of what shipped this session:

**Stage 1 — Wire dead xTry components:**
- `generate_predictions.py`: wired `due_flag_severity` and `scored_last_game` into Component 8 (`build_raw_scores`). Both were "dead but present" — the logic existed, the call site never passed real values. `due_flag_severity` flows from the same `due_watch_by_team` entries that feed the email badge (DUE badge and try-probability can no longer contradict each other). `scored_last_game` derived from `games[-1]["tries"]`. Verified live via R18 `workflow_dispatch` run. Three inputs deliberately left neutral: `games_since_return_from_injury`, `games_since_rep_return`, `was_dropped_and_recalled` — no unambiguous data source for any of them.
- `xtry_model.py`: Component 1 minutes reprojection (Option B). Base TPG now computed as `tries_per_min × expected_minutes` (rolling last-5-played-games, capped at 80) rather than raw tries-per-game. Near-no-op for stable starters (Dylan Edwards −0.3%), correctly adjusts role-changing fringe players (Alex Seyfarth role expanding +63%, Soni Luke role shrinking −9%). `n_games` exposed in the components dict for downstream uncertainty penalty.
- Component 6 audit: proxy (`receipts` weighting) confirmed healthy against live R17 data — 0 speed-present-but-receipts-zero rows, 89.3% coverage. No change needed. Scraper `play_the_ball` diagnosis: P5 DIAG block already in live scraper (committed 04:02 UTC 2026-07-03); predated the R17 Job A run by 2.5h so didn't fire. Will fire on R18 scrape — look for `[P5 DIAG]` lines in that run's log.

**Stage 2 — Brier scores + EV log:**
- `score_predictions.py`: extended with `brier_winner_ours`, `brier_winner_market`, `brier_tryscorer_ours`, `brier_tryscorer_market` (MSE between probability and binary outcome). Prediction-time EV log added (`prediction_time_ev_log`): one entry per positive-edge try-scorer with `our_probability`, `market_probability`, `edge`, `outcome_scored`, and `closing_market_probability: null` (slot for CLV once closing odds are captured). `print_cumulative_summary()` prints rolling season-to-date Brier + accuracy across all scored rounds after each run. NOTE: scorer can't run until R18 is played and merged — R17 has no archive (archiving added this session).

**Stages 3–4 — Uncertainty penalty, decision engine, CLV capture:**
- `xtry_model.py`: `n_games` added to components dict.
- `edge_finder.py`: passes `n_games` through from `components` dict so the decision engine can apply the sample-size penalty.
- `decision_engine.py`: uncertainty penalty `1/sqrt(n_games)` applied to effective_edge before the minimum threshold check. A 4-game player at raw_edge=0.08 is discounted to 0.04 (below MINIMUM_EDGE=0.05); a 16-game starter survives. `effective_edge`, `uncertainty_penalty`, `n_games` now exposed in each candidate entry.
- `capture_closing_odds.py` (new): re-fetches Sportsbet odds ~1h before kickoff, back-fills `closing_market_probability` and `clv = our_p / closing_p − 1` into the round's EV log in `predictions_history/`. Called by `team-list-polling.yml`'s new closing-odds step. 2 credits per match, 16 credits/round — within 500/month budget.
- `team-list-polling.yml`: new "Capture closing odds" step fires only on `workflow_dispatch` (cron-job.org triggers), not Tuesday schedule. Gates on `fixture`/`round`/`season` inputs.
- `schedule_kickoff_triggers.py`: dispatch body now includes `inputs` dict (`fixture`, `round`, `season`) so the new workflow step receives fixture details.
- `generate_predictions.py`: Sportsbet-only filter on try-scorer odds. Sam bets on Sportsbet; multi-book output produced entries he can't act on. H2H consensus stays multi-book (better de-margining). Credit cost unchanged (scales by markets×regions, not bookmakers).
- `manual_notes.json` (new, `data/`): Stage 5 intangibles file. Empty R18 template. Update `notes` array before each round's predictions run to declare any manual adjustments. Applied transparently at decision layer only — never alters model probabilities.

Also this session: R17 scrape ran successfully via Job A (01:42 UTC 2026-07-03, 304 rows, 4560→4864). Match results merge raised a false-alarm GitHub Issue (R17 results were already present — duplicate guard working correctly). **Close that issue manually.** `try_minutes` empty for all R17 rows — confirmed caused by `team_aliases.json` path error already fixed in live scraper at line 594; will populate correctly on R18 scrape. Wrong-file paste into `generate-predictions.yml` during session — recovered from last-good commit (c61460a), same class of incident as 2026-06-25.

**2026-07-03** — Stage 1 (xTry model) started. Wired two of Component 8's previously-dead situational inputs from real data: `due_flag_severity` and `scored_last_game`. Also wired Component 1 minutes reprojection. Also: recovered a `generate-predictions.yml` that was accidentally overwritten with Python source.

**2026-06-25** — Found and fixed a real, serious silent-staleness bug: `match_data_FINAL_fixed.csv` had been stuck at Round 10 since a one-time upload on June 21. Backfilled Rounds 11–16. Built and wired real, ongoing automation. Also fixed: Tuesday team-list gap; DUE WATCH ordering bug (Campbell Graham case); cron-job.org duplicate-trigger bug; `weekly-update.yml` overwrite incident.

---

## Automation Status

**Job A — completed-round stats + match results** (`weekly-update.yml`): runs Thursday mornings.
- Scrapes player stats, validates, merges into `nrl_master.csv`.
- Scrapes match results, validates, merges into `match_data_FINAL_fixed.csv`.
- Extends `season_draw_<season>.json` with a 2-round buffer (off-season: looks for next season's draw every week).
- Any failure opens a GitHub Issue and leaves the file untouched.

**Job B — team-list polling** (`team-list-polling.yml`):
- **Tuesday ~4:10pm AEST**: baseline scrape captures the round's initial team list.
- **Near kickoff (cron-job.org)**: re-scrapes for late changes, 1h before each match.
- **NEW (2026-07-04)**: closing odds capture step fires on the cron-job.org trigger — calls `capture_closing_odds.py` for that fixture (never worked until the 26 Dec 2026 fix; see the top entry).

**Predictions pipeline** (`generate-predictions.yml`): runs weekly ~3h after Job A.
- Produces `data/predictions_current.json`, `data/predictions_current.csv`, `data/predictions_history/{season}_round_{N}.json`.
- Calls `decision_engine.py` → `data/betting_decisions.json` (advisory, best-effort).
- Try-scorer odds filtered to Sportsbet only (2026-07-04).

**Precise per-match triggering** (`schedule-kickoffs.yml`): creates one cron-job.org trigger per match, 1h before kickoff. Now passes `fixture`/`round`/`season` inputs to the dispatched workflow.

Credentials (`CRONJOB_API_KEY`, `WORKFLOW_DISPATCH_TOKEN`, `RESEND_API_KEY`, `DIGEST_TO_EMAIL`, `ODDS_API_KEY`) all live as GitHub Actions repository secrets only.

---

## Predictions Pipeline — Model Components

| Component | Status | Notes |
|---|---|---|
| Elo (win prob + margin) | ✅ Live | 64.8% backtest accuracy, ±14pt MAE |
| xTry Component 1 (base TPG) | ✅ Updated 2026-07-04 | Minutes reprojection: `tries_per_min × expected_min` |
| xTry Component 8 (context) | ✅ Updated 2026-07-03 | `due_flag_severity` + `scored_last_game` now wired; 3 inputs still neutral |
| xTry Component 6 (ruck speed) | ✅ Healthy | `receipts` proxy confirmed 89.3% coverage |
| Edge finding | ✅ Live | Sportsbet-only (2026-07-04) |
| Decision engine | ✅ Updated 2026-07-04 | ¼ Kelly, uncertainty penalty, exposure cap, same-match discount |
| Accuracy ledger | ✅ Live | Brier scores added 2026-07-04; first scoreable round = R18 |
| CLV capture | ⏳ Scripts fixed 26 Dec 2026 | Workflow applied 30 Dec 2026; first real run is 2027 round 1 |
| `play_the_ball` scraper fix | ⏳ Pending | P5 DIAG fires on R18 scrape — check log for `[P5 DIAG]` lines |
| DUE WATCH injury-return modifier | ⬜ Not built | Documented open limitation |
| Calibration map (Platt/isotonic) | ⬜ Blocked | Needs full season of scored rounds; revisit mid-2027 |

---

## Current Data Coverage

| File | Rows | Coverage | Status |
|------|------|----------|--------|
| `nrl_master.csv` | 8,095 | 2026, Rounds 1–31 (whole season incl. finals) | ✅ CURRENT (checked 19 Dec 2026) |
| `match_data_FINAL_fixed.csv` | 1,254 | 2021–2026, 2026 through Round 31 (Grand Final) | ✅ CURRENT (checked 19 Dec 2026) |
| `historical_player_match_rows.csv` | 28,935 | 2021–2025, all rounds | ✅ Static — baselines only |
| `historical_position_tpg_baseline.csv` | 50 | 2021–2025 by position/season | ✅ Static |
| `historical_zcr_baseline.csv` | 170 | 2021–2025 by team/position | ✅ Static |
| `team_aliases.json` | — | All 17 clubs + Perth Bears (from 2027) | ✅ Canonical standard locked |
| `position_aliases.json` | — | All positions | ✅ Canonical standard locked |
| `season_draw_<season>.json` | — | 2026: rounds 17–22 (earlier rounds use `scripts/bye_schedule_2026.json`) | ✅ One file per season, auto-extended weekly; the next season's file is created by itself |
| `team_lists_current.csv` | — | R18 (current round) | ✅ Present |
| `predictions_history/2026_round_18.json` | — | R18 predictions archive | ✅ Present — scoreable after R18 results merge |
| `betting_decisions.json` | — | Latest decision engine output | ✅ Advisory |
| `manual_notes.json` | — | R18 template | ✅ Empty — update before predictions run |

---

## Outstanding Gaps (real, current)
- [ ] `play_the_ball` scraper fix — P5 DIAG fires on R18 scrape; one-line `HEADER_MAP` addition once the log confirms the real header string
- [x] `EXPECTED_BYES` in `merge_match_results_backfill.py` — this bullet was stale: that script already loads `scripts/bye_schedule.json` directly (see its own 2026-07-03 docstring note), which covers all of rounds 1–27. Confirmed during the 2026-10-13 backfill session. Real remaining gap: `bye_schedule.json` (and `validate_round.py`'s own `ALL_TEAMS`-vs-bye check) has NO entries for round 28+ (the 2026 finals) — see new bullet below.
- [x] **Done (16 Oct 2026 for 2026; any season since 19 Dec 2026, see the top entry).** ~~2026 finals (rounds 28–31) aren't validatable yet.~~ Confirmed on nrl.com's own draw page (2026-10-13) that Finals Week 1/2/3 and the Grand Final are rounds 28, 29, 30, 31 respectively, using the exact same `round=N` scrape path as every regular round. But `validate_round.py` and `merge_match_results_backfill.py` both check scraped row counts against a fixed bye list (`scripts/bye_schedule.json`, rounds 1–27 only) — finals rounds have a much smaller, ladder-dependent team count with no fixed bye list, so both checks will reject real finals data as-is. Needs a finals-aware validation path before `scripts/backfill_rounds.py` can process rounds 28–31.
- [ ] DUE WATCH has no injury-return modifier — pre-absence games count as recent form
- [ ] Calibration map (Platt/isotonic on ledger history) — blocked until mid-2027 when enough scored rounds exist
- [ ] `totals` (over/under) line-mismatch across bookmakers — confirmed real, still unsolved
- [ ] No week-over-week DUE-flag diffing yet
- [ ] False-alarm GitHub Issue from R17 match results merge — **close manually** (R17 results were already present; duplicate guard fired correctly)
- [x] `weekly-update.yml`'s "Commit changes" step (and the match-results equivalent) never commits `data/pending/` — a successfully-merged pending file's deletion is never pushed, so it can resurface as a zombie that confuses the NEXT round's file lookup (this is exactly what caused the Round 20 stall). **Done (13 Oct 2026):** the merge commit step now also stages `data/pending` (match results use their own `data/pending_match_results` folder and a duplicate guard, so they were left as they are).

## Known Issues Fixed (historical)
1. Three inconsistent team-naming schemes → `team_aliases.json`
2. Three inconsistent position-coding schemes → `position_aliases.json`
3. `match_id` join key issue → score-fingerprint matching (852/860, 99%)
4. `match_data_FINAL.csv` +1 round-numbering bug for 2026 from R2 onward → fixed
5. Erroneous R13 `dolphins-v-rabbitohs` fallback URL → removed
6. `nrl_master.csv` raw unnormalized values → one-time migration + `merge_round.py` going forward
7. `match_data_FINAL_fixed.csv` silently stale for 6+ rounds → automated refresh + R11–16 backfill
8. DUE WATCH ordering bug (unselected players flagged) → squad filter applied before flag attachment
9. cron-job.org duplicate triggers (16 jobs instead of 8) → idempotency check added
10. `beautifulsoup4` missing from `weekly-update.yml` → added
11. Component 8 context inputs all defaulting to neutral → `due_flag_severity` + `scored_last_game` wired

## Failsafe Rule
**Nothing gets merged into a real data file until it has passed validation against the known schedule and internal consistency checks.** A failed validation leaves the existing file untouched and raises a GitHub Issue — never a silent partial merge.

## Validation Checks Run Every Update
- Row count sanity (expected range per round, bye-adjusted) — player stats AND match results
- Zero unmapped team names / positions
- Zero duplicate rows (player+team+round+season; home+away+season+round)
- Round numbers match expected NRL draw sequence
- Content-based pre-send sanity check before email (fixture count, valid probabilities, valid odds, no missing per-game entries)

## Round 18 Auto-Merge Summary (2026-07-08)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 190 rows added, 4864 -> 5054 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 19 Auto-Merge Summary (2026-07-29)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 265 rows added, 5054 -> 5319 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 20 Auto-Merge Summary (2026-10-13)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 304 rows added, 5319 -> 5623 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 21 Auto-Merge Summary (2026-10-13)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 304 rows added, 5623 -> 5927 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 22 Auto-Merge Summary (2026-10-15)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 304 rows added, 5927 -> 6231 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 23 Auto-Merge Summary (2026-10-15)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 304 rows added, 6231 -> 6535 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 24 Auto-Merge Summary (2026-10-15)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 304 rows added, 6535 -> 6839 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 25 Auto-Merge Summary (2026-10-15)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 304 rows added, 6839 -> 7143 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 26 Auto-Merge Summary (2026-10-15)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 305 rows added, 7143 -> 7448 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 27 Auto-Merge Summary (2026-10-15)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 305 rows added, 7448 -> 7753 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 20 Auto-Merge Summary (2026-10-14)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 304 rows added, 5319 -> 5623 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 28 Auto-Merge Summary (2026-10-16)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 152 rows added, 7753 -> 7905 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 29 Auto-Merge Summary (2026-10-16)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 76 rows added, 7905 -> 7981 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 30 Auto-Merge Summary (2026-10-16)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 76 rows added, 7981 -> 8057 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)

## Round 31 Auto-Merge Summary (2026-10-16)
- Scraped and validated automatically via GitHub Actions (Phase 3)
- 38 rows added, 8057 -> 8095 total rows in nrl_master.csv
- Validation: PASSED (see workflow log for full report)
