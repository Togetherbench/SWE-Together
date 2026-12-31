"""Candidate gate emitter for agent-swarm-task-4a881b (audit/4a881b-candidate).

Writes one canonical gate per configured test id to <logs>/gates.json (JSON lines)
and the gate-derived reward to <logs>/canonical_reward.txt.

Semantics (task-local, documented in the candidate patch):
  * F2P gate passes iff the parsed status is PASSED.
  * P2P gate passes iff the parsed status is PASSED. A MISSING P2P test counts as
    a failure (legacy test.sh ignores missing P2P tests; that is a shared-harness
    issue proposed separately).
  * canonical reward = (#F2P passed / #F2P), or 0.0 if any P2P gate fails.

Only stdlib is used, so it does not depend on PyYAML.
"""
import json
import sys

cfg_path, log_path, logs_dir, eval_dir = sys.argv[1:5]
sys.path.insert(0, eval_dir)
sys.dont_write_bytecode = True
from log_parsers import NAME_TO_PARSER  # noqa: E402

cfg = json.load(open(cfg_path))
parser = NAME_TO_PARSER[cfg["log_parser"]]
parsed = parser(open(log_path).read())

f2p = cfg.get("FAIL_TO_PASS", [])
p2p = cfg.get("PASS_TO_PASS", [])
if not f2p:
    raise SystemExit("emit_gates: candidate config must define FAIL_TO_PASS")

gates = []
for kind, ids in (("F2P", f2p), ("P2P", p2p)):
    for test_id in ids:
        status = parsed.get(test_id, "MISSING")
        gates.append({"id": test_id, "kind": kind, "passed": status == "PASSED", "detail": status})

f2p_passed = sum(1 for g in gates if g["kind"] == "F2P" and g["passed"])
p2p_failed = sum(1 for g in gates if g["kind"] == "P2P" and not g["passed"])
reward = 0.0 if p2p_failed else f2p_passed / len(f2p)

# One JSON document: the shared auto_gate_bridge decides JSON vs JSON-lines by
# the first character, so a JSON-lines file starting with "{" crashes it.
with open(f"{logs_dir}/gates.json", "w") as fh:
    json.dump({"gates": gates}, fh, ensure_ascii=False, indent=1)
    fh.write("\n")
with open(f"{logs_dir}/canonical_reward.txt", "w") as fh:
    fh.write(f"{reward:.6f}\n")
print(f"[emit_gates] F2P {f2p_passed}/{len(f2p)}  P2P_failed={p2p_failed}  canonical_reward={reward:.6f}")
