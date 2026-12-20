# 3. How-to guides

| I want to… | Do this |
|---|---|
| Remove a pick that's plainly wrong | Picks → the pick → remove, and choose a reason. The next one steps up. Patterns in removals become a yes/no card; the bot never changes itself quietly |
| Re-run a job by hand | GitHub → this repo → **Actions** → pick the workflow (for example **Weekly NRL Predictions**) → **Run workflow**. Tick **force_run** to run in the off-season |
| Catch up missed rounds | Actions → **Backfill rounds** → **Run workflow** with the start and end round (no AI, free) |
| Add a manual note for a round | Ask Claude: "Add a manual note for round ‹n›: ‹what and why›". It goes in `data/manual_notes.json` and is applied openly |
| Invite a viewer | In Studio OS, invite them as a BetBot viewer (ask Claude for the exact taps). They see the BetBot app and nothing else, and can't change anything |
| Stop the once-a-round Telegram message | Ask Claude to switch it off; it's sent by Studio OS, not this repo |
| See the season review | [docs/reviews/2026-season.md](../reviews/2026-season.md) |
