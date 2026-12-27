"""Offline review of a DRAKON order. Output a report only after checking the product."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import design
from drakon_hierarchy import Hierarchy

HUB = ROOT / "skills/drakonhub"
CODE = ROOT / "skills/drakon-4-code"
SOURCE = HUB / "examples/hierarchy"
DEMO = CODE / "examples/hierarchy-js"
MANIFEST = SOURCE / "hierarchy.json"
MODULE = DEMO / "generated/machines.mjs"
ENV = dict(os.environ, DRAKONHUB_DIR=str(HUB), PYTHONDONTWRITEBYTECODE="1")

# Expectations are from the order requirements, independent of the graph and CLI.
CASES = [
    ("R1", False, [True], "rejected", "accepted reject"),
    ("R2", True, [False, True], "shipped", "accepted reserve attempt attempt paid ship"),
    ("R3", True, [False, False], "rejected", "accepted reserve attempt attempt release reject"),
]


def run(*cmd, data=None):
    proc = subprocess.run(cmd, input=data, cwd=ROOT, env=ENV, stdout=subprocess.PIPE,
                          text=True, check=True, timeout=30)
    return proc.stdout


def review():
    report = design.plan(dict(task="review", model="hierarchy", effects=True, ui=False))
    revision = hashlib.sha256(MODULE.read_bytes()).hexdigest()
    report["revision"] = "machines.mjs@" + revision
    checks = {}
    run(sys.executable, CODE / "scripts/compile_hierarchy_js.py", MANIFEST, MODULE, "--check")
    checks["baseline"] = "compile_hierarchy_js.py --check passed. Offline hierarchy-js/cli.mjs, " + run("node","-v").strip()

    model = Hierarchy(MANIFEST)
    logs, comparisons = [], []
    checks["contract"] = ("R1 no stock means no billing. R2 retry once after a refusal. "
                          "R3 release the reservation exactly once after two refusals. "
                          "Payment replies are simulated explicit decisions, never timeouts.")
    for rule, available, responses, outcome, events in CASES:
        inputs = dict(available=available, responses=responses)
        data = json.dumps(inputs)
        result = json.loads(run("node", DEMO/"cli.mjs", data=data))
        if (result["status"], result["outcome"], result["events"]) != ("ok", outcome, events.split()):
            raise ValueError(f"Unexpected decision for {data}: {result}")
        if model.run(inputs) != result:
            raise ValueError(f"{rule} model and generated JS differ for {data}")
        logs.append(f"{rule} {data} -> {outcome} [{events}]")
        comparisons.append(f"{rule} matched expected events and outcome, {len(result['trace'])} trace rows identical")
    checks["inspect"] = logs[0]
    checks["effects"] = " | ".join(logs[1:])
    checks["conformance"] = " | ".join(comparisons)

    tree = run(sys.executable, CODE/"scripts/hierarchy_map.py", MANIFEST, "--mermaid")
    audit = json.loads(run(sys.executable, CODE/"scripts/hierarchy_audit.py", MANIFEST))
    if audit["s_Status"] != "ok" or audit["a_Missing"] or "m_order --> m_fulfillment" not in tree:
        raise ValueError("Incomplete hierarchy review")
    checks["hierarchy"] = f"{audit['i_Runs']} runs, {audit['i_Total']} obligations covered.\n{tree}"
    checks["findings"] = ("Review candidates in the finite model: " +
                          json.dumps(audit["a_Review"], ensure_ascii=False) +
                          ". A transit state may consume a step and appear in traces. Check before removing.")
    checks["drift"] = "Three event sequences matched. No live payment, browser or deployment tested."
    for step in report["steps"]:
        step.update(status="passed", evidence=checks[step["id"]])
    if design.check_report(report):
        raise ValueError("Missing evidence")
    return report


if __name__ == "__main__":
    print(json.dumps(review(), indent=2, ensure_ascii=False))
