# NRL BetBot: the guide

Short, plain-English docs for the NRL bot. For the technical source of truth, read [STATUS.md](../../STATUS.md) (what's current and what's broken) and [PROJECT_BRIEF.md](../../PROJECT_BRIEF.md).

| # | Doc | Read it when |
|---|---|---|
| 1 | [Overview](01-overview.md) | You want the one-page picture: what, who for, why |
| 2 | [Getting started](02-getting-started.md) | You want to see this week's picks |
| 3 | [How-to guides](03-how-to.md) | You want to do one thing: re-run, remove a pick, invite a viewer |
| 4 | [Reference](04-reference.md) | You need a schedule, a file, a setting or a number |
| 5 | [How it works](05-how-it-works.md) | You want to know how a pick is made |
| 6 | [Decisions](06-decisions.md) | You want to know why it is the way it is |
| 7 | [What's new](07-whats-new.md) | You want to see what changed lately |
| 8 | [When it breaks](08-when-it-breaks.md) | A run is red or the picks are missing |
| 9 | [Roadmap](09-roadmap.md) | You want the big goal and what comes next (draft) |
| 10 | [Shut the door](10-shut-the-door.md) | You want this repo, its old picks and its run logs private |

```mermaid
flowchart LR
  N[nrl.com stats,<br/>results, team lists] --> R[This repo:<br/>the bot]
  O[The Odds API prices] --> R
  R -->|weekly email| E[Digest]
  R -->|public files| J[Studio OS<br/>summary job]
  J --> A[BetBot app in Studio OS:<br/>Picks, Money, Season, Trends, Runs]
```
