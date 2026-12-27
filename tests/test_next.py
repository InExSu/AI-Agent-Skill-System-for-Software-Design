"""Resume by projecting the existing DRAKON plan, without a second dispatcher."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import design
from design import ROOT, SYSTEM, read_json


def passed(step):
    step.update(status="passed", evidence="private test output")


class NextTests(unittest.TestCase):
    def setUp(self):
        self.report = design.plan(dict(task="fix", model="hierarchy", effects=True, ui=True))
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "report.json"

    def run_cli(self, code, *args):
        data = json.dumps(self.report)
        self.path.write_text(data)
        proc = subprocess.run([sys.executable, ROOT / "design.py", "next", self.path, *args],
                              capture_output=True, text=True, cwd=self.path.parent, timeout=10)
        self.assertEqual(code, proc.returncode, proc.stderr)
        self.assertEqual(data, self.path.read_text())
        self.assertNotIn("private test output", proc.stdout + proc.stderr)
        return proc.stdout

    def test_first_and_finished(self):
        self.assertIn("[baseline]", self.run_cli(0))
        with self.assertRaises(ValueError):
            design.check_report(self.report)
        passed(self.report["steps"][0])
        self.run_cli(2, "--json")
        self.report["revision"] = "build-7"
        self.run_cli(2, "--revision", "other")
        result = json.loads(self.run_cli(0, "--json", "--revision", "build-7"))
        self.assertEqual(("pending", "red", 2), (result["state"], result["id"], result["position"]))
        self.assertEqual(["skills/tdd-bugfix/SKILL.md"], result["read"])
        for step in self.report["steps"]:
            passed(step)
        self.assertEqual("complete", json.loads(self.run_cli(0, "--json"))["state"])

    def test_stop_on_first_gap_and_validate_whole_report(self):
        self.report["revision"] = "build-7"
        for step in self.report["steps"]:
            passed(step)
        for status in ("blocked", "failed", "passed"):
            self.report["steps"][1].update(status=status, evidence=" ")
            result = json.loads(self.run_cli(1, "--json"))
            self.assertEqual("red", result["id"])
            self.assertEqual("missing-evidence" if status == "passed" else status, result["state"])
        self.report["steps"][-1]["read"] = ["another.md"]
        self.run_cli(2, "--json")

    def test_model_guides_and_plan_order(self):
        expected = dict(plain=[], native=["interpreter.md"], hierarchy=["hierarchy.md"],
                        parallel=["control-data-contract.md"], composition=["composition.md"])
        domains = design.machine().o_model["domains"]
        cases = 0
        for values in itertools.product(*domains.values()):
            report = design.plan(dict(zip(domains, values)))
            report["revision"] = "test"
            model = report["input"]["model"]
            for i, step in enumerate(report["steps"]):
                if step["id"] == model:
                    result = design.next_step(report)
                    self.assertEqual((model, i+1), (result["id"], result["position"]))
                    self.assertEqual(expected[model], [Path(p).name for p in result["guides"]])
                    self.assertEqual(step["read"], result["read"])
                    self.assertNotIn("evidence", result)
                    break
                passed(step)
            else:
                self.fail("Missing model action")
            cases += 1
        self.assertEqual(200, cases)

    def test_references_belong_to_the_step(self):
        for action in read_json(SYSTEM / "actions.json").values():
            for guide in action.get("guides", []):
                owners = [(ROOT / "skills" / name).resolve() for name in action["skills"]]
                path = (ROOT / guide).resolve()
                self.assertTrue(path.is_file() and path.suffix == ".md")
                self.assertTrue(any(path.is_relative_to(owner) for owner in owners), guide)

    def test_v2_template_and_evidence_cannot_be_downgraded(self):
        self.report["version"] = 2
        for step in self.report["steps"]:
            step["evidence"] = None
        self.assertEqual("baseline", json.loads(self.run_cli(0, "--json"))["id"])
        self.report["steps"][0]["evidence"] = "private test output"
        self.run_cli(2)
        self.report["revision"] = "1"*40
        args = ("--revision", "1"*40, "--evidence-root", self.path.parent)
        self.run_cli(2)
        self.report["steps"][0]["evidence"] = None
        self.run_cli(0, *args)
        passed(self.report["steps"][-1])
        self.run_cli(2, *args)

    def test_checkpoint_needs_goal_and_revision_and_honors_blockers(self):
        report = self.report
        report["revision"] = "build-7"
        for step in report["steps"]:
            passed(step)
        from checkpoint import plan_digest
        self.report = dict(version=2, goal="review", revision="build-7", report=report,
                           plan_digest=plan_digest(report), pending=[], blockers=["ORDER-17"])
        args = ("--json", "--revision", "build-7")
        self.run_cli(2, *args)
        self.run_cli(2, "--goal", "review")
        self.run_cli(2, *args, "--goal", "other")
        result = json.loads(self.run_cli(1, *args, "--goal", "review"))
        self.assertEqual(("blocked", ["ORDER-17"]), (result["state"], result["blockers"]))
        self.assertNotIn("id", result)
        self.report["blockers"] = []
        self.assertEqual("complete", json.loads(self.run_cli(0, *args, "--goal", "review"))["state"])
        self.report["report"] = None
        self.run_cli(2, *args, "--goal", "review")
