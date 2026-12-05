"""Classify complaint issues with Claude Code CLI (headless). Usage: python3 classify.py pool.json out.jsonl"""
import json, subprocess, sys, concurrent.futures as cf, pathlib, re
pool = json.load(open(sys.argv[1])); out = pathlib.Path(sys.argv[2])
done = {json.loads(l)["key"] for l in out.read_text().splitlines()} if out.exists() else set()
PROMPT = """You are triaging GitHub issues that complain about coding-agent MODEL behavior, to build a benchmark of real, reproducible agent failures.
For EACH issue below return one JSON object (all in a JSON array, same order, nothing else) with keys:
key (copy), is_model_behavior (bool: the complaint is about what the model did/decided, not a harness crash, billing, UI, auth, rate limit, routing/label bug),
models (list of model names the reporter blames), harness ("claude-code"|"codex-cli"|"codex-app"|"opencode"|"other"|"unknown"), harness_version (string or null),
failure_mode (<=15 words, concrete), category (one of: ignores_instructions, destructive_edit, fabrication_false_claim, premature_completion, non_converging_loop, scope_creep_overreach, speculation_without_verification, context_memory_loss, tool_misuse, verbosity_communication, laziness_refusal, other),
public_repo (URL or null — only if a specific public codebase where it happened is named), commit_or_version (string or null),
has_transcript (bool: includes conversation log/JSONL/session excerpt), has_user_prompt (bool: the actual user instruction text is quoted),
task_concrete (bool: enough detail to recreate the coding task), language (string or null),
repro_score (0-3: 0 impossible, 1 failure mode only, 2 could synthesize a faithful similar task, 3 exact repo+prompt+expected outcome available),
summary (<=40 words).
ISSUES:
"""
def run(batch):
    txt = PROMPT + "\n\n".join(f"=== key={a['src']}#{a['number']} | {a['title']} | created {a['created_at'][:10]} | labels={a['labels']}\n{(a['body'] or '')[:6000]}" for a in batch)
    for _ in range(2):
        r = subprocess.run(["claude","-p","--model","claude-sonnet-5-5","--output-format","text"],input=txt,capture_output=True,text=True,timeout=900)
        m = re.search(r"\[.*\]", r.stdout, re.S)
        try: return json.loads(m.group(0))
        except Exception: continue
    return []
todo = [a for a in pool if f"{a['src']}#{a['number']}" not in done]
batches = [todo[i:i+8] for i in range(0, len(todo), 8)]
with cf.ThreadPoolExecutor(10) as ex, out.open("a") as f:
    for res in ex.map(run, batches):
        for o in res: f.write(json.dumps(o)+"\n")
        f.flush(); print(len(res), end=" ", flush=True)
