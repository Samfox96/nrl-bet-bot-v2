-- For a studio-os migration (start it with: bash scripts/dev/new-migration.sh ask_about_extra_nrl_markets).
-- Only tried on a throwaway database: run the studio-os database suite with it first. An Up next item with options becomes a decision card.
-- First check no such card exists (only the title below is checked here).
insert into public.up_next (workspace_id, project_id, title, detail, kind, position, why, options, recommendation, after_done)
select p.workspace_id, p.id, 'BetBot: add "2+ tries" and "winner with margin"?',
  E'Winner with margin: the free price service doesn''t offer it, as far as its documentation shows.\n\n'
  'A player to score 2+ tries: the service lists it, but nobody has seen a real price. The bot checks by itself at 2027 round 1 (about 25 Feb, 6 of the 500 free credits at most).\n\n'
  'Details: docs/research/odds-api-extra-markets-2026-12.md in nrl-bet-bot-v2.',
  'sam', 0, 'You bet on both, but they aren''t both available for free, so nothing was added.',
  '["Drop margin; add 2+ tries if Sportsbet prices it", "Drop both"]'::jsonb,
  'Drop margin; add 2+ tries if Sportsbet prices it',
  'Your answer is saved on the BetBot plan. Neither choice costs anything.'
from public.projects p
where p.slug = 'nrl-betbot-v2'
  and not exists (select 1 from public.up_next x where x.project_id = p.id and x.title = 'BetBot: add "2+ tries" and "winner with margin"?');
