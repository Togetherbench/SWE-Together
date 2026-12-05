# Flywheel sources (ranked by expected tier-A yield)
Caveat: huggingface.co is not resolvable from WebFetch here (ENOTFOUND); HF facts come from search snippets only. Growth/model coverage since May 2026 is mostly UNVERIFIED. Allow huggingface.co to check lastModified and model fields.

1. Entire `entire/checkpoints/v1` branches on public GitHub repos: repo+commit native, live, freshest; needs GitHub crawl.
2. SALT-NLP/SWE-chat v2: 17,819 sessions / 707 repos, data through Sep 2026 (grew from 5,851/205); gated; model names unverified, Opus 5/Astra/Soul likely only in late rows.
3. trace-commons/agent-traces (new, CC-BY-4.0): claude_code/codex/pi/opencode, public OSS only by design.
4. pi-share-hf exports (badlogicgames/pi-mono, thomasmustier/*, bhollmann/*): repo pinning easy; model_change events give model.
5. dataclaw-* publishers (tag dataclaw): peteromallet export stale (2026-02-24, opus-4-6); repo unrecorded -> tier B.
6. Share galleries (pi.dev, opencode share, Amp, agentlogs): link complaint posts to transcripts, no bulk.
Low/no yield: skein (content-free), TraceLab (telemetry, ends Jul 2026), teich/Aletheia Codex sets (synthetic).

Frustration filter: date >= Oct 2026, model field in {Opus 5, Astra 6.2, Soul 6.2}; user turns matching /\b(no|stop|wrong|you broke|undo|revert|that's not what|why did you|again)\b/i within first 2 chars of turn; git revert/reset commits after agent edits; low agent-code survival (SWE-chat attribution); repeated same-file edits.
Not reached: archit11/claude_traces_hs status, HF lastModified for all, Kaggle, .specstory/.claude GitHub code search.
