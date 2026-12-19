# The 2026 NRL season in numbers

_Written by `scripts/season_review.py --season 2026` from the repo's own data only (`data/match_data_FINAL_fixed.csv`, `data/nrl_master.csv`, `data/backtest_2026.json`, `data/accuracy_ledger.json`, `data/picks_history/`). Re-run it to rebuild every number. The ladder is worked out from the scores (2 points a win, 1 a draw, 2 a bye), so if the NRL took points off a club, it won't show here._

## The short version

- **Premiers: Sydney Roosters**, who beat Newcastle Knights 19-18 in the Grand Final (round 31).
- **Minor premiers: Penrith Panthers** on 42 points (18 wins, 0 draws, 6 losses, points difference +336). Wooden spoon: St George Illawarra Dragons (5 wins).
- 213 matches (204 regular season, 9 finals), 1786 tries, 47.7 points a match.
- Best attack: New Zealand Warriors (30.3 points a game). Best defence: Penrith Panthers (14.5 conceded a game).
- Top try scorer: Alex Johnston (Rabbitohs), 30 tries in 22 games.
- The bot, replayed over the whole season with only what it knew before each round, picked 125 of 213 winners (58.7%).

## Ladder after round 27

| # | Team | P | W | D | L | Byes | For | Against | Diff | Pts |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Penrith Panthers | 24 | 18 | 0 | 6 | 3 | 683 | 347 | +336 | 42 |
| 2 | New Zealand Warriors | 24 | 18 | 0 | 6 | 3 | 728 | 418 | +310 | 42 |
| 3 | Dolphins | 24 | 17 | 0 | 7 | 3 | 662 | 506 | +156 | 40 |
| 4 | Sydney Roosters | 24 | 16 | 0 | 8 | 3 | 619 | 501 | +118 | 38 |
| 5 | Cronulla-Sutherland Sharks | 24 | 14 | 0 | 10 | 3 | 672 | 523 | +149 | 34 |
| 6 | South Sydney Rabbitohs | 24 | 14 | 0 | 10 | 3 | 694 | 581 | +113 | 34 |
| 7 | Newcastle Knights | 24 | 14 | 0 | 10 | 3 | 633 | 591 | +42 | 34 |
| 8 | North Queensland Cowboys | 24 | 13 | 0 | 11 | 3 | 568 | 652 | -84 | 32 |
| 9 | Manly-Warringah Sea Eagles | 24 | 11 | 0 | 13 | 3 | 623 | 524 | +99 | 28 |
| 10 | Melbourne Storm | 24 | 11 | 0 | 13 | 3 | 594 | 576 | +18 | 28 |
| 11 | Canberra Raiders | 24 | 11 | 0 | 13 | 3 | 581 | 626 | -45 | 28 |
| 12 | Canterbury-Bankstown Bulldogs | 24 | 11 | 0 | 13 | 3 | 476 | 536 | -60 | 28 |
| 13 | Parramatta Eels | 24 | 9 | 0 | 15 | 3 | 497 | 678 | -181 | 24 |
| 14 | Brisbane Broncos | 24 | 8 | 0 | 16 | 3 | 471 | 677 | -206 | 22 |
| 15 | Wests Tigers | 24 | 8 | 0 | 16 | 3 | 445 | 699 | -254 | 22 |
| 16 | Gold Coast Titans | 24 | 6 | 0 | 18 | 3 | 477 | 663 | -186 | 18 |
| 17 | St George Illawarra Dragons | 24 | 5 | 0 | 19 | 3 | 392 | 717 | -325 | 16 |

The eight teams in finals week 1 are the top eight above, which checks the ladder maths.

## The finals

| Week | Home (ladder spot) | Score | Away (ladder spot) | Winner |
|---|---|---|---|---|
| Finals week 1 | South Sydney Rabbitohs (6) | 10-20 | Newcastle Knights (7) | Knights |
| Finals week 1 | New Zealand Warriors (2) | 16-26 | Dolphins (3) | Dolphins |
| Finals week 1 | Cronulla-Sutherland Sharks (5) | 26-16 | North Queensland Cowboys (8) | Sharks |
| Finals week 1 | Penrith Panthers (1) | 19-12 | Sydney Roosters (4) | Panthers |
| Semi finals | Sydney Roosters (4) | 46-10 | Cronulla-Sutherland Sharks (5) | Roosters |
| Semi finals | New Zealand Warriors (2) | 10-12 | Newcastle Knights (7) | Knights |
| Preliminary finals | Dolphins (3) | 20-36 | Sydney Roosters (4) | Roosters |
| Preliminary finals | Penrith Panthers (1) | 14-22 | Newcastle Knights (7) | Knights |
| Grand Final | Sydney Roosters (4) | 19-18 | Newcastle Knights (7) | Roosters |

