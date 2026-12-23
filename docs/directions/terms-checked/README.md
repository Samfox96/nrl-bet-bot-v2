# Three directions for "Terms checked"

Rough sketches for stage 2 of NRL BetBot. Pick one: A, B or C. Nothing here changes the bot, and no terms have been read for this yet.

**Done when:** the nrl.com and The Odds API terms are read, and the picks stay private.

| | What it is | Terms read? | Picks private? |
|---|---|---|---|
| **A. Shut the door** | Make the whole repo private with GitHub's own setting; an agent reads the terms and writes a one-page answer | By an agent | Yes, old ones too |
| **B. Read it together** | Eight questions on your phone, each beside the real terms page | By you | Not until you act on the last question |
| **C. The bot obeys** | Each answer becomes a switch the bot checks before it fetches or saves | By an agent or you | New ones yes; old ones stay in the history |

**Recommended: A.** It is the least building and the only one that also covers picks already saved. Before switching, Studio OS needs a read-only key for this repo, or the BetBot app stops updating, and someone should check the bot's monthly run minutes against the 2,000 a private repo gets free.

## A. Shut the door

<img src="a.png" width="390" alt="A list of six things a stranger can open today, each marked Public, with a switch to Door shut">

## B. Read it together

<img src="b.png" width="390" alt="Question 1 of 8 about nrl.com, with words to look for and three answers to tap">

## C. The bot obeys

The answers in this picture are examples, not findings.

<img src="c.png" width="390" alt="Five yes, not read or no switches, and below them what the bot runs, stops or keeps private">

## To tap through it

On a computer, download this folder and open `index.html`. The counts come from `exposure.py`, which reads only this repo's files.
