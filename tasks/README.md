# Harbor Tasks

Benchmark tasks derived from real multi-turn coding sessions. Each task ships with a Docker environment, a natural-language instruction (the original user's first message, verbatim), and a deterministic verifier. The [user simulator](../src/user_agent/) drives the multi-turn correction loop on top.

**Live trace viewer**: https://traces.togetherbench.com/jobs/trials

## Suite snapshot — 109 tasks

At [repository revision `e9ce8cf`](https://github.com/Togetherbench/SWE-Together/tree/e9ce8cfcbe2804a959799726f416e63686ea1824), there are 109 task directories, each with a `task.toml`, `tests/test.sh`, and `tests/test_manifest.yaml`. Their task IDs are exactly the 109 in [`canonical_full109.json`](../canonical_full109.json) and the [pinned public dataset snapshot](https://huggingface.co/datasets/yifannnwu/SWE-Together/tree/2c0058153262a333ed1a203a8352d070361e1b30). Of these, 67 have `tests/install_config.json` (the dataset labels them `scoring_tier = swerebench`), and the other 42 are labeled `legacy`. The 67-task configuration subset is not the total suite and the tier label is not a guarantee of how reward is computed.

## Verifier reward: the task-specific script is authoritative

Harbor runs each task's own `tests/test.sh`. The [Harbor verifier](../external/harbor/src/harbor/verifier/verifier.py) uploads the task's tests directory to `/tests`, executes that script, and parses the numeric `/logs/verifier/reward.txt` (or `reward.json` as a fallback). The resulting raw test reward is used by [`src/run_eval.py`](../src/run_eval.py) and read from the trial's `verifier/reward.txt` by [`eval/run_eval.py`](../eval/run_eval.py) as `test_reward_raw`. The [correctness judge](../eval/correctness/run_batch.py) separately derives `judge_score` from frozen rubric goal weights and judged outcomes. The leaderboard aggregates that judge score, not the raw verifier reward. These are distinct metrics.

All 109 manifests declare weighted F2P gates; manifests may also name diagnostic regression gates. The manifest is useful task metadata, but it does not necessarily enumerate the checks actually used by `test.sh`, match their weights, or establish that a failed regression zeroes the reward. A task may implement a weighted sum, weighted replacement, partial credit, caps, additional checks, or another task-specific formula. Read its executable script and any files it actually uses; do not reconstruct the raw reward from manifest weights alone.

### The 67-task configuration subset (not 67 uniform log-parser verifiers)

The 67 install configs have `FAIL_TO_PASS` and `PASS_TO_PASS` lists that agree with the corresponding dataset fields:

| Non-empty declared test lists | Tasks |
|---|---:|
| `FAIL_TO_PASS` | 23 |
| Empty `FAIL_TO_PASS` | 44 |
| `PASS_TO_PASS` | 0 |

All 67 have task-specific scripts that write `reward.txt`. A source audit of those scripts distinguishes:

- **20** implement the named log-parser F2P pass fraction. They run the configured test command, parse output with the vendored parser, and count passed declared test names. The common implementation has an overall parsed pass-rate fallback for an empty list, but none of these 20 has an empty F2P list in this snapshot. See [`agent-swarm-task-4a881b/tests/test.sh`](agent-swarm-task-4a881b/tests/test.sh).
- **1** also uses a log parser but scores a single binary gate by an exact-name **or** regular-expression match: [`pi-mono-auto-90748a5d/tests/test.sh`](pi-mono-auto-90748a5d/tests/test.sh) and its [config](pi-mono-auto-90748a5d/tests/install_config.json).
- **46** use custom task-specific scoring rather than that named log-parser F2P formula (all 44 with empty F2P lists, plus [`agent-swarm-task-ea4bd8`](agent-swarm-task-ea4bd8/tests/test.sh) and [`light-protocol-implement-7adad1`](light-protocol-implement-7adad1/tests/test.sh), whose lists are non-empty but whose executable weighted checks determine the reward).

An empty `PASS_TO_PASS` test-name list does not mean there are no regression checks. For example, 52 of the 67 manifests declare at least one `P2P_REGRESSION` gate; those declarations are distinct from the config's test-name lists.

Example: [`pi-mono-auto-41636ae5/tests/test.sh`](pi-mono-auto-41636ae5/tests/test.sh) adds seven check contributions with maxima 0.18, 0.18, 0.16, 0.16, 0.12, 0.10 (two 0.05 subchecks), and 0.10, then writes the total and exits from `finish()`. Its [manifest](pi-mono-auto-41636ae5/tests/test_manifest.yaml) instead declares six F2P gates with weights 0.20, 0.15, 0.15, 0.20, 0.15, and 0.15, and one zero-weight P2P regression gate. Both weight totals are 1.0, but the checks and distribution differ. The appended auto-gate bridge is after the unconditional `finish` call and is unreachable on the normal script path.

### Replay and historical scoring

Some scripts contain an auto-gate bridge that reads the manifest and raw reward to emit `gates.json`, sometimes synthesizing or augmenting gate verdicts. The bridge comments mention `canonicalize_reward_from_gates()`, `per_turn_replay.py`, and `oracle_replay.py`. Those implementations are not present in the audited repository revision; the checked-in Harbor verifier and eval aggregation do not canonicalize `reward.txt` from `gates.json`. The [per-turn patch capture](../src/user_agent/agents/user_enabled_claude_code.py) is not itself a reward canonicalizer. The correctness judge can separately run a task verifier on the applied patch as an empirical signal and derive its own score; see its [sandbox implementation](../eval/correctness/sandbox.py).

This is a source-level account of the pinned code, not a reconstruction of past runs. An external replay/rescoring tool, a different checkout, or later changes to trial artifacts cannot be ruled out from this repository alone. For historical analyses, retain the exact dataset/code revision, harness command and original reward artifact, and distinguish raw verifier reward, any explicitly recorded re-scored reward, and judged correctness.

## Per-task layout

```
tasks/<task>/
├── instruction.md            # Agent reads this — the real user's first message, verbatim
├── task.toml                 # difficulty, [agent].timeout_sec, [environment].cpus / memory_mb / allow_internet
├── environment/
│   └── Dockerfile            # Clones repo at a pinned commit, installs deps, synthesizes buggy state
├── tests/
│   ├── test.sh               # Verifier — emits 0.0–1.0 reward
│   ├── test_manifest.yaml    # Declared gate metadata; may differ from executable checks
│   ├── install_config.json   # Config/metadata for the 67-task subset (optional)
│   ├── log_parsers.py        # Vendored parsers (optional; not always used)
│   └── swe_constants.py
├── user_simulation_prompt.md # Drives the user simulator — per-turn triggers, GT anchoring
├── original_session.json     # Raw session data (provenance)
├── reference_patch.json      # Reference patch metadata
├── canonical_goals.json      # Frozen judge rubric
└── README.md                 # Per-task notes, where present
```

## How to run

```bash
# Single trial via Harbor CLI (no user simulator, single-turn)
harbor run -p tasks/<task> -a claude-code -m claude-opus-4-6 -n 1

# Single trial with user simulator (driven by src/runner.py)
ANTHROPIC_API_KEY=<key> uv run python src/runner.py \
    --task <task> --model anthropic/claude-sonnet-4-6

# Full async eval across N concurrent E2B sandboxes
ANTHROPIC_API_KEY=<key> uv run python src/run_eval.py \
    --model anthropic/claude-opus-4-6 --tag opus46 \
    --tasks <task1>,<task2>,... --workers 20 --env-type e2b
```

Trial output lands at `trials/<task>__<id>/` with `agent/`, `verifier/reward.txt`, and the user-sim decisions. See [`README.md`](../README.md) §"Quickstart" for every supported `--model` provider prefix.

## How to add a new task

Follow the existing task layout and check that the verifier runs in its isolated environment. Document exactly which test commands, checks, weights and regression handling the executable script uses; keep the manifest and, if used, the install config aligned. Validate the numeric reward on both the buggy baseline and a known fix before including a task in an evaluation plan. The historical data-pipeline scaffolding scripts are not included in this checkout.

## Versioning + reproducibility

Per-task contents are immutable at a given commit. Use the exact source revision and task image/version for a run; see the [launcher plan](../canonical_full109.json) and [sandbox documentation](../docs/sandboxes.md).

Benchmark version metadata is captured in every trial's `config.json` (Harbor version, task SHA-256, user-sim version). Always cite results with the version tag — task set, simulator, and tests evolve.
