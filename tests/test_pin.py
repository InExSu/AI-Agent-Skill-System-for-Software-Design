"""Drive installation from a disposable offline repository with a moving HEAD."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from design import ROOT


class PinnedInstall(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.repo = self.home / "source"
        self.target = self.home / "agent" / "skills"
        self.snapshot = self.target.parent / ".skills.design"
        self.repo.mkdir()
        for file in ROOT.glob("*.py"):
            shutil.copy(file, self.repo)
        shutil.copy(ROOT / "AGENTS.md", self.repo)
        for name in ("system", "skills", "extensions", "docs"):
            shutil.copytree(ROOT / name, self.repo / name, ignore=shutil.ignore_patterns("__pycache__"))
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("add", ".")
        self.git("commit", "-qm", "A")
        self.a = self.git("rev-parse", "HEAD")
        self.git("tag", "-a", "rc", "-m", "release")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True).strip()

    def install(self, *args, expected=0):
        result = subprocess.run([sys.executable, self.repo / "design.py", "install",
                                 "--target", self.target, *args], cwd=self.home,
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def test_verify_pinned_revision_and_reject_modified_copy(self):
        verifier = self.repo / "verify.py"

        def candidate(script):
            verifier.write_text(script)
            self.git("commit", "-qam", "fixture verifier")
            commit = self.git("rev-parse", "HEAD")
            shutil.copy(ROOT / "verify.py", verifier)
            return commit

        def verify(*args, expected=0):
            result = subprocess.run([sys.executable, verifier, *args], cwd=self.home,
                                    capture_output=True, text=True, timeout=20)
            self.assertEqual(expected, result.returncode, result.stdout + result.stderr)
            self.assertNotIn("Traceback", result.stderr)
            return result

        good = candidate("""from pathlib import Path
import sys
print("fixture", Path(".design-commit").read_text().strip(), *sys.argv[1:])
""")
        self.git("tag", "-a", "selected", "-m", "test selected revision")
        dirtied = candidate("from pathlib import Path\nPath('extra.dsl').write_text('leftover')")
        failed = candidate("raise SystemExit(7)")
        unlinked = candidate("from pathlib import Path\nPath('../skills/software-design').unlink()")

        result = verify("--pin", "selected", "--quick")
        self.assertIn("fixture " + good + " --quick", result.stdout)
        self.assertIn("unchanged: 1", result.stdout)
        self.assertIn("fixture " + good + " --php", verify("--pin", good, "--php").stdout)
        self.assertIn("modified snapshot", verify("--pin", dirtied, expected=1).stderr)
        verify("--pin", failed, expected=1)
        verify("--pin", unlinked, expected=1)
        verify("--pin", "HEAD", expected=1)
        verify("--pin", good, "--quick", "--php", expected=2)
        self.assertFalse(self.target.exists())
        self.assertFalse((self.repo / "extra.dsl").exists())

    def test_update_does_not_move_links_or_mix_versions(self):
        self.assertIn(self.a, self.install("--pin", "rc", "--dry-run"))
        self.assertFalse(self.target.parent.exists())
        self.install("--pin", "rc")
        entry = self.target / "software-design/SKILL.md"
        before = entry.read_bytes()
        self.assertTrue(entry.resolve().is_relative_to(self.snapshot))
        self.assertEqual(self.a, (self.snapshot / ".design-commit").read_text().strip())
        (self.repo / "skills/software-design/SKILL.md").write_text("updated")
        catalog = self.repo / "system/catalog.json"
        config = json.loads(catalog.read_text())
        del config["requires"]["drakon-4-code"]
        catalog.write_text(json.dumps(config))
        self.git("commit", "-qam", "B")
        self.assertEqual(before, entry.read_bytes())
        self.assertIn("unchanged: 1", self.install("--pin", self.a))
        self.install("--pin", "rc", "drakon-4-code")
        self.assertTrue((self.target / "drakonhub/SKILL.md").is_file())
        self.install("tdd-bugfix", expected=2)
        self.install("--pin", self.git("rev-parse", "HEAD"), "tdd-bugfix", expected=2)
        self.assertFalse((self.target / "tdd-bugfix").exists())
        self.assertEqual(before, entry.read_bytes())
        shutil.rmtree(self.repo)
        subprocess.run([sys.executable, self.snapshot / "design.py", "plan", "fix"],
                       check=True, capture_output=True, cwd=self.home)

    def test_dsl_verification_leaves_snapshot_reusable(self):
        self.install("--pin", self.a)
        suite = self.snapshot / "skills/drakonhub/tests/test_dsl.py"
        subprocess.run([sys.executable, suite, "VerifyCommandTest"], check=True,
                       cwd=self.home, capture_output=True, timeout=20)
        self.assertIn("unchanged: 1", self.install("--pin", self.a))

    def test_check_saved_task_after_source_update(self):
        self.install("--pin", self.a)
        flags = ["--goal", "Review receipt", "--revision", "product-build-7"]
        snapshot = self.snapshot / "design.py"
        progress = self.home / "progress.json"
        report = self.home / "report.json"

        def call(*args, planner=snapshot, expected=0):
            outcome = subprocess.run([sys.executable, planner, *args], cwd=self.home,
                                     capture_output=True, text=True, timeout=15)
            self.assertEqual(expected, outcome.returncode, outcome.stderr)
            self.assertNotIn("Traceback", outcome.stderr)
            return outcome.stdout

        data = json.loads(call("plan", "review", "--effects", "--json"))
        data["revision"] = "product-build-7"
        for step in data["steps"]:
            step.update(status="passed", evidence="observation " + step["id"])
        report.write_text(json.dumps(data))
        call("checkpoint", report, progress, *flags, "--blocker", "Check receipt")
        report.unlink()
        (self.repo / "skills/software-design/SKILL.md").write_text("new instructions")
        self.git("commit", "-qam", "B")
        call("check", progress, *flags, expected=2, planner=self.repo / "design.py")
        call("check", progress, "--revision", "product-build-7", expected=2)
        call("check", progress, "--goal", "Review receipt", expected=2)
        call("resume", progress, *flags, "--report-out", report)
        call("checkpoint", report, progress, *flags)
        call("check", report)
        call("check", report, *flags, expected=2)
        call("check", progress, *flags, expected=1)
        call("checkpoint", report, progress, *flags, "--resolve-blocker", "Check receipt")
        call("check", progress, *flags)
        self.assertEqual("complete", json.loads(call("next", progress, *flags, "--json"))["state"])

    def test_invalid_ref_conflict_and_changed_snapshot(self):
        for ref in ("HEAD", "rc~0", "no-such-tag", self.a[:8], "--help"):
            self.install("--pin", ref, expected=2)
        self.install("--pin", "rc", "unknown-name", expected=2)
        self.assertFalse(self.target.parent.exists())
        self.target.parent.mkdir(parents=True)
        self.target.write_text("occupied")
        self.install("--pin", "rc", expected=2)
        self.assertFalse(self.snapshot.exists())
        self.target.unlink()
        self.target.mkdir()
        occupied = self.target / "software-design"
        occupied.mkdir()
        self.install("--pin", "rc", expected=2)
        self.assertFalse(self.snapshot.exists())
        self.install("--pin", "rc", "tdd-bugfix", expected=2)
        self.assertFalse(self.snapshot.exists())
        occupied.rmdir()
        self.install("--pin", "rc")
        changed = self.snapshot / "system/route.dsl"
        changed.write_text("changed")
        self.install("--pin", "rc", "drakonhub", expected=2)
        self.assertEqual("changed", changed.read_text())
        self.assertFalse((self.target / "drakonhub").exists())
