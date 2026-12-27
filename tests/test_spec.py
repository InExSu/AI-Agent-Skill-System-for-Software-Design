import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
DEMO = SKILLS / "spec-first-engineering/scripts/check_demo_model.py"
sys.path.insert(0, str(DEMO.parent))
import check_demo_model as game
from trace_audit import audit


class DemoTests(unittest.TestCase):
    def test_bounded_model_and_replay(self):
        self.assertEqual((True, 253, 7337, "", []), game.check())
        for defect, reason in [
            ("accept-stale", "stale callback changed session"),
            ("demo-writes-personal", "demo changed personal record"),
            ("duplicate-finish", "duplicate personal result for a generation"),
        ]:
            ok, _, _, message, trace = game.check(defect)
            self.assertFalse(ok)
            self.assertEqual(reason, message)
            self.assertTrue(trace)
            for mutation in (None, defect):
                state = game.State()
                for i, event in enumerate(trace):
                    after = game.step(state, event, mutation)
                    expected = reason if mutation and i == len(trace) - 1 else None
                    self.assertEqual(expected, game.violation(state, event, after))
                    state = after

    def test_demo_pause_restart_and_late_callbacks(self):
        def step(state, *args):
            return game.step(state, game.Event(*args))
        personal = step(step(game.State(), "manual"), "finish", 1, 75)
        self.assertEqual(("result", 75, (1,)), (personal.mode, personal.personal, personal.posts))
        self.assertEqual(personal, step(personal, "finish", 1, 80))
        demo = step(personal, "demo")
        paused = step(demo, "pause")
        self.assertEqual("paused", paused.mode)
        self.assertEqual(paused, step(paused, "tick", 2, 300))
        running = step(paused, "resume")
        self.assertEqual(demo, running)
        displayed = step(running, "tick", 2, 300)
        self.assertEqual(300, displayed.demo)
        ended = step(displayed, "finish", 2, 300)
        self.assertEqual(("result", 75, (1,)), (ended.mode, ended.personal, ended.posts))
        menu = step(ended, "stop")
        self.assertEqual(menu, step(menu, "stop"))
        current = step(menu, "manual")
        self.assertEqual(("running", 3, 0), (current.mode, current.generation, current.demo))
        self.assertEqual(current, step(current, "finish", 2, 300))
        self.assertEqual((1, 3), step(current, "finish", 3, 80).posts)

    def test_escaped_mutation_fails_under_optimization(self):
        proc = subprocess.run([sys.executable, "-O", "-c",
            "import check_demo_model as m; orig=m.check; m.check=lambda *args: orig(); m.main()"],
            cwd=DEMO.parent, capture_output=True, text=True, timeout=15)
        self.assertNotEqual(0, proc.returncode)
        self.assertIn("accept-stale", proc.stderr)


SAMPLE = """- R1. Не списывать дважды.
- R2. Сохранить номер.
- I1. Номер неизменен.

| № | Дано | Когда | Тогда | Покрывает |
|---|------|-------|-------|-----------|
| A1 | Заказ | Повтор | Одна запись | R1,R2 |
| A2 | Заказ | Чтение | Номер есть | R2 |
"""


class TraceabilityTests(unittest.TestCase):
    def test_real_specifications(self):
        self.assertEqual({"R1": ["A1"], "R2": ["A1", "A2"]}, audit(SAMPLE))
        order = (ROOT / "docs/order.md").read_text(encoding="utf-8")
        self.assertEqual({"R1": ["A1"], "R2": ["A2"], "R3": ["A3"]}, audit(order))
        guide = (SKILLS / "spec-first-engineering/references/markdown.md").read_text(encoding="utf-8")
        template = guide.split("```markdown", 1)[1].split("```", 1)[0]
        self.assertEqual({"R1": ["A1"], "R2": ["A2"]}, audit(template))
        csv = guide.split("# CSV reader", 1)[1].split("```", 1)[0]
        self.assertEqual({"R1": ["A1"], "R2": ["A2"], "R3": ["A1"]}, audit(csv))

    def test_invalid_specs(self):
        for bad in [SAMPLE.replace("R1,R2", "R2"), SAMPLE.replace("R1,R2", "R1,R9"),
                    SAMPLE.replace("R2.", "R1."), "- I1. Новый\n" + SAMPLE,
                    SAMPLE.replace("A2", "A1"), SAMPLE.replace("A2", "Ax"),
                    SAMPLE.split("| A1")[0], SAMPLE.replace("Одна запись", ""),
                    SAMPLE.replace("R1,R2", "R1 R2"), SAMPLE.replace("R1,R2", "R1,R2,"),
                    "```md\n" + SAMPLE + "```\n"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit(bad)
