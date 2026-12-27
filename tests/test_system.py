import copy
import io
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import catalog
import design
from design import ROOT, SYSTEM, read_json


def command(*args):
    return subprocess.run([sys.executable, str(ROOT / "design.py"), *args],
                          text=True, capture_output=True, cwd=ROOT / "tests", timeout=10)


FIX = dict(task="fix", model="hierarchy", effects=True, ui=False)


class RouteTests(unittest.TestCase):
    def test_rebuild_against_independent_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "route.drakon"
            result = subprocess.run(
                [sys.executable, ROOT / "skills/drakonhub/scripts/drakon_build.py",
                 SYSTEM / "route.dsl", out, "--expect", SYSTEM / "route.paths.json"],
                capture_output=True, text=True, timeout=15)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual((SYSTEM / "route.drakon").read_bytes(), out.read_bytes())

    def test_exhaustive_model(self):
        report = design.machine().o_check()
        self.assertEqual("ok", report["status"], report.get("counterexample"))
        self.assertEqual(100, report["runs"])
        self.assertEqual({"covered": 18, "missing": [], "total": 18}, report["coverage"])

    def test_requirements_across_all_routes(self):
        actions = read_json(SYSTEM / "actions.json")
        seen = set()
        for task, model, effects, ui in itertools.product(
                ("design", "feature", "fix", "refactor", "review"),
                ("plain", "native", "hierarchy", "parallel", "composition"),
                (False, True), (False, True)):
            case = dict(task=task, model=model, effects=effects, ui=ui)
            with self.subTest(**case):
                steps = design.plan(case)["steps"]
                ids = [s["id"] for s in steps]
                seen.update(ids)
                self.assertEqual(("baseline", "drift"), (ids[0], ids[-1]))
                self.assertEqual(len(ids), len(set(ids)))
                self.assertEqual({model}, set(ids) & {"plain","native","hierarchy","parallel","composition"})
                self.assertEqual("effects" in ids, effects)
                self.assertEqual("ui" in ids, ui)
                self.assertEqual("red" in ids, task == "fix")
                for step in steps:
                    self.assertTrue(step["expect"].strip())
                    self.assertTrue(all(x.startswith("skills/") for x in step["read"]))
                if task in ("design", "review"):
                    self.assertIn("findings", ids)
                    self.assertFalse(set(ids) & {"implement", "edit", "generate", "verify"})
                else:
                    source = "implement" if model == "plain" else "edit"
                    self.assertLess(ids.index("acceptance"), ids.index(source))
                    self.assertLess(ids.index(source), ids.index("verify"))
                    if task == "fix":
                        self.assertLess(ids.index("red"), ids.index(source))
                    if effects:
                        self.assertLess(ids.index("effects"), ids.index(source))
                    if model == "plain":
                        self.assertFalse({"edit", "generate"} & set(ids))
                    else:
                        self.assertNotIn("implement", ids)
                        self.assertLess(ids.index("edit"), ids.index("generate"))
                        self.assertLess(ids.index("generate"), ids.index("verify"))
        self.assertEqual(set(actions), seen)

    def test_mutation_loses_reproduction(self):
        graph = read_json(SYSTEM / "route.drakon")
        model = read_json(SYSTEM / "route.model.json")
        model["rules"]["Воспроизвести дефект"]["emit"] = "feature"
        result = design.Interpreter(graph, model).o_run(FIX)
        self.assertEqual("counterexample", result["status"])
        self.assertEqual("У исправления есть воспроизведение до изменения", result["property"])

    def test_bad_inputs_fail_closed(self):
        for change in ({"model": "unknown"}, {"effects": 1}, {"ui": "false"}, {"extra": True}):
            with self.assertRaises(ValueError):
                design.plan({**FIX, **change})
        self.assertEqual(2, command("plan", "fix", "--model", "typo").returncode)


class ReportTests(unittest.TestCase):
    def test_cli_and_bound_revision(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            result = command("plan", "fix", "--model", "hierarchy", "--effects", "--json")
            self.assertEqual(0, result.returncode, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(FIX, data["input"])
            data["revision"] = "demo-v1"
            path.write_text(json.dumps(data))
            self.assertEqual(1, command("check", path).returncode)
            for step in data["steps"]:
                step.update(status="passed", evidence="fixture " + step["id"])
            path.write_text(json.dumps(data))
            self.assertEqual(0, command("check", path, "--revision", "demo-v1").returncode)
            self.assertEqual(2, command("check", path, "--revision", "demo-v2").returncode)
            path.write_text('{"input": {}, "input": {}}')
            self.assertEqual(2, command("check", path).returncode)

    def test_partial_suite_and_changed_plans(self):
        data = design.plan(FIX)
        data["revision"] = "demo"
        for step in data["steps"]:
            step.update(status="passed", evidence="fixture")
        full = next(s for s in data["steps"] if s["id"] == "verify")
        for status in ("failed", "blocked", "pending", "passed"):
            full.update(status=status, evidence="" if status == "passed" else "only targeted tests")
            self.assertEqual(["verify"], design.check_report(data))
        for mutate in (lambda steps: steps.pop(), lambda steps: steps.reverse(),
                       lambda steps: steps[0].update(expect="skip")):
            copy_data = copy.deepcopy(data)
            mutate(copy_data["steps"])
            with self.assertRaises(ValueError):
                design.check_report(copy_data)


class CatalogTests(unittest.TestCase):
    def test_actual_catalog(self):
        self.assertEqual(33, len(design.discover()))
        self.assertEqual(catalog.render(), (ROOT / "docs/catalog.md").read_text(encoding="utf-8"))
        catalog.check_links()

    def test_invalid_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example" / "SKILL.md"
            path.parent.mkdir()
            path.write_text('---\nname: example\nlicense: MIT\ndescription: invalid: value\n---\n\nbody')
            with self.assertRaises(ValueError):
                catalog.description(path)

    def test_dependency_errors(self):
        paths = {"a": 1, "b": 2}
        for deps in ({"a":["missing"]}, {"a":["b"], "b":["a"]}):
            with self.assertRaises(ValueError):
                design.resolve(["a"], {"requires": deps}, paths)

    def test_install_is_selective_repeatable_and_preserves_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            target = Path(tmp) / "agent" / "skills"
            design.install(target, ["drakon-4-code"], True)
            self.assertFalse(target.exists())
            self.assertEqual(0, command("install", "--target", target).returncode)
            self.assertEqual(["software-design"], [p.name for p in target.iterdir()])
            self.assertTrue((target / "software-design/SKILL.md").is_file())
            for _ in range(2):
                design.install(target, ["drakon-4-code"], False)
            self.assertTrue((target / "drakonhub/SKILL.md").is_file())
            self.assertTrue((target / "drakon-4-code/scripts/hierarchy_audit.py").is_file())
            occupied = target / "tdd-bugfix"
            occupied.symlink_to(target / "elsewhere")
            with self.assertRaises(ValueError):
                design.install(target, ["quality-tests", "tdd-bugfix"], False)
            self.assertFalse((target / "quality-tests").exists())
            self.assertEqual(target / "elsewhere", occupied.readlink())


if __name__ == "__main__":
    unittest.main()
