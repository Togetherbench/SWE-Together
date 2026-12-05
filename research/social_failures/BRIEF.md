# Brief: mining real-user coding-agent failures (Dec 2026)

## Goal
SWE-Together (benchmark of coding agents in multi-turn, interactive user sessions) wants a new wave of tasks
taken from real users who were frustrated with the newest frontier models: **Opus 5** (Anthropic),
**Astra 6.2** (OpenAI, GPT-6-Astra family) and **Soul 6.2** (find out who makes it if unclear), released
recently and widely reported as frustrating to use for coding.
For each complaint we want (1) the failure mode, (2) whether the user's environment can be rebuilt
(public repo + commit/date + prompt), (3) whether the failure itself can be replayed.

Existing task sources (so you know what "reproducible" means here): public shared agent-session datasets —
SWE-chat (SALT-NLP/SWE-chat), pi-share-hf exports (badlogic), archit11/claude_traces_hs, peteromallet/dataclaw.
A task = public repo at a pinned commit + the user's first message verbatim + the user's later corrections
(replayed by a user simulator) + a deterministic verifier.

## Rules
- Shell `curl` has no outbound network here. Use WebSearch / WebFetch. Screenshots/images in posts are fine to describe.
- Only public content. Do NOT record usernames/handles/real names. URLs to the post are OK.
- Quote at most ~2 sentences per post.
- Prefer posts from roughly Oct 2026 onward that name one of the three models (or the tool running it:
  Claude Code, Codex CLI, opencode, Cursor, etc.). Older-model complaints only if clearly a recurring failure.
- Breadth first: aim for 30-60 records per source, then go deep on the most reproducible ones.

## Output
Append one JSON object per line to `/home/user/SWE-Together/research/social_failures/raw/<your_source>.jsonl`:

```json
{"source": "reddit", "url": "...", "date": "2026-11-20", "model": "Opus 5", "harness": "Claude Code",
 "stack": "TypeScript/Next.js", "summary": "one or two sentences in English",
 "failure_mode": "short tag e.g. premature-completion | edits-tests-to-pass | ignores-instruction | scope-creep | destructive-action | loops/gives-up | hallucinated-api | forgets-earlier-constraint | over-refusal | verbosity | other:<x>",
 "quote": "<=2 sentences",
 "repro": {"repo_url": null, "commit_or_date": null, "first_prompt": null, "transcript_or_log_url": null, "has_screenshot": false},
 "tier": "A | B | C",
 "notes": "..."}
```
Tiers: **A** = public repo + enough to pin the state + the prompt or transcript (we can rebuild it);
**B** = concrete, specific scenario but no repo (we could build a look-alike task);
**C** = vibes only / generic.

Finish by writing `/home/user/SWE-Together/research/social_failures/raw/<your_source>_summary.md`:
counts by model / failure mode / tier, the top 5 most reproducible cases with why, and what you could not reach.
Your final reply: that summary (under 300 words).
