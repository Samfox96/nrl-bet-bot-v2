# 8. When it breaks

## Who to tell

| Problem | Tell | How |
|---|---|---|
| A run is red | Claude | Open a session on this repo: "the ‹workflow› run is red". Studio OS's Runs tab and digest also flag it |
| A pick is plainly wrong | Nobody | Remove it in the app with a reason |
| The app stopped updating after the repo went private | Claude | The read-only key is missing, wrong or expired: [part 1](10-shut-the-door.md) |
| The numbers look off | Claude | Say which round and which pick |

## What to check first

```mermaid
flowchart TD
  A["No picks this week"] --> B{"In season?"}
  B -- No --> Q["Expected: off-season quiet mode"]
  B -- Yes --> C{"Picks file says no_prices?"}
  C -- Yes --> D["Prices weren't up yet, or credits ran out:<br/>re-run Weekly NRL Predictions later"]
  C -- No --> E["Runs tab: which job is red?"]
  F["Red on or after 1 Feb"] --> G["Next season's draw isn't in yet:<br/>check the draw step's log"]
  H["Issue: validation failed"] --> I["Data was left untouched.<br/>Read the issue, then re-run or ask Claude"]
```

Always read [STATUS.md](../../STATUS.md) first: its "Outstanding Gaps" list says what's known to be broken.

## How to undo

- **A bad code change:** open its pull request on GitHub and tap **Revert**, then merge the new pull request.
- **A bad data merge:** every round's files are in git history; ask Claude to restore the files from before that commit. Predictions in `predictions_history/` are never rewritten.
- **Stop everything:** GitHub → **Actions** → each workflow → **⋯** → **Disable workflow**. Turn them back on the same way.