Sydney Roosters won it from 4th on the ladder; Newcastle Knights had finished 7th.

## Records

| Record | Match | Number |
|---|---|---|
| Biggest win | Cowboys 12-82 Roosters (round 22) | 70 points |
| Most points in a match | Cowboys 12-82 Roosters (round 22) | 94 points |
| Fewest points in a match | Panthers 6-12 Roosters (round 24) | 18 points |
| Highest team score | Sydney Roosters v Cowboys (round 22) | 82 points |
| One-point games | 12 of 213 | 6% |
| Draws | 0 | none |
| Biggest crowd | Rabbitohs 32-24 Bulldogs (round 5) at Accor | 49,813 |
| Average crowd | 80 matches with a crowd figure | 22,201 |

_Crowd figures exist for only 80 of 213 matches, so the crowd records are for those._

## Streaks

Counted over every game the team played, finals included (byes don't break a streak).

| Longest winning runs | Games | Rounds |
|---|---|---|
| Sydney Roosters | 8 | 16-24 |
| Dolphins | 8 | 9-17 |
| Penrith Panthers | 7 | 7-14 |
| New Zealand Warriors | 6 | 6-12 |
| Cronulla-Sutherland Sharks | 5 | 18-22 |

| Longest losing runs | Games | Rounds |
|---|---|---|
| St George Illawarra Dragons | 11 | 1-12 |
| Wests Tigers | 8 | 16-24 |
| Brisbane Broncos | 8 | 9-18 |
| Melbourne Storm | 7 | 3-9 |
| Manly-Warringah Sea Eagles | 6 | 18-24 |

## Attack and defence (rounds 1-27)

Tries are counted from the player stats (`nrl_master.csv`).

| Team | Games | Points for/game | Tries for/game | Points against/game | Tries against/game | Margin/game |
|---|---|---|---|---|---|---|
| Penrith Panthers | 24 | 28.5 | 4.9 | 14.5 | 2.6 | +14.0 |
| New Zealand Warriors | 24 | 30.3 | 5.3 | 17.4 | 3.1 | +12.9 |
| Dolphins | 24 | 27.6 | 4.8 | 21.1 | 3.7 | +6.5 |
| Cronulla-Sutherland Sharks | 24 | 28.0 | 4.8 | 21.8 | 3.8 | +6.2 |
| Sydney Roosters | 24 | 25.8 | 4.6 | 20.9 | 3.7 | +4.9 |
| South Sydney Rabbitohs | 24 | 28.9 | 5.4 | 24.2 | 4.0 | +4.7 |
| Manly-Warringah Sea Eagles | 24 | 26.0 | 4.6 | 21.8 | 3.8 | +4.1 |
| Newcastle Knights | 24 | 26.4 | 4.8 | 24.6 | 4.4 | +1.8 |
| Melbourne Storm | 24 | 24.8 | 4.4 | 24.0 | 4.4 | +0.8 |
| Canberra Raiders | 24 | 24.2 | 4.2 | 26.1 | 4.5 | -1.9 |
| Canterbury-Bankstown Bulldogs | 24 | 19.8 | 3.4 | 22.3 | 4.0 | -2.5 |
| North Queensland Cowboys | 24 | 23.7 | 4.2 | 27.2 | 4.9 | -3.5 |
| Parramatta Eels | 24 | 20.7 | 3.7 | 28.2 | 4.8 | -7.5 |
| Gold Coast Titans | 24 | 19.9 | 3.5 | 27.6 | 5.0 | -7.8 |
| Brisbane Broncos | 24 | 19.6 | 3.4 | 28.2 | 4.8 | -8.6 |
| Wests Tigers | 24 | 18.5 | 3.3 | 29.1 | 5.1 | -10.6 |
| St George Illawarra Dragons | 24 | 16.3 | 2.8 | 29.9 | 5.2 | -13.5 |

Best attack: **New Zealand Warriors**, then South Sydney Rabbitohs and Penrith Panthers. Worst attack: **St George Illawarra Dragons**. Best defence: **Penrith Panthers**, then New Zealand Warriors and Sydney Roosters. Leakiest defence: **St George Illawarra Dragons**.

## Standout players by position

Players with at least 10 games, grouped by the position they started in most ("games" = matches where they got on the field; bench players are grouped by their usual starting spot if they had one).

**Fullback**, by run metres a game

| Player | Team | Games | Run m/game | Tries |
|---|---|---|---|---|
| Matthew Dufty | Rabbitohs | 15 | 226 | 3 |
| Dylan Edwards | Panthers | 23 | 217 | 12 |
| James Tedesco | Roosters | 21 | 203 | 12 |
| Keano Kini | Titans | 24 | 202 | 3 |
| Sualauvi Faalogo | Storm | 24 | 192 | 18 |

**Wingers**, by tries

| Player | Team | Games | Tries | Run m/game |
|---|---|---|---|---|
| Thomas Jenkins | Panthers | 26 | 30 | 194 |
| Alex Johnston | Rabbitohs | 22 | 30 | 136 |
| Greg Marzhew | Knights | 27 | 25 | 185 |
| Dominic Young | Knights | 27 | 23 | 164 |
| Jamayne Isaako | Dolphins | 26 | 23 | 161 |

**Centres**, by tries

| Player | Team | Games | Tries | Line breaks |
|---|---|---|---|---|
| Herbie Farnworth | Dolphins | 25 | 15 | 15 |
| Robert Toia | Roosters | 24 | 15 | 18 |
| Billy Smith | Roosters | 18 | 13 | 18 |
| Fletcher Hunt | Knights | 18 | 13 | 12 |
| KL Iro | Sharks | 23 | 12 | 10 |

**Halves (five-eighth and halfback)**, by try assists

| Player | Team | Games | Try assists | Line-break assists | Tries |
|---|---|---|---|---|---|
| Braydon Trindall | Sharks | 23 | 33 | 24 | 9 |
| Nathan Cleary | Panthers | 23 | 29 | 25 | 6 |
| Cody Walker | Rabbitohs | 24 | 26 | 27 | 9 |
| Jamal Fogarty | Sea Eagles | 22 | 23 | 9 | 4 |
| Jahrome Hughes | Storm | 18 | 23 | 21 | 3 |

**Hookers**, by tackles a game

| Player | Team | Games | Tackles/game | Try assists | Tries |
|---|---|---|---|---|---|
| Phoenix Crossland | Knights | 25 | 43 | 1 | 3 |
| Reece Robson | Roosters | 23 | 42 | 7 | 3 |
| Apisai Koroisau | Wests Tigers | 19 | 41 | 4 | 3 |
| Jeremy Marshall-King | Dolphins | 18 | 40 | 1 | 3 |
| Bailey Hayward | Bulldogs | 24 | 40 | 5 | 0 |

**Props**, by run metres a game

| Player | Team | Games | Run m/game | Offloads | Tries |
|---|---|---|---|---|---|
| Keaon Koloamatangi | Rabbitohs | 25 | 169 | 17 | 2 |
| Naufahu Whyte | Roosters | 27 | 169 | 29 | 0 |
| Payne Haas | Broncos | 17 | 156 | 25 | 3 |
| Jackson Ford | Warriors | 15 | 154 | 10 | 4 |
| Tino Fa'asuamaleaui | Titans | 21 | 153 | 19 | 2 |

**Back-rowers (second row and lock)**, by run metres a game

| Player | Team | Games | Run m/game | Tackle breaks | Tries |
|---|---|---|---|---|---|
| Haumole Olakau'atu | Sea Eagles | 21 | 171 | 128 | 9 |
| Kulikefu Finefeuiaki | Dolphins | 24 | 149 | 60 | 4 |
| David Fifita | Rabbitohs | 17 | 139 | 87 | 6 |
| Erin Clark | Warriors | 26 | 134 | 44 | 6 |
| Tallis Duncan | Rabbitohs | 22 | 132 | 72 | 12 |

**Top try scorers (any position)**

| Player | Team | Position | Games | Tries |
|---|---|---|---|---|
| Alex Johnston | Rabbitohs | WG | 22 | 30 |
| Thomas Jenkins | Panthers | WG | 26 | 30 |
| Greg Marzhew | Knights | WG | 27 | 25 |
| Jamayne Isaako | Dolphins | WG | 26 | 23 |
| Dominic Young | Knights | WG | 27 | 23 |
| Mark Nawaqanitawase | Roosters | WG | 23 | 22 |
| Dallin Watene-Zelezniak | Warriors | WG | 22 | 20 |
| Sione Katoa | Sharks | WG | 20 | 19 |
| Lehi Hopoate | Sea Eagles | WG | 23 | 19 |
| Selwyn Cobbo | Dolphins | WG | 20 | 18 |

## Trends

**Home advantage.** Leaving out 10 games at neutral grounds (the Las Vegas opener and rounds played at one ground: 11), home teams won 107 of 194 regular-season games (55.2%, 0 draws) and won by +0.2 points a game on average.

| Team | Home win % | Away win % | Home minus away |
|---|---|---|---|
| South Sydney Rabbitohs | 82% (11) | 42% (12) | +40 |
| Melbourne Storm | 58% (12) | 27% (11) | +31 |
| Parramatta Eels | 55% (11) | 25% (12) | +30 |
| Wests Tigers | 45% (11) | 25% (12) | +20 |
| Canterbury-Bankstown Bulldogs | 55% (11) | 36% (11) | +18 |
| Dolphins | 67% (12) | 73% (11) | -6 |
| Canberra Raiders | 42% (12) | 50% (12) | -8 |
| Brisbane Broncos | 17% (12) | 55% (11) | -38 |

_(Biggest home-over-away gaps first, then the three teams that did relatively better away; games in brackets.)_

**Before, during and after State of Origin.** The Origin weeks are the rounds where most clubs had a bye (12, 15, 18). Before Origin = rounds 1-11, the Origin period = rounds 12-19, after Origin = rounds 20-27.

| Stretch | Matches | Points a match | Tries a match | Home win % |
|---|---|---|---|---|
| Before Origin | 88 | 50.0 | 8.7 | 53% |
| Origin period | 52 | 43.2 | 7.6 | 67% |
| After Origin | 64 | 49.5 | 8.8 | 48% |

Who got better or worse after Origin (win % after minus before):

| Team | Before Origin | After Origin | Change |
|---|---|---|---|
| Dolphins | 5/10 | 7/7 | +50 pts |
| St George Illawarra Dragons | 0/10 | 3/8 | +38 pts |
| Canterbury-Bankstown Bulldogs | 3/10 | 4/8 | +20 pts |
| Penrith Panthers | 10/11 | 5/8 | -28 pts |
| Manly-Warringah Sea Eagles | 6/10 | 2/7 | -31 pts |
| Wests Tigers | 5/10 | 1/7 | -36 pts |

**Late-season form (rounds 20-27, the last eight before the finals).**

| Team | Rounds 1-19 | Rounds 20-27 | Change |
|---|---|---|---|
| Dolphins | 10/17 | 7/7 | +41 pts |
| St George Illawarra Dragons | 2/16 | 3/8 | +25 pts |
| New Zealand Warriors | 11/16 | 7/8 | +19 pts |
| Canberra Raiders | 7/17 | 4/7 | +16 pts |
| Newcastle Knights | 11/17 | 3/7 | -22 pts |
| Manly-Warringah Sea Eagles | 9/17 | 2/7 | -24 pts |
| Wests Tigers | 7/17 | 1/7 | -27 pts |

## Surprises

Biggest upsets, by the chance the bot (replayed) gave the winner before the game:

| Round | Winner | Loser | Score (home first) | Bot gave the winner |
|---|---|---|---|---|
| 25 | Wests Tigers | Sydney Roosters | Roosters 24-25 Wests Tigers | 10% |
| 16 | Gold Coast Titans | Penrith Panthers | Titans 19-18 Panthers | 12% |
| 13 | St George Illawarra Dragons | Brisbane Broncos | Broncos 26-30 Dragons | 15% |
| 23 | St George Illawarra Dragons | Cronulla-Sutherland Sharks | Dragons 24-16 Sharks | 15% |
| 20 | Brisbane Broncos | Penrith Panthers | Panthers 12-14 Broncos | 18% |
| 14 | Gold Coast Titans | Brisbane Broncos | Broncos 23-28 Titans | 18% |

Try-scoring surprises (players the bot gave the least chance who scored the most):

| Round | Player | Team | Bot said | Tries |
|---|---|---|---|---|
| 25 | Josh Feledy | Sea Eagles | 3% | 3 |
| 16 | Sione Fainu | Wests Tigers | 3% | 2 |
| 21 | Jack Williams | Eels | 3% | 2 |
| 21 | Jaylan De Groot | Titans | 3% | 2 |
| 23 | Luke Metcalf | Warriors | 3% | 2 |
| 30 | Sandon Smith | Knights | 3% | 2 |

And the ladder: Sydney Roosters won the premiership from 4th on the ladder, and the minor premiers Penrith Panthers did not.

## How the bot did

**Replayed season (`data/backtest_2026.json`).** For every round the bot's two models were rebuilt from data before that round and compared with what happened. No prices and no money (prices weren't saved before round 18).

