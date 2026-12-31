# Candidate validation v4 — agent-swarm-task-4a881b (branch audit/4a881b-candidate)

Pinned image digest: sha256:db8576eb44d3b82c9cb7f0173c9f749702f565a2fd82689d0c587a8aa0dbd959 (untouched).
Derived audit image (PyYAML added): audit4a881b-candidate:local, image ID cec0288614c0…
Scored set: 27 F2P + 14 P2P = 41 gates. Verifier: official test.sh path via fresh container per run.

| Scenario | Reward (legacy = canonical emitter) | F2P | P2P failed | Wall (s) |
|---|---|---|---|---|
| Untouched baseline (derived image) | 0.000000 | 0/27 | 0 | 2.3 |
| Untouched baseline (pinned image, no PyYAML) | 0.000000 | 0/27 | 0 | 2.2 |
| Authoritative reference (real diff 58f2aa27d) | 1.000000 | 27/27 | 0 | 2.9 |
| Reconstructed reference patch | 1.000000 | 27/27 | 0 | 2.8 |
| Negative control (feature tests, no implementation) | 0.000000 | 0/27 | 0 | 2.1 |
| Regression control (recurring lastRunAt removed) | 0.000000 | 27/27 | 1 | 3.4 |
| Partial: executeSchedule branch removed | 0.925926 | 25/27 | 0 | 3.0 |
| Partial: runScheduleNow branch removed | 0.888889 | 24/27 | 0 | 2.9 |
| Partial: recovery branch removed | 0.962963 | 26/27 | 0 | 2.9 |
| Partial: error-handler branch removed | 0.962963 | 26/27 | 0 | 6.9 |
| Targeted: exactly-one-of (both) check removed | 0.000000 | 27/27 | 1 (rejection control) | 3.0 |
| Targeted: past-runAt check removed | 0.000000 | 27/27 | 1 (rejection control) | 3.3 |
| Targeted: executed-one-time update guard removed | 0.962963 | 26/27 | 0 | 3.0 |

Interpretation: full credit only for the reference-equivalent implementation; partial implementations receive proportional credit; regressions zero the reward.

Before (original config, same mutants, from audit): regression 0.875; no-runNow 1.0; no-executeSchedule 1.0; negative control 1.0; untouched baseline 1.0.

Run artifacts (not committed; kept as evidence): scratchpad `cand/runs/v4-*/` (summary.txt, verifier_stdout.log, logs/gates.json, logs/canonical_reward.txt, config and test.sh sha256 in summary).
Config sha256 (candidate install_config.json) and manifest sha256 are recorded in each summary.txt.

Unit tests: `python3.12 -m unittest audit/4a881b/tests/test_candidate_config.py` → 17 tests OK.

## Reconstructed patch (step 7)
After whitespace and trailing-comma normalization, its source files equal the real commit's. The only missing content is the plan markdown (373 lines), which contains no code. The reconstructed patch therefore does not change functional scoring; its 1.0 is consistent with the real commit.

## Host-side canonicalizer (step 6)
NOT accessible. Searched: all refs of the harness repo (including remote-tracking branches), home-directory project folders (dev/, research-bostrom/, .hermes, .codex), and the initial commit. No definition of canonicalize_reward_from_gates, per_turn_replay.py, or oracle_replay.py exists. Only the comment in the bridge text references it. The canonical values above come from the candidate emitter, which reconstructs the documented formula. They are NOT evidence of host-side correctness.

## Residual issues
- R27: the plan requires updating runAt on a not-yet-executed one-time schedule; the reference does not implement it. Not in scoring. Decision needed: implement (reference lacks it) or drop from spec.
- R5 (migration of existing rows), R20 (HTTP PUT), R28 (UI): no scored test.
- R15 (past runAt) and the neither/both checks are regression-type controls; base also rejects them (for lack of cron), so they cannot show improvement.
- Original G1–G9 structural checks are no longer scored (see TRACEABILITY.md).
- Shared-harness issues (bridge JSON detection, silent PyYAML skip, legacy P2P missing rule) remain in the separate proposal commit 8f824e0, unchanged.
- No PR, no push, no changes to other tasks or the registered protocol.
