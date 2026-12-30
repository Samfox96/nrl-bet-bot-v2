# 5. How it works

## A week in season

```mermaid
sequenceDiagram
  participant N as nrl.com
  participant B as The bot
  participant O as The Odds API
  participant S as Studio OS
  B->>N: Thu: last round's stats and results
  B->>B: Check, then merge (or stop and open an issue)
  B->>B: Score last week's picks
  B->>O: Prices for the coming round
  B->>B: Predict, rank the edges, write the picks file
  B-->>S: Heartbeat, email digest
  S->>B: Read the public files
  S-->>S: BetBot app and the Telegram message
  B->>N: 1 h before each match: late team changes
  B-->>S: Warn if a picked player is ruled out
  B->>O: Closing prices, to check the edge was real
```

## The two models

- **Who wins:** an **Elo** rating for each team, updated after every game, gives a win chance and a margin.
- **Who scores:** **xTry**, eight parts per player: base try rate (by position and minutes), form, involvement, how many tries the opponent leaks in that spot, home or away, ruck speed, team attack and situation. Chances above 20% are pulled down to what such players really did in 2026 (it was overconfident at the top). Nobody is shown under 3%.

## From chance to pick

**Edge = the bot's chance − the bookie's chance.** Players with few games are discounted first (fewer games, bigger discount). The biggest edges become the picks. Shaky ones stay but get a flag ("few games", "long shot", "estimated price"); Sam decides.

## Safety rules

- **Nothing is merged unless it passes the checks** (row counts, team and position names, no duplicates, the right round). A failure leaves the data untouched and opens a GitHub issue.
- **An empty week never looks like success:** no prices means the run goes red.
- **Free only:** prices on the free plan; if it runs out, the bot waits.
- **Meant to be private:** picks are for Sam and invited viewers only, but this repo is still public until Sam [shuts the door](10-shut-the-door.md). Pretend money.