| Measure | 2026 | For comparison |
|---|---|---|
| Winners picked | 125 of 213 (58.7%) | 50% is a coin flip |
| Margin error | 15.4 points a game | the bot's own estimate is 14 |
| Winner Brier score | 0.236 | 0.250 is a coin flip; lower is better |
| Try-scorer Brier score | 0.1421 | 0.1521 if every player got the average chance |
| Bot's top 3 try scorers a match scored | 44.1% | an average player scored 18.7% |

**xTry calibration** (after the 17-18 Oct fixes): what the bot said against what happened.

| Bot's chance | Players | Bot said | Really scored |
|---|---|---|---|
| 0-10% | 3148 | 4.0% | 9.7% |
| 10-20% | 1014 | 14.7% | 18.4% |
| 20-30% | 1480 | 24.7% | 25.3% |
| 30-45% | 661 | 37.1% | 36.8% |
| 45%+ | 256 | 45.7% | 46.5% |

Best round: 17 (7/8 winners). Worst round: 15 (1/5).

Grand Final: the bot gave Sydney Roosters 74% and was right.

**Predictions made ahead of time (the real thing).**

Only rounds 18, 19, 20, 21 have saved predictions, and only 2 of them could be scored against prices and results (the predictions pipeline was stuck behind the round 20 scrape problem for weeks, and nothing was saved before round 18). Too few to judge the bot on.

