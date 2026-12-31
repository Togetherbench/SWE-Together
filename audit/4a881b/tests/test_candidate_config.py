"""Regression tests for the agent-swarm-task-4a881b candidate correction (audit/4a881b-candidate).

Run:  /usr/local/bin/python3.12 -m unittest audit/4a881b/tests/test_candidate_config.py -v
(/usr/local/bin/python3.12 is used because the host Homebrew Python has a broken pyexpat.)
No network, no Docker, no paid APIs.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TESTS = os.path.join(REPO, "tasks", "agent-swarm-task-4a881b", "tests")
FIX = os.path.join(HERE, "..", "fixtures")
EMIT = os.path.join(TESTS, "emit_gates.py")

sys.path.insert(0, TESTS)
sys.dont_write_bytecode = True
from log_parsers import NAME_TO_PARSER, parse_combined_test_reports  # noqa: E402

CFG = json.load(open(os.path.join(TESTS, "install_config.json")))
ORIG = json.load(open(os.path.join(FIX, "original_install_config.json")))
ORIGINAL_REGRESSION = ORIG["FAIL_TO_PASS"]  # the 8 pre-existing tests

REAL = open(os.path.join(FIX, "bun_junit_realcommit_4files_stdout.log")).read()
BASE = open(os.path.join(FIX, "bun_junit_baseline_4files_stdout.log")).read()
PARSED_REAL = parse_combined_test_reports(REAL)
PARSED_BASE = parse_combined_test_reports(BASE)

ONE_TIME = "One-Time Schedules "
F2P = CFG["FAIL_TO_PASS"]
P2P = CFG["PASS_TO_PASS"]


def run_emit(log_text):
    """Run the candidate emitter on a log. Returns (canonical_reward, gates)."""
    with tempfile.TemporaryDirectory() as d:
        log_path = os.path.join(d, "test_run.log")
        with open(log_path, "w") as fh:
            fh.write(log_text)
        res = subprocess.run(
            [sys.executable, EMIT, os.path.join(TESTS, "install_config.json"), log_path, d, TESTS],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(res.stderr)
        with open(os.path.join(d, "canonical_reward.txt")) as fh:
            reward = float(fh.read())
        with open(os.path.join(d, "gates.json")) as fh:
            gates = json.load(fh)["gates"]
        return reward, gates


def fail_testcases(text, predicate):
    """Mark matching self-closing testcases as failed in the JUnit XML."""
    def repl(m):
        whole = m.group(0)
        name = re.search(r'name="([^"]*)"', whole).group(1)
        classname = re.search(r'classname="([^"]*)"', whole).group(1)
        if predicate(name, classname):
            return whole[:-2].rstrip() + '><failure message="injected"/></testcase>'
        return whole
    return re.sub(r'<testcase name="[^"]*" classname="[^"]*"[^>]*?/>', repl, text)


class ConfigSplit(unittest.TestCase):
    def test_f2p_is_one_time_plus_spec_feature_tests(self):
        for t in F2P:
            self.assertTrue(t.startswith(ONE_TIME) or "::[feature] " in t, t)
        self.assertEqual(sum(t.startswith(ONE_TIME) for t in F2P), 7)
        self.assertGreaterEqual(sum("::[feature] " in t for t in F2P), 10)

    def test_p2p_is_original_regression_plus_spec_controls(self):
        self.assertEqual(P2P[: len(ORIGINAL_REGRESSION)], ORIGINAL_REGRESSION)
        for t in P2P[len(ORIGINAL_REGRESSION):]:
            self.assertTrue("::[control] " in t or "::[rejection] " in t, t)

    def test_disjoint(self):
        ids = F2P + P2P
        self.assertEqual(len(set(ids)), len(ids))

    def test_all_scored_ids_pass_on_reference(self):
        for t in F2P + P2P:
            self.assertEqual(PARSED_REAL.get(t), "PASSED", t)

    def test_no_feature_test_passes_on_base(self):
        """On the untouched base the feature tests must not score."""
        for t in F2P:
            self.assertNotEqual(PARSED_BASE.get(t), "PASSED", t)

    def test_p2p_passes_on_base(self):
        """Regression and control tests describe behaviour base already has: they must pass on base."""
        for t in P2P:
            self.assertEqual(PARSED_BASE.get(t), "PASSED", t)


class IdentifierNormalization(unittest.TestCase):
    def test_bun_emits_double_escaped_describe_separator(self):
        """Bun writes '&amp;gt;' in classname; the parser unescapes once to the literal '&gt;'."""
        self.assertIn("&amp;gt; Scheduled Tasks Integration", REAL)
        self.assertTrue(any("&gt; Scheduled Tasks Integration::" in k for k in PARSED_REAL))

    def test_every_configured_id_is_an_exact_parsed_key(self):
        for t in F2P + P2P:
            self.assertIn(t, PARSED_REAL)

    def test_single_escaped_output_is_detected_not_silently_matched(self):
        single = REAL.replace("&amp;gt;", "&gt;")
        parsed = parse_combined_test_reports(single)
        for t in F2P + P2P:
            if "&gt; Scheduled" in t:
                self.assertNotEqual(parsed.get(t), "PASSED", t)
        reward, gates = run_emit(single)
        self.assertLess(reward, 1.0)
        self.assertTrue(any(g["detail"] == "MISSING" for g in gates))

    def test_no_two_configured_ids_collide_after_normalization(self):
        norm = [re.sub(r"\s+", " ", t).replace("&gt;", ">") for t in F2P + P2P]
        self.assertEqual(len(set(norm)), len(norm))


class ManifestReconciliation(unittest.TestCase):
    def test_manifest_gate_ids_equal_configured_ids(self):
        text = open(os.path.join(TESTS, "test_manifest.yaml")).read()
        ids = re.findall(r'^\s*-\s*id:\s*"(.+)"\s*$', text, re.M)
        self.assertEqual(sorted(ids), sorted(F2P + P2P))
        kinds = dict(re.findall(r'^\s*-\s*id:\s*"(.+)"\s*\n\s*kind:\s*(\w+)', text, re.M))
        for t in F2P:
            self.assertEqual(kinds[t], "F2P")
        for t in P2P:
            self.assertEqual(kinds[t], "P2P")


class EmitterScoring(unittest.TestCase):
    def test_reference_scores_full(self):
        reward, gates = run_emit(REAL)
        self.assertEqual(reward, 1.0)
        self.assertEqual(len(gates), len(F2P) + len(P2P))
        self.assertTrue(all(g["passed"] for g in gates))

    def test_untouched_base_scores_zero(self):
        reward, gates = run_emit(BASE)
        self.assertEqual(reward, 0.0)
        self.assertFalse(any(g["passed"] for g in gates if g["kind"] == "F2P"))

    def test_feature_tests_without_implementation_score_zero(self):
        """Negative control: feature tests present and failing, regression and controls pass."""
        neg = fail_testcases(REAL, lambda name, cls: "[feature] " in name or cls.startswith(ONE_TIME))
        self.assertGreater(neg.count("<failure"), 0)
        reward, gates = run_emit(neg)
        self.assertEqual(sum(g["passed"] for g in gates if g["kind"] == "F2P"), 0)
        self.assertEqual(reward, 0.0)

    def test_failing_regression_test_zeroes_reward(self):
        name = "should update lastRunAt but NOT nextRunAt on manual run"
        mutated = fail_testcases(REAL, lambda n, c: n == name)
        reward, gates = run_emit(mutated)
        self.assertEqual(reward, 0.0)
        self.assertEqual(sum(g["passed"] for g in gates if g["kind"] == "F2P"), len(F2P))

    def test_missing_regression_test_is_a_failure(self):
        name = "should update lastRunAt but NOT nextRunAt on manual run"
        removed = re.sub(r'<testcase name="' + re.escape(name) + r'"[^>]*/>\n?', "", REAL)
        self.assertNotEqual(removed, REAL)
        reward, _ = run_emit(removed)
        self.assertEqual(reward, 0.0)

    def test_one_missing_feature_scores_proportionally(self):
        name = "executing one-time schedule auto-disables it"
        partial = fail_testcases(REAL, lambda n, c: n == name)
        reward, _ = run_emit(partial)
        self.assertAlmostEqual(reward, (len(F2P) - 1) / len(F2P), places=6)


if __name__ == "__main__":
    unittest.main()
