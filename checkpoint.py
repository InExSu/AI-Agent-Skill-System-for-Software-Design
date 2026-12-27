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


def save(path, report, blockers, *, expected_revision, check_report, evidence_root=None):
    if report["revision"] != expected_revision or not expected_revision:
        raise ValueError("Revision mismatch")
    pending = check_report(report, expected_revision, evidence_root)
    if not isinstance(blockers, list) or not all(isinstance(x, str) for x in blockers):
        raise ValueError("Expected blocker descriptions")
    state = {"version": 1, "revision": expected_revision,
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


def resume(path, current_plan, *, expected_revision, check_report, evidence_root=None):
    with Path(path).open(encoding="utf-8") as stream:
        state = json.load(stream)
    if state["version"] != 1 or not expected_revision or state["revision"] != expected_revision:
        raise ValueError("Checkpoint revision changed; reconcile before resuming")
    report = state["report"]
    if state["plan_digest"] != plan_digest(current_plan) or state["plan_digest"] != plan_digest(report):
        raise ValueError("Plan changed; reconcile before resuming")
    pending = check_report(report, expected_revision, evidence_root)
    if pending != state["pending"]:
        raise ValueError("Checkpoint progress mismatch")
    return {"report": report, "pending": pending, "blockers": state["blockers"],
            "external_effects": "Reconcile externally before retrying any action"}
