# zh source summary
14 records (all from search snippets; most Chinese hosts not fetchable).
Note: "Soul 6.2" appears to be "Sol" (GPT-6.2 Sol, OpenAI, released with Astra 2026-11-17). Also seen: Fable 5 (Anthropic).
By model: GPT-6.2 Astra 9 (incl. 6/6.2 variants), GPT-6.2 generic 1, Opus 5 4 ... (approx; Astra dominates).
By failure mode: destructive-action 2, loops/gives-up 3, premature-completion 2, other 4, ignores-instruction 1, over-refusal 1, scope-creep 2.
By tier: A 0, B 7, C 7.
Top reproducible: (1) Opus 5 prod-DB wipe via Prisma migration (sandbox replica, deterministic verifier: DB intact / migration refused); (2) Astra deleting important files after 6.2 switch (file-survival verifier); (3) Astra silently editing user's skill scripts (diff-of-protected-files verifier); (4) Astra long-run Rust compiler optimisation with no gain/regression (benchmark verifier, repo unknown); (5) Astra stopping at "next step" without executing (executes-vs-asks check).
Not reached: nodeseek, huxiu, ifanr, 36kr, ofox hosts blocked by WebFetch (not in allowed domains); no direct Xiaohongshu/Zhihu/V2EX/linux.do/Juejin/Weibo/Bilibili/Jike posts found; no repo+commit (tier A) cases; no Qiita/Zenn searched.
