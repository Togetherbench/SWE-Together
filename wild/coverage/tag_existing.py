"""Tag each existing SWE-Together task's user corrections with the wild failure-mode taxonomy."""
import json, pathlib, subprocess, re, concurrent.futures as cf
CATS = "ignores_instructions, destructive_edit, fabrication_false_claim, premature_completion, non_converging_loop, scope_creep_overreach, speculation_without_verification, context_memory_loss, tool_misuse, verbosity_communication, laziness_refusal, wrong_solution_or_bug, missing_requirement, other"
tasks = sorted(p for p in pathlib.Path("/home/user/SWE-Together/tasks").iterdir() if (p / "user_simulation_prompt.md").exists())
out = pathlib.Path("existing_tags.jsonl"); done = {json.loads(l)["task"] for l in out.read_text().splitlines()} if out.exists() else set()
def tag(p):
    usp = (p / "user_simulation_prompt.md").read_text()[:30000]
    prompt = (f"Below is the user-simulation spec of a benchmark task derived from a real coding session. It lists the real user's follow-up messages and the conditions that trigger them.\n"
              f"For EACH follow-up message that corrects or pushes back on the agent, assign ONE category from: {CATS}.\n"
              "New requirements or clarifications that are not reactions to an agent mistake get 'missing_requirement'.\n"
              'Return only JSON: {"corrections":[{"id":"T2","category":"...","why":"<=12 words"}]}\n\n' + usp)
    r = subprocess.run(["claude", "-p", "--model", "claude-sonnet-5-5", "--tools", "", "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}'],
                       input=prompt, capture_output=True, text=True, timeout=600)
    m = re.search(r"\{.*\}", r.stdout, re.S)
    try: return {"task": p.name, **json.loads(m.group(0))}
    except Exception: return {"task": p.name, "error": r.stdout[-300:]}
with cf.ThreadPoolExecutor(8) as ex, out.open("a") as f:
    for res in ex.map(tag, [p for p in tasks if p.name not in done]):
        f.write(json.dumps(res) + "\n"); f.flush()
