# 1. Overview

**What:** a bot that predicts NRL games every week: who wins, by how much, and each player's chance of scoring a try. It compares its chances with the bookies' prices and ranks the gaps as **picks**. It runs by itself on GitHub's free scheduled jobs.

**Who for:** Sam, and people Sam invites as **viewers** of the BetBot app in Studio OS. The app is private, but this repo (its picks, prices and run logs) is still public until Sam [shuts the door](10-shut-the-door.md).

**Why:** a hobby: to see whether a careful, honest model can find real edges, measured with **pretend money**, never real bets stored or placed by the bot.

**Where it stands (Dec 2026):** off-season. The 2026 season is fully backfilled, scored and backtested, and the bot is ready to pick up 2027 by itself.

**How good is it?** (2026 backtest, using only what it knew before each round)

| Measure | Result | Plain meaning |
|---|---|---|
| Winners picked | 58.7% (125 of 213) | A little better than a coin flip |
| Winner Brier score | 0.236 (coin flip 0.25) | The team model has only a little skill |
| Top 3 try scorers per match | Scored 43.8% vs 18.7% for an average player | The try-scorer ranking is genuinely useful |

Pretend money, for fun, not betting advice. 18+. Gambling Help Online 1800 858 858.
