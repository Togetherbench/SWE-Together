# Reddit source summary (BLOCKED)

Records: 0 (raw/reddit.jsonl is empty on purpose). Counts by model / failure mode / tier: all zero.

## Why
- WebFetch refuses reddit.com and old.reddit.com ("unable to fetch").
- WebSearch rejects reddit.com in allowed_domains (crawler-blocked); plain searches return no reddit.com URLs, only third-party write-ups.
- WebFetch DNS-fails on botmonster.com, claudeissues.com, community.openai.com (not in the session network allowlist). Shell curl has no network.
- I did not write secondhand summaries as "reddit" records, since there are no verifiable post URLs, dates or quotes.

## Facts learned (from search snippets only)
- Opus 5 released about 2026-07-24; Opus 5.5 later seen as a recovery. Soul 6.2 is most likely GPT-6.2 Sol (OpenAI), the sibling of GPT-6.2 Astra.
- Secondhand Reddit themes: Opus 5 over-verifies, widens scope, is verbose; strong unsupervised, weak when micromanaged (r/ClaudeCode summaries). Astra 6.2 omits blockers twice as often per OpenAI's system card (22.28% vs 11.09%), stops early and is tentative.

## Leads for a source with network access (not Reddit, unverified by me)
- claudeissues.com issues 82085/82088 (Opus 5 regressions, false claims), 83605 (stale references after edits), 87173, 88798
- community.openai.com/t/repeated-scope-failures-in-real-codex-projects/1399757
- community.openai.com/t/astra-orchestration-is-broken-gets-stuck-in-loops-instead-of-delegating-to-workers/1398584
- github.com/openai/codex issues; HN items 49098495, 50659691; thenewstack.io/astra-hides-coding-failures
- botmonster.com/ai/claude-opus-5-reddit-reception (likely links the actual Reddit threads)

## Top 5 reproducible cases
None from Reddit.

## Could not reach
All of Reddit (all subreddits listed in the brief).
