# 7. What's new

One plain line per merged pull request, newest first. Each new pull request that changes how the bot works adds its line here. Before October 2026 changes were committed straight to main; their story is in [STATUS.md](../../STATUS.md).

| Date | PR | What changed |
|---|---|---|
| 30 Dec 2026 | #66 | The hour-before-kickoff check was about 10 hours out, so late team changes were missed; now fixed. Closing prices are also refused when the listed match is from another season, so an old 2026 trigger firing again in 2027 can't use credits or save the wrong prices |
| 30 Dec 2026 | #64 | A round spread over more than a week (round 1 of 2027) no longer turns the Thursday run red, and its second run keeps the picks for games already played |
| 30 Dec 2026 | #65 | Warns you when a picked player is ruled out: checked when the picks are made and about an hour before each game |
| 30 Dec 2026 | #63 | The run an hour before each kickoff works: late team changes and closing prices are saved, from 2027 round 1. An expired trigger key now turns the weekly booking run red |
| 28 Dec 2026 | #59 | Steps for making this repo private, a count of the run minutes it would use, and a page for the nrl.com and The Odds API terms (not read yet) |
| 28 Dec 2026 | #61 | Closing prices: the scripts that save and score them are fixed (they had never captured one). They start with 2027 round 1, now that the run before each kickoff works |
| 28 Dec 2026 | #60 | Checked the price service for multiple try scorers and winner-with-margin: winner-with-margin isn't offered; a one-off check at 2027 round 1 will show whether "2+ tries" is really priced (6 credits at most) |
| 20 Dec 2026 | #56 | Added this plain-English guide, with one line here per merged pull request from now on |
| 19 Dec 2026 | #55 | Rounds 1–5 now use each player's last-season record, so round 1 gets try-scorer chances |
| 19 Dec 2026 | #54 | Ready for 2027 with no hand edits: each season's draw is picked up by itself; extra-markets research; the 2026 season review |
| 18 Oct 2026 | #53 | No try-scorer chance below 3% |
| 17 Oct 2026 | #52 | Stopped tracking Python cache files |
| 17 Oct 2026 | #51 | Fixed overconfident try-scorer chances (pulled down to what really happened) |
| 16 Oct 2026 | #50 | The weekly picks file, scoring each pick, and a no-money backtest of 2026 |
| 16 Oct 2026 | #48 | Off-season quiet mode: weekly jobs stay quiet after the Grand Final |
| 16 Oct 2026 | #47 | The weekly job tidies its leftover files after a merge |
| 16 Oct 2026 | #46 | The 2026 finals (rounds 28–31) backfilled; the scraper reads finals pages |
| 16 Oct 2026 | #42 | Backfilled the rest of the 2026 season |
| 15 Oct 2026 | #45 | Jobs no longer quietly redo a finished round |
| 15 Oct 2026 | #44 | A no-AI "Backfill rounds" workflow |
| 13 Oct 2026 | #41 | Fixed the Round 20 stall (a leftover file blocked every week since August) |
| 12 Oct 2026 | #40 | Each weekly run reports to Studio OS and Healthchecks |
