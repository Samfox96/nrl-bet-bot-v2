# Free prices for "multiple try scorers" and "winner with margin" (The Odds API)

_First written 19 Dec 2026, finished 26 Dec 2026, for the Up next item "Research free prices for multiple try
scorers and winner-with-margin"._

## Answer

| Market | On the free plan? | Extra credits a month (4 to 5 rounds of 9 matches) |
|---|---|---|
| **Multiple try scorers** (2 or more tries) | **Listed for the NRL**, but no real price seen yet | 36 to 45 |
| **Winner with margin** (1-12, 13+) | **Not offered**, as far as the documentation shows | Nothing to ask for |

The rule for this item was: add both to the picks file only if both are available inside the budget. One isn't,
so **nothing was added to the picks**, and the choice goes to Sam (see "The decision").

## How far to trust this

- The service's own pages have never been opened from a session here (the network blocks them). The answer comes
  from the Researcher's search-engine excerpts of those pages on 25 Dec 2026 (studio-os,
  `docs/research/2026-12-25-researcher-nrl-try-and-margin-prices.md`), some possibly over a year old.
- **Listed:** `player_try_scorer_over` ("Tries Scored (Over only)") for the NRL, from selected Australian
  bookmakers including Sportsbet. The free plan is described as 500 credits a month with all betting markets.
- **Not confirmed:** that anyone, Sportsbet included, really prices the 2+ line ("over 1.5").
- **Winner with margin:** no winning-margin market was found for rugby league. The points line (`spreads`), which
  the bot already reads, is a different bet; a margin band could only be estimated from it, not priced.

## The live check (sets itself off)

`scripts/extra_markets_check.py` settles the open question with real prices. The weekly predictions job runs it
after everything else is saved, first for 2027 round 1 (about 25 Feb 2027). For the next match only, it asks:

1. which markets each bookmaker has (1 credit), which also shows any winning-margin market we missed;
2. the 2+ tries prices (1 credit, or none if nobody prices it).

It stops as soon as it has an answer. If Sportsbet has no player prices up yet it tries again next round, three
rounds at most, so **6 credits at the very most**. It can't change the predictions, the picks or the email. The answer
lands in `data/predictions_history/extra_markets_check.json`; `two_plus_tries` says `sportsbet`,
`other_bookmakers_only` or `not_priced` (`too_early` and `error` mean no answer yet).

The two request addresses and reply shapes follow the documentation as remembered and excerpted. If one is wrong
the file says `error` with the service's message, and nothing else is affected.

## Credits

One match costs 1 credit for each market returned, per region. The bot uses one region (`au`). The free plan
gives 500 a month. From 2027 there are 18 clubs, so a full round is 9 matches.

| 9-match round | Per round | 4 rounds | 5 rounds |
|---|---|---|---|
| Predictions (3 markets): all the bot really spends today | 27 | 108 | 135 |
| Predictions + closing prices, once those work | 54 | 216 | 270 |
| ... + 2+ tries on the predictions call | 63 | 252 | 315 |
| ... + 2+ tries on both calls | 72 | 288 | 360 |

Every row fits. If credits run out, price calls stop until the monthly reset; there is no card on file, so nothing
can be charged.

**Two corrections to earlier figures ("about 160", then "192" a month):**

- A closing-price call would cost 3 credits a match, not 2: it asks for the same three markets as the predictions.
- But **closing prices have never been captured, so they have cost nothing.** `capture_closing_odds.py` looks for
  the bets to fill in inside the round's saved predictions (`ev_log`), while `score_predictions.py` writes them to
  `data/accuracy_ledger.json` (`prediction_time_ev_log`) after the round. It finds none and stops before asking
  for a price. All 181 logged bets for rounds 18 and 19 have no closing price. The job also only commits the team
  lists, so a captured price wouldn't be saved. This needs its own fix before the 2027 season: "a real season of
  picks" counts on closing prices.

## The decision

1. **Recommended: drop winner-with-margin, and add 2+ tries only if the live check says `sportsbet`.** Adding it
   means the extra market on the predictions call, and the bot's own chance of 2+ tries (new maths, tested against
   2026, where players scored 2 or more 280 times in 7,221 appearances), behind a switch that starts off.
2. Drop both and stay with anytime try scorer, winner and the points line.

No paid service is involved in either.

## Sources (search excerpts, read 25 Dec 2026)

- Markets list: https://the-odds-api.com/sports-odds-data/betting-markets.html
- API guide (costs): https://the-odds-api.com/liveapi/guides/v4/
- Plans: https://the-odds-api.com/
- Real calls Sam ran on 24 Jun 2026 (matches, winner, anytime try scorer): see the top of `scripts/odds_fetcher.py`
