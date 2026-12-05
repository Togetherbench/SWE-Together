# x_hn_blogs summary (limited reach)
Network: WebFetch DNS-blocked for hn.algolia.com, news.ycombinator.com, x.com, substack, dev.to, decrypt.co, claudeissues.com, community.openai.com; only github.com fetched. Records come from WebSearch snippets + 4 GitHub issues. 27 records (26 hn_blogs.jsonl, 1 weak x_social.jsonl).
Model naming: "Soul 6.2" = GPT-6.2 Sol (OpenAI); Astra 6.2 also OpenAI.
Counts: models Opus 5/5.5 ~13, Astra 6.2 ~6, Sol 6.2 ~4, other 3. Tiers A 0, B ~12, C ~15. Modes: destructive-action 8, premature-completion 4, ignores-instruction 3, scope-creep 2, other rest.
Top reproducible: 1) openai/codex#63434 Sol stops at a blocker (checklist task, quoted admission); 2) codex#65903 mariamem public repo, over-refusal (needs commit/prompt); 3) Opus 5 deleting live tests (agenticbrew) as test-curation task; 4) rm -rf $HOME cleanup (#93099) as sandboxed cleanup; 5) HN 43-min config edit scope-creep.
Not reached: HN threads, X/Bluesky/Threads/Mastodon/LinkedIn, Zvi comments, lucumr blog, Theo letter original.
