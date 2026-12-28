import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

guard = load("architecture_check", "skills/architecture-decomposition/scripts/architecture_check.py")
ui = load("build_ui", "skills/ui-component-design/scripts/build_ui.py")

class ArchitectureProfiles(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / "src").mkdir()
        (self.root / "src/a.mjs").write_text('import { b } from "./b.mjs";\n')
        (self.root / "src/b.mjs").write_text('export const b = 1;\n')
        self.data = {"version": 1, "roots": ["src"], "modules": {
            "a": {"files": ["src/a.mjs"], "depends": ["b"]},
            "b": {"files": ["src/b.mjs"], "depends": []}}}

    def save(self):
        (self.root / "architecture.json").write_text(json.dumps(self.data))

    def test_valid_and_undeclared_import(self):
        self.save()
        self.assertEqual(([], 2), guard.check(self.root))
        self.data["modules"]["a"]["depends"] = []
        self.save()
        self.assertIn("undeclared dependency", " ".join(guard.check(self.root)[0]))

    def test_cycles_unowned_oversize_and_generated_graph(self):
        self.data["modules"]["b"]["depends"] = ["a"]
        self.data["limits"] = {"lines": 2, "icons": 1}
        (self.root / "src/b.mjs").write_text("a\nb\nc\n")
        (self.root / "src/unowned.js").write_text("")
        (self.root / "src/a.drakon").write_text(json.dumps({"items": {"1": {}, "2": {}}}))
        self.data["modules"]["a"]["files"].append("src/a.drakon")
        self.data["generated"] = {"src/a.drakon": "build"}
        self.save()
        errors, _ = guard.check(self.root)
        for expected in ("cycle", "Unowned", "3 lines", "2 icons"):
            self.assertIn(expected, " ".join(errors))

    def test_dynamic_import_and_exact_exception(self):
        (self.root / "src/a.mjs").write_text('import( "./b.mjs");\nimport(variable);\n')
        self.data["limits"] = {"lines": 1}
        self.data["exceptions"] = {"src/a.mjs": {"reason": "temporary", "lines": 2}}
        self.save()
        errors, _ = guard.check(self.root)
        self.assertEqual(1, len(errors))
        self.assertIn("computed dynamic", errors[0])

    def test_ui_escaping_and_rejections(self):
        (self.root / "src/style.css").write_text("")
        (self.root / "ui").mkdir()
        page = self.root / "ui/page.json"
        page.write_text(json.dumps({"title": "<test>", "lang": "ru", "styles": ["src/style.css"],
                                    "script": "src/a.mjs", "components": ["menu.json"]}))
        component = self.root / "ui/menu.json"
        component.write_text(json.dumps({"tag": "section", "children": [
            {"tag": "button", "attrs": {"id":"start", "type":"button", "data-event":"START"}, "text":"<Start>"}]}))
        result = ui.render(page, self.root / "index.html")
        self.assertIn("&lt;Start&gt;", result)
        self.assertIn('type="module" src="./src/a.mjs"', result)
        self.assertEqual(result, ui.render(page, self.root / "index.html"))
        component.write_text(json.dumps({"tag":"button", "attrs":{"type":"button","onclick":"bad()"}}))
        with self.assertRaisesRegex(ValueError, "Invalid attribute"):
            ui.render(page, self.root / "index.html")
        component.write_text(json.dumps({"tag":"div", "children":[{"tag":"p","attrs":{"id":"dup"}},{"tag":"p","attrs":{"id":"dup"}}]}))
        with self.assertRaisesRegex(ValueError, "Duplicate id"):
            ui.render(page, self.root / "index.html")

if __name__ == "__main__":
    unittest.main()