| Round | Matches | Winners right | Margin error | Try-scorer Brier (bot v bookies) |
|---|---|---|---|---|
| 18 | 5 | 40% | 11.2 | 0.124 v 0.135 |
| 19 | 7 | 57% | 19.1 | 0.154 v 0.148 |

**Pretend-money picks.** Scored for rounds 18, 19 only: round 18 returned $1.38 per $1 (4 won, 4 lost); round 19 returned $0.65 per $1 (2 won, 6 lost). Average $1.01 per $1, from 2 weeks: far too few to say anything.

## What's missing from the data

- Venue is blank for 9 matches (rounds 28, 29, 30, 31) and the crowd for 133, so crowd numbers leave those out.
- Try times (`try_minutes`) exist for only 584 of 8095 player rows, so there is no first-try or late-try analysis.
- `play_the_ball` is 0 for every row (the known scraper gap), so no ruck-speed counts.
- No odds or picks were saved before round 18, and rounds 20-31 had no prices, so the bot's money side can't be judged for this season.
- Neutral grounds are spotted from the venue (Las Vegas) or a round played at one ground; any other neutral or swapped home game still counts as a home game.

## What to improve for 2027

1. **Save prices and picks every week from round 1.** Most of the season has no prices, so the bot's real edge is still unknown. The new-season pick-up (this pull request) should make round 1 run by itself.
2. **Give rounds 1-5 last season's player data.** The predictions model only looks at the current season's player stats, so in round 1 it has no try-scorer chances at all (checked on 19 Dec 2026 with a pretend 2027 round 1). New clubs (the Perth Bears) need a starting rating too.
3. **The margin model is off by 15.4 points a game**, more than it claims (14). Worth re-tuning the Elo margin with 2026's results.
4. **Use home advantage and Origin as measured**: home teams won 55% here; check the Elo home bonus matches, and whether the Origin weeks need a weaker-team adjustment.
5. **Re-fit the try-scorer calibration** after round 5 of the new season, as planned, and keep the out-of-sample check honest.
6. **Fill the data gaps above** (finals venues and crowds, try times, play-the-ball) so next year's review can say more.
