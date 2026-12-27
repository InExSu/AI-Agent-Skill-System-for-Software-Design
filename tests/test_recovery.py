"""Interrupt a real CLI process between fsync and rename, then resume offline."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from design import ROOT

# This hook exists only in the child process. No cleanup or finally handlers run.
STOP_BEFORE_REPLACE = """
import os, runpy, sys
sys.argv = sys.argv[1:]
sys.path.insert(0, os.path.dirname(sys.argv[0]))
os.replace = lambda *args, **kwargs: os._exit(73)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        self.system = self.work / "system-copy"
        self.system.mkdir()
        for path in [ROOT / "AGENTS.md", *ROOT.glob("*.py")]:
            shutil.copy(path, self.system)
        for folder in ("system", "skills", "extensions", "docs"):
            shutil.copytree(ROOT / folder, self.system / folder, ignore=shutil.ignore_patterns(
                "__pycache__", ".venv", ".cache", "node_modules"))
        self.artifacts = self.work / "artifacts"
        self.artifacts.mkdir()
        self.report = self.work / "report.json"
        self.progress = self.work / "progress.json"
        self.revision = "ab"*20
        self.goal = "Check ORDER-17 once"
        self.flags = ["--revision", self.revision, "--evidence-root", self.artifacts]
        self.identity = [*self.flags, "--goal", self.goal]
        self.data = self.cli("plan", "review", "--effects", "--json", "--evidence-v2")
        self.data["revision"] = self.revision
        # Synthetic review records isolate persistence from product behavior.
        for step in self.data["steps"][:3]:
            self.review(step)
        self.save(self.data, self.report, "--blocker", "Reconcile ORDER-17")

    def cli(self, *args, code=0, interrupt=False):
        prefix = [sys.executable]
        if interrupt:
            prefix.extend(["-c", STOP_BEFORE_REPLACE])
        p = subprocess.run([*prefix, self.system / "design.py", *args], cwd=self.work,
                           capture_output=True, text=True, timeout=20)
        self.assertEqual(code, p.returncode, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        if p.stdout.startswith("{"):
            return json.loads(p.stdout)

    def evidence(self, file):
        return dict(artifact=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                    revision=self.revision, producer="fixture", environment="offline",
                    requirements=["R16"])

    def review(self, step):
        file = self.artifacts / step["id"]
        file.write_text("fixture for " + step["id"])
        step.update(status="passed", evidence=dict(self.evidence(file), kind="review",
                    reviewer="fixture", scope=step["id"], findings="synthetic observation"))

    def save(self, data, path, *extra, interrupt=False):
        path.write_text(json.dumps(data))
        self.cli("checkpoint", path, self.progress, *self.identity, *extra,
                 interrupt=interrupt, code=73 if interrupt else 0)

    def test_interruption_before_replace_and_fresh_process_resume(self):
        original = self.progress.read_bytes()
        journal = self.artifacts / "journal"
        cmd = [sys.executable, "-c", "with open('artifacts/journal', 'a') as f: print('ORDER-17', file=f)"]
        action = subprocess.run(cmd, cwd=self.work, check=True, timeout=10)
        effect = self.data["steps"][3]
        self.assertEqual("effects", effect["id"])
        effect.update(status="passed", evidence=dict(self.evidence(journal), kind="command",
                      argv=cmd, exit_code=action.returncode))
        self.save(self.data, self.report, "--resolve-blocker", "Reconcile ORDER-17", interrupt=True)
        self.assertEqual(original, self.progress.read_bytes())
        staged, = self.work.glob(".checkpoint-*")
        self.assertEqual(self.data, json.loads(staged.read_text())["report"])
        self.report.unlink()

        recovered = self.work / "recovered.json"
        result = self.cli("resume", self.progress, *self.identity, "--report-out", recovered)
        self.assertEqual(["baseline", "inspect", "contract"], result["completed"])
        self.assertEqual("effects", result["pending"][0])
        blocked = self.cli("next", self.progress, *self.identity, "--json", code=1)
        self.assertEqual(["Reconcile ORDER-17"], blocked["blockers"])
        resumed = json.loads(recovered.read_text())
        self.assertEqual(result["report"], resumed)
        self.assertEqual("pending", resumed["steps"][3]["status"])
        # Reconcile against the stable ID in the independent simulated service.
        self.assertEqual(["ORDER-17"], journal.read_text().splitlines())
        resumed["steps"][3].update(status="passed", evidence=dict(self.evidence(journal),
            kind="review", reviewer="fixture", scope="journal", findings="one ORDER-17"))
        self.save(resumed, recovered, "--resolve-blocker", "Reconcile ORDER-17")
        self.cli("check", self.progress, *self.identity, code=1)
        self.assertEqual("plain", self.cli("next", self.progress, *self.identity, "--json")["id"])
        # A saved command must remain data, even during later validations.
        resumed["steps"][3]["evidence"] = effect["evidence"]
        for step in resumed["steps"][4:]:
            self.review(step)
        self.save(resumed, recovered)
        self.assertEqual("complete", self.cli("next", self.progress, *self.identity, "--json")["state"])
        self.cli("check", recovered, *self.flags)
        self.cli("check", self.progress, *self.identity)
        self.assertEqual(["ORDER-17"], journal.read_text().splitlines())

    def test_unresolved_blockers_survive_completion_and_repeated_saves(self):
        first, second = "Reconcile ORDER-17", "Check receipt"
        for step in self.data["steps"][3:]:
            self.review(step)
        self.save(self.data, self.report)
        self.assertEqual([first], self.cli("next", self.progress, *self.identity,
                                           "--json", code=1)["blockers"])
        self.cli("check", self.report, *self.flags)
        self.cli("check", self.progress, *self.identity, code=1)
        self.save(self.data, self.report, "--blocker", second, "--blocker", first)
        self.save(self.data, self.report, "--blocker", second)
        self.assertEqual([first, second], self.cli("resume", self.progress, *self.identity)["blockers"])
        self.save(self.data, self.report, "--resolve-blocker", first)
        self.assertEqual([second], self.cli("next", self.progress, *self.identity,
                                            "--json", code=1)["blockers"])
        self.save(self.data, self.report, "--resolve-blocker", second)
        self.cli("check", self.progress, *self.identity)
        self.assertEqual("complete", self.cli("next", self.progress, *self.identity, "--json")["state"])

    def test_invalid_resolution_is_atomic(self):
        original = self.progress.read_bytes()
        first = "Reconcile ORDER-17"
        for extra in (("--resolve-blocker", "Reconcile ORDER"),
                      ("--resolve-blocker", first, "--blocker", first),
                      ("--resolve-blocker", first, "--resolve-blocker", "other"),
                      ("--resolve-blocker", "  ")):
            self.cli("checkpoint", self.report, self.progress, *self.identity, *extra, code=2)
            self.assertEqual(original, self.progress.read_bytes())
        new = self.work / "other.json"
        self.cli("checkpoint", self.report, new, *self.identity, "--resolve-blocker", first, code=2)
        self.assertFalse(new.exists())

    def test_shared_rules_and_catalog_drift_reject_resume(self):
        original = self.progress.read_bytes()
        expected = self.cli("resume", self.progress, *self.identity)
        rules = self.system / "docs/handoff.md"
        catalog = self.system / "system/catalog.json"
        updated = json.loads(catalog.read_text())
        updated["requires"]["noosphere"] = ["state-design", "pure-functions"]
        for path, replacement in (
            (rules, rules.read_text() + "\nRule changed: require a receipt.\n"),
            (catalog, json.dumps(updated)),
        ):
            with self.subTest(path=path):
                destination = self.work / (path.name + ".export.json")
                before = path.read_bytes()
                try:
                    path.write_text(replacement)
                    # The route descriptors and target revision are unchanged.
                    fresh = self.cli("plan", "review", "--effects", "--json", "--evidence-v2")
                    def descriptors(report):
                        return [{key: step[key] for key in ("id", "title", "read", "expect")}
                                for step in report["steps"]]
                    self.assertEqual(descriptors(self.data), descriptors(fresh))
                    for command, args in (
                        ("resume", ["--report-out", destination]),
                        ("next", ["--json"]), ("check", []),
                    ):
                        self.cli(command, self.progress, *self.identity, *args, code=2)
                        self.assertFalse(destination.exists())
                    self.cli("checkpoint", self.report, self.progress, *self.identity, code=2)
                    self.assertEqual(original, self.progress.read_bytes())
                finally:
                    path.write_bytes(before)
                self.assertEqual(expected, self.cli("resume", self.progress, *self.identity))

    def test_reject_drift_before_export_and_preserve_files(self):
        destination = self.work / "export.json"
        original = self.progress.read_bytes()

        def reject(flags):
            for command, args in (("resume", ["--report-out", destination]),
                                  ("next", ["--json"]), ("check", [])):
                self.cli(command, self.progress, *flags, *args, code=2)
                self.assertFalse(destination.exists())

        reject([*self.flags, "--goal", "other"])
        reject(["--revision", "0"*40, "--evidence-root", self.artifacts, "--goal", self.goal])
        for path in (self.system / "skills/software-design/SKILL.md", self.artifacts / "inspect"):
            previous = path.read_bytes()
            path.write_bytes(previous + b"changed")
            reject(self.identity)
            path.unlink()
            reject(self.identity)
            path.write_bytes(previous)
        self.assertEqual(original, self.progress.read_bytes())
        for path in (self.progress, self.report):
            before = path.read_bytes()
            self.cli("resume", self.progress, *self.identity, "--report-out", path, code=2)
            self.assertEqual(before, path.read_bytes())
        state = json.loads(original)
        state["pending"] = []
        self.progress.write_text(json.dumps(state))
        reject(self.identity)
