"""Persist progress without executing or replaying project actions."""
import hashlib
import json
import os
import tempfile
from pathlib import Path


def plan_digest(report):
    plan = {"input": report["input"], "version": report["version"],
            "steps": [{k: s[k] for k in ("id", "title", "read", "expect")}
                      for s in report["steps"]]}
    return hashlib.sha256(json.dumps(plan, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def validate_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing " + label)


def validate_blockers(blockers):
    if not isinstance(blockers, list) or not all(
        isinstance(x, str) and x.strip() for x in blockers
    ):
        raise ValueError("Expected blocker descriptions")


def save(path, report, blockers, *, expected_revision, check_report, evidence_root=None, goal=None):
    validate_text(expected_revision, "expected revision")
    validate_text(goal, "task goal")
    pending = check_report(report, expected_revision, evidence_root)
    validate_blockers(blockers)
    state = {"version": 2, "goal": goal, "revision": expected_revision,
             "plan_digest": plan_digest(report), "report": report,
             "pending": pending, "blockers": blockers}
    path = Path(path)
    fd, temporary = tempfile.mkstemp(prefix=".checkpoint-", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(state, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def load_state(path):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate checkpoint key: " + key)
            result[key] = value
        return result

    with Path(path).open(encoding="utf-8") as stream:
        state = json.load(stream, object_pairs_hook=unique_object)
    validate_state(state)
    return state


def validate_state(state):
    required = {"version", "goal", "revision", "plan_digest", "report", "pending", "blockers"}
    if not isinstance(state, dict) or state.keys() != required or type(state["version"]) is not int or state["version"] != 2:
        raise ValueError("Unsupported checkpoint format; reconcile and save with an explicit goal")
    validate_text(state["goal"], "task goal")
    validate_text(state["revision"], "revision")
    validate_blockers(state["blockers"])
    if not isinstance(state["report"], dict):
        raise ValueError("Expected a report object")


def resume(path, current_plan, *, expected_revision, check_report, evidence_root=None):
    """Accept a path or a single already-parsed snapshot of the checkpoint."""
    state = path if isinstance(path, dict) else load_state(path)
    validate_state(state)
    validate_text(expected_revision, "expected revision")
    if state["revision"] != expected_revision:
        raise ValueError("Checkpoint revision changed; reconcile before resuming")
    report = state["report"]
    if report["revision"] != expected_revision:
        raise ValueError("Report revision changed; reconcile before resuming")
    pending = check_report(report, expected_revision, evidence_root)
    if state["plan_digest"] != plan_digest(current_plan) or state["plan_digest"] != plan_digest(report):
        raise ValueError("Plan changed; reconcile before resuming")
    if pending != state["pending"]:
        raise ValueError("Checkpoint progress mismatch")
    return {"goal": state["goal"], "revision": state["revision"],
            "plan_digest": state["plan_digest"], "report": report, "pending": pending,
            "completed": [step["id"] for step in report["steps"] if step["id"] not in pending],
            "blockers": state["blockers"],
            "external_effects": "Reconcile externally before retrying any action"}
