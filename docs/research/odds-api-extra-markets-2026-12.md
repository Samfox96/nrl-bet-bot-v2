# Free prices for "multiple try scorers" and "winner with margin" (The Odds API)

_Written 19 Dec 2026 for the Up next item "Research free prices for multiple try scorers and winner-with-margin"._

## The question

The bot's price service is The Odds API (`scripts/odds_fetcher.py`, sport key `rugbyleague_nrl`, region `au`,
free plan, 500 credits a month, about 160 used). Does it offer, for the NRL:

1. **Multiple try scorers**: a player to score 2 or more tries; and
2. **Winner with margin**: a team to win by 1-12 / 13+ points (or similar bands),

and what would each cost in credits?

## What I could and couldn't read

**The service's own documentation could not be read today.** This session's network refused every request
to `the-odds-api.com` (both a direct download and the web-page reader: "host not allowed by this session's
network settings", 19 Dec 2026). The pages that answer the question are:

- Betting markets list: https://the-odds-api.com/sports-odds-data/betting-markets.html
- API guide (usage cost rules, the event odds and event markets endpoints): https://the-odds-api.com/liveapi/guides/v4/
- Plans and what the free plan includes: https://the-odds-api.com/#get-access
- NRL page: https://the-odds-api.com/sports/nrl-odds.html

A web search (19 Dec 2026) found those pages, but the search snippets only showed American football player
markets and the plain match markets (`h2h`, `spreads`, `totals`) for rugby league; they did not show the
rugby league player-market keys either way.

So nothing below is confirmed from the documentation on the date of writing. It is split into what this repo
has proven and what I remember of the documentation (to be checked).

## What this repo has proven (real calls, June-July 2026)

From `scripts/odds_fetcher.py` and `scripts/capture_closing_odds.py` (Sam ran the calls and pasted the replies
on 24 Jun 2026):

- `GET /v4/sports/rugbyleague_nrl/events/` lists upcoming matches and costs nothing.
- `GET /v4/sports/rugbyleague_nrl/events/{id}/odds?regions=au&markets=h2h,player_try_scorer_anytime,spreads`
  returns real prices from about 11 Australian bookmakers; 7 of 11 priced the anytime try scorer.
- Cost: markets x regions per call. The bot pays 3 credits a match for predictions and 2 a match for the
  closing price: about 40 credits a round, about 160 a month.
- Player markets work on the plan the bot uses (the 500-credit-a-month plan).

## What I remember of the documentation (not checked today)

- **Multiple try scorers: probably yes.** As I recall, the betting-markets page lists rugby league player
  props `player_try_scorer_first`, `player_try_scorer_last`, `player_try_scorer_anytime` and
  `player_try_scorer_over` (try scorer over a number of tries, i.e. 2 or more), fetched one match at a time
  through the event odds endpoint, for Australian bookmakers. The bot already uses the anytime one, so the
  "over" one would come the same way. Whether each bookmaker (Sportsbet in particular) prices it is not known
  until a real call.
- **Winner with margin: probably no.** I don't recall any margin-band market (1-12 / 13+) in the list. The
  nearest things are `spreads` (the line, which the bot already reads) and possibly `alternate_spreads`
  (several lines), from which a margin-band chance could only be estimated, not priced directly.
- **Free plan:** I recall the free plan includes all sports, bookmakers and markets, with 500 credits a month,
  and only historical odds are paid-only. The bot's own anytime-try-scorer calls support this for player
  markets.
- **Cost:** markets x regions, so one extra market on the event odds call is 1 more credit a match. There is
  also an event markets endpoint (`/v4/sports/{sport}/events/{eventId}/markets`) that lists which market keys
  each bookmaker has for a match, at a small cost; that is the cheapest way to check.

## Budget, if it is available

| What | Credits a round (8 matches) | A month (about 4 rounds) |
|---|---|---|
| Today: predictions (3 markets) + closing prices (2 markets) | 40 | about 160 |
| Add `player_try_scorer_over` to the predictions call | +8 | +32 |
| Also add it to the closing-price call (for closing-line value) | +8 | +32 |
| Add `alternate_spreads` to the predictions call (margin estimate only) | +8 | +32 |
| Everything above | 64 | about 256 |

All of these fit the 500-credit month with room to spare. Credits that run out only stop the price calls until
the monthly reset; nothing is ever charged, because the free plan has no card on file.

## Verdict

- **Multiple try scorers:** probably available free and well within budget, **but not confirmed** today.
- **Winner with margin:** probably **not offered** as its own market; at best an estimate from alternate lines.

Because neither could be confirmed from the documentation, **nothing was added to the picks pipeline.** The
item said to add them behind an off switch only if both are available inside the budget.

## Recommendation (for a decision card)

**Recommended: 1 then 2.**

1. **Let the next session read the docs**: add `the-odds-api.com` to the allowed hosts of this environment
   (read-only web pages, no account, no cost). A session can then confirm the market keys and the free-plan
   wording in a few minutes and finish this item.
2. **One cheap real check in late February**, when 2027 round 1 prices are up: one event markets call for one
   NRL match (a few credits of the 500) to see whether `player_try_scorer_over` and `alternate_spreads` come
   back, and from which bookmakers. If the try-scorer "over" market is there with Sportsbet prices, add it
   behind a switch that is off by default (the model already gives each player a chance to score; the chance
   of 2+ tries would need a small new piece of maths, tested against 2026, where a player scored 2 or more tries 280 times in 7,221 appearances).
3. Or drop it: the anytime try scorer is where the bot's ranking has been shown to work (its top 3 a match
   scored 44% against 19% for an average player in the 2026 replay), and the money side is still unproven.

No paid service is involved in any option.
