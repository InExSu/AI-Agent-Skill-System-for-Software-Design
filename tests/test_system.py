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


FIX = dict(task="fix", model="hierarchy", effects=True, ui=False, spec_first=False)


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
        self.assertEqual(200, report["runs"])
        self.assertEqual({"covered": 22, "missing": [], "total": 22}, report["coverage"])

    def test_requirements_across_all_routes(self):
        actions = read_json(SYSTEM / "actions.json")
        seen = set()
        for task, model, effects, ui, spec_first in itertools.product(
                ("design", "feature", "fix", "refactor", "review"),
                ("plain", "native", "hierarchy", "parallel", "composition"),
                (False, True), (False, True), (False, True)):
            case = dict(task=task, model=model, effects=effects, ui=ui, spec_first=spec_first)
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
                detailed = task == "design" or model != "plain" or effects or spec_first
                self.assertEqual("contract" in ids, detailed)
                self.assertEqual("conformance" in ids, detailed)
                skill = "skills/spec-first-engineering/SKILL.md"
                self.assertEqual(detailed or task == "feature", any(skill in s["read"] for s in steps))
                if detailed:
                    self.assertEqual("contract", ids[2])
                    self.assertIn(skill, steps[2]["read"])
                    self.assertEqual("conformance", ids[-2])
                    self.assertLess(ids.index("contract"), ids.index(model))
                    if effects:
                        self.assertLess(ids.index("contract"), ids.index("effects"))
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

    def test_escalate_only_when_needed(self):
        args = ("plan", "fix", "--ui", "--json")
        short = json.loads(command(*args).stdout)
        self.assertEqual(["baseline", "red", "plain", "acceptance", "implement", "verify", "ui", "drift"],
                         [s["id"] for s in short["steps"]])
        detailed = json.loads(command(*args, "--spec-first").stdout)
        self.assertEqual(["baseline", "red", "contract", "plain", "acceptance", "implement",
                          "verify", "ui", "conformance", "drift"], [s["id"] for s in detailed["steps"]])

    def test_mutation_removes_contract(self):
        graph = read_json(SYSTEM / "route.drakon")
        model = read_json(SYSTEM / "route.model.json")
        model["rules"]["Нужен предметный контракт?"]["test"] = False
        result = design.Interpreter(graph, model).o_run(FIX)
        self.assertEqual("counterexample", result["status"])
        self.assertEqual("Контракт предшествует работе с моделью", result["property"])

    def test_mutation_loses_reproduction(self):
        graph = read_json(SYSTEM / "route.drakon")
        model = read_json(SYSTEM / "route.model.json")
        model["rules"]["Воспроизвести дефект"]["emit"] = "feature"
        result = design.Interpreter(graph, model).o_run(FIX)
        self.assertEqual("counterexample", result["status"])
        self.assertEqual("У исправления есть воспроизведение до изменения", result["property"])

    def test_bad_inputs_fail_closed(self):
        for change in ({"spec_first": 1}, {"model": "unknown"}, {"effects": 1}, {"ui": "false"}, {"extra": True}):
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

    def test_legacy_input_cannot_skip_contract(self):
        old = dict(task="fix", model="plain", effects=False, ui=False)
        data = design.plan(old)
        data["input"] = old
        data["revision"] = "previous"
        for step in data["steps"]:
            step.update(status="passed", evidence="previous observation")
        self.assertEqual([], design.check_report(data))
        data["input"] = dict(old, spec_first=True)
        with self.assertRaises(ValueError):
            design.check_report(data)
        deep = design.plan(dict(old, effects=True))
        deep["input"] = dict(old, effects=True)
        deep["revision"] = "previous"
        deep["steps"] = [s for s in deep["steps"] if s["id"] not in ("contract","conformance")]
        with self.assertRaises(ValueError):
            design.check_report(deep)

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


# Public names from earlier installations. Keep the expected mapping independent of the registry.
OLD_NAMES = {
    "spec-driven-dev": "spec-first-engineering",
    "altitude-prompt": "software-design",
    "depth-prompt": "software-design",
    "range-prompt": "software-design",
    "spaghetti-rwd": "rwd-chain",
    "constant-naming-convention": "naming",
    "hungarian-notation": "naming",
    "token-economy": "agent-token-budget",
    "self-test-design": "quality-tests",
    "elephant-goldfish-review": "independent-review",
    "gauntlet-loop": "independent-review",
    "explicit-boolean-returns": "conditions-and-results",
    "if-condition-refactor": "conditions-and-results",
    "state-machine-if-improves-understanding": "state-design",
    "noosphere": "state-design",
}


class CatalogTests(unittest.TestCase):
    def test_actual_catalog(self):
        self.assertEqual(catalog.render(), (ROOT / "docs/catalog.md").read_text(encoding="utf-8"))
        catalog.check_links()

    def test_primary_and_full_catalog(self):
        def names(*args):
            result = command("list", *args)
            self.assertEqual(0, result.returncode, result.stderr)
            return [name for line in result.stdout.splitlines() for name in line.split(" · ")[1].split(", ")]

        primary, all_names = names(), names("--all")
        self.assertTrue(15 <= len(primary) <= 20, len(primary))
        self.assertEqual(len(primary), len(set(primary)))
        self.assertCountEqual(all_names, list(design.discover()))
        extras = {"orca-ade", "browser-background", "mail-vpn-smtp", "casual-game-graphics", "architecture-decomposition",
                  "ui-component-design", "architecture-migration"} | set(OLD_NAMES)
        self.assertEqual(set(all_names) - extras, set(primary))
        self.assertIn("software-design", primary)
        for action in read_json(SYSTEM / "actions.json").values():
            self.assertTrue(set(action["skills"]) <= set(primary))

    def test_old_names_resolve_to_single_guides(self):
        index = read_json(SYSTEM / "catalog.json")
        aliases = index["groups"]["Совместимость"]
        self.assertCountEqual(aliases, list(OLD_NAMES))
        paths = design.discover()
        for name, owner in OLD_NAMES.items():
            with self.subTest(name=name):
                self.assertEqual([owner, name], design.resolve([name], index, paths))
                self.assertIn("../" + owner + "/SKILL.md", paths[name].read_text())
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            target = Path(tmp)
            design.install(target, aliases, False)
            design.install(target, aliases, False)
            self.assertEqual(set(aliases) | set(OLD_NAMES.values()), {p.name for p in target.iterdir()})
            for name, owner in OLD_NAMES.items():
                self.assertEqual(paths[owner], (target / name / ".." / owner / "SKILL.md").resolve())

    def test_alias_install_preflights_owner_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "naming").mkdir()
            result = command("install", "--target", tmp, "self-test-design", "hungarian-notation")
            self.assertEqual(2, result.returncode)
            self.assertEqual(["naming"], [p.name for p in target.iterdir()])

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
