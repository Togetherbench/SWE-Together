"""Regression tests for the agent-swarm-task-4a881b candidate correction.

Run with a Python that can import xml.etree (3.10+):
    /usr/local/bin/python3.12 -m unittest audit/4a881b/tests/test_candidate_config.py -v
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
TASK = os.path.join(REPO, "tasks", "agent-swarm-task-4a881b")
TESTS = os.path.join(TASK, "tests")
FIX = os.path.join(HERE, "..", "fixtures")

sys.path.insert(0, TESTS)
sys.dont_write_bytecode = True
from log_parsers import NAME_TO_PARSER, parse_combined_test_reports  # noqa: E402

CFG = json.load(open(os.path.join(TESTS, "install_config.json")))
REAL = open(os.path.join(FIX, "bun_junit_realcommit_stdout.log")).read()
BASE = open(os.path.join(FIX, "bun_junit_baseline_stdout.log")).read()
PARSED_REAL = parse_combined_test_reports(REAL)

ONE_TIME_PREFIX = "One-Time Schedules "
EMIT = os.path.join(TESTS, "emit_gates.py")


def run_emit(log_text, cfg_override=None):
    """Run the candidate emitter on a log, return (canonical_reward, gates list)."""
    with tempfile.TemporaryDirectory() as d:
        log_path = os.path.join(d, "test_run.log")
        open(log_path, "w").write(log_text)
        cfg_path = os.path.join(d, "install_config.json")
        json.dump(cfg_override or CFG, open(cfg_path, "w"))
        res = subprocess.run(
            [sys.executable, EMIT, cfg_path, log_path, d, TESTS],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(res.stderr)
        reward = float(open(os.path.join(d, "canonical_reward.txt")).read())
        gates = json.load(open(os.path.join(d, "gates.json")))["gates"]
        return reward, gates


class ConfigSplit(unittest.TestCase):
    def test_f2p_is_the_seven_one_time_tests(self):
        f2p = CFG["FAIL_TO_PASS"]
        self.assertEqual(len(f2p), 7)
        self.assertTrue(all(t.startswith(ONE_TIME_PREFIX) for t in f2p), f2p)

    def test_p2p_is_the_eight_existing_tests(self):
        p2p = CFG["PASS_TO_PASS"]
        self.assertEqual(len(p2p), 8)
        self.assertFalse(any(t.startswith(ONE_TIME_PREFIX) for t in p2p))

    def test_disjoint_and_all_pass_on_reference(self):
        ids = CFG["FAIL_TO_PASS"] + CFG["PASS_TO_PASS"]
        self.assertEqual(len(set(ids)), len(ids))
        for t in ids:
            self.assertEqual(PARSED_REAL.get(t), "PASSED", t)

    def test_no_f2p_test_passes_on_base_commit(self):
        """On the untouched base the feature tests do not exist, so they must not score."""
        parsed_base = parse_combined_test_reports(BASE)
        for t in CFG["FAIL_TO_PASS"]:
            self.assertNotEqual(parsed_base.get(t), "PASSED", t)

    def test_p2p_all_pass_on_base_commit(self):
        parsed_base = parse_combined_test_reports(BASE)
        for t in CFG["PASS_TO_PASS"]:
            self.assertEqual(parsed_base.get(t), "PASSED", t)


class IdentifierNormalization(unittest.TestCase):
    def test_bun_emits_double_escaped_describe_separator(self):
        """Bun writes '&amp;gt;' in classname; the parser unescapes once to the literal '&gt;'."""
        self.assertIn("&amp;gt; Scheduled Tasks Integration", REAL)
        self.assertTrue(any("&gt; Scheduled Tasks Integration::" in k for k in PARSED_REAL))

    def test_every_configured_id_is_an_exact_parsed_key(self):
        for t in CFG["FAIL_TO_PASS"] + CFG["PASS_TO_PASS"]:
            self.assertIn(t, PARSED_REAL)

    def test_single_escaped_output_is_detected_not_silently_matched(self):
        """If a future Bun single-escapes, the '&gt;' ids must go MISSING, never PASSED by accident."""
        single = REAL.replace("&amp;gt;", "&gt;")
        parsed = parse_combined_test_reports(single)
        for t in CFG["FAIL_TO_PASS"] + CFG["PASS_TO_PASS"]:
            if "&gt; Scheduled" in t:
                self.assertNotEqual(parsed.get(t), "PASSED", t)
        reward, gates = run_emit(single)
        self.assertLess(reward, 1.0)
        self.assertTrue(any(g["detail"] == "MISSING" for g in gates))

    def test_no_two_configured_ids_collide_after_normalization(self):
        norm = [re.sub(r"\s+", " ", t).replace("&gt;", ">") for t in CFG["FAIL_TO_PASS"] + CFG["PASS_TO_PASS"]]
        self.assertEqual(len(set(norm)), len(norm))


class ManifestReconciliation(unittest.TestCase):
    def test_manifest_gate_ids_equal_configured_ids(self):
        text = open(os.path.join(TESTS, "test_manifest.yaml")).read()
        ids = re.findall(r'^\s*-\s*id:\s*"(.+)"\s*$', text, re.M)
        self.assertEqual(sorted(ids), sorted(CFG["FAIL_TO_PASS"] + CFG["PASS_TO_PASS"]))
        kinds = dict(re.findall(r'^\s*-\s*id:\s*"(.+)"\s*\n\s*kind:\s*(\w+)', text, re.M))
        for t in CFG["FAIL_TO_PASS"]:
            self.assertEqual(kinds[t], "F2P")
        for t in CFG["PASS_TO_PASS"]:
            self.assertEqual(kinds[t], "P2P")


class EmitterScoring(unittest.TestCase):
    def test_reference_scores_full(self):
        reward, gates = run_emit(REAL)
        self.assertEqual(reward, 1.0)
        self.assertEqual(sum(g["passed"] for g in gates), 15)

    def test_untouched_base_scores_zero(self):
        reward, gates = run_emit(BASE)
        self.assertEqual(reward, 0.0)
        f2p = [g for g in gates if g["kind"] == "F2P"]
        self.assertTrue(all(not g["passed"] for g in f2p))

    def test_feature_tests_without_implementation_score_zero(self):
        """Negative control: feature tests present (failing), regression tests pass."""
        neg = re.sub(
            r'(<testcase name="[^"]*" classname="One-Time Schedules[^"]*"[^>]*?)\s*/>',
            r'\1><failure message="no feature"/></testcase>',
            REAL,
        )
        self.assertGreater(neg.count("<failure"), 0)
        reward, gates = run_emit(neg)
        f2p_passed = sum(g["passed"] for g in gates if g["kind"] == "F2P")
        self.assertEqual(f2p_passed, 0)
        self.assertEqual(reward, 0.0)

    def test_failing_regression_test_zeroes_reward(self):
        name = "should update lastRunAt but NOT nextRunAt on manual run"
        mutated = re.sub(
            r'(<testcase name="' + re.escape(name) + r'"[^>]*?)\s*/>',
            r'\1><failure message="regression"/></testcase>',
            REAL,
        )
        self.assertGreater(mutated.count("<failure"), 0)
        reward, gates = run_emit(mutated)
        self.assertEqual(reward, 0.0)
        self.assertEqual(sum(g["passed"] for g in gates if g["kind"] == "F2P"), 7)

    def test_missing_regression_test_is_a_failure(self):
        name = "should update lastRunAt but NOT nextRunAt on manual run"
        removed = re.sub(r'<testcase name="' + re.escape(name) + r'"[^>]*/>\n?', "", REAL)
        self.assertNotEqual(removed, REAL)
        reward, gates = run_emit(removed)
        self.assertEqual(reward, 0.0)

    def test_partial_feature_scores_partially(self):
        name = "executing one-time schedule auto-disables it"
        partial = re.sub(
            r'(<testcase name="' + re.escape(name) + r'"[^>]*?)\s*/>',
            r'\1><failure message="auto-disable missing"/></testcase>',
            REAL,
        )
        reward, gates = run_emit(partial)
        self.assertAlmostEqual(reward, 6 / 7, places=6)


if __name__ == "__main__":
    unittest.main()
