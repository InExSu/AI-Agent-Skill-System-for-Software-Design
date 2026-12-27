"""Persist progress without executing or replaying project actions."""
import hashlib
import json
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONTEXT_FILES = (
    "AGENTS.md", "design.py", "checkpoint.py", "evidence.py", "pinning.py",
    "system/route.dsl", "system/route.drakon", "system/route.model.json",
    "system/actions.json", "system/catalog.json", "system/requirements.md", "docs/policy.md",
    "docs/evidence-contract.md", "skills/software-design/SKILL.md",
)


def instruction_digest(report):
    """Hash actual local instructions, not just names of the selected skills."""
    paths = {ROOT / name for name in CONTEXT_FILES}
    # Include specialist and shared rule prose conservatively: either can affect
    # an otherwise identical route. Ignore runtime caches and binary artifacts.
    excluded = {".git", ".cache", ".venv", "node_modules", "__pycache__"}
    for folder in ("skills", "extensions", "docs"):
        for directory, dirs, names in os.walk(ROOT / folder):
            dirs[:] = [name for name in dirs if name not in excluded]
            paths.update(Path(directory) / name for name in names if name.endswith(".md"))
    for step in report["steps"]:
        paths.update(ROOT / name for name in step["read"])
    records = {}
    for path in sorted(paths):
        actual = path.resolve(strict=True)
        if not actual.is_relative_to(ROOT) or not actual.is_file():
            raise ValueError("Instruction is unavailable or outside the system: " + str(path))
        records[path.relative_to(ROOT).as_posix()] = hashlib.sha256(actual.read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(records, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def plan_digest(report, rules_digest=None):
    inputs = report["input"]
    # Match design.plan compatibility: legacy reports omitted spec_first=False.
    if "spec_first" not in inputs:
        inputs = dict(inputs, spec_first=False)
    plan = {"input": inputs, "version": report["version"],
            "instruction_digest": rules_digest if rules_digest is not None else instruction_digest(report),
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


def update_blockers(existing, added, resolved):
    """An ordinary save must never imply that an external outcome is known."""
    validate_blockers(added)
    validate_blockers(resolved)
    remove = set(resolved)
    if remove.difference(existing):
        raise ValueError("Unknown blocker. Use the exact description from resume.")
    if remove.intersection(added):
        raise ValueError("Cannot add and resolve the same blocker")
    return [item for item in dict.fromkeys(existing + added) if item not in remove]


def save(path, report, blockers, *, expected_revision, check_report, evidence_root=None,
         goal=None, resolved=None):
    validate_text(expected_revision, "expected revision")
    validate_text(goal, "task goal")
    pending = check_report(report, expected_revision, evidence_root)
    existing = []
    state = {"version": 2, "goal": goal, "revision": expected_revision,
             "plan_digest": plan_digest(report), "report": report,
             "pending": pending}
    path = Path(path)
    if path.is_symlink():
        raise ValueError("Checkpoint destination must not be a symbolic link")
    if path.exists():
        previous = load_state(path)
        if any(previous[key] != state[key] for key in ("goal", "revision", "plan_digest")):
            raise ValueError("Checkpoint belongs to another task, revision or plan; choose a new file")
        existing = previous["blockers"]
    state["blockers"] = update_blockers(existing, blockers, [] if resolved is None else resolved)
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
    return state["blockers"]


def export_report(path, report):
    """Create a private working copy without touching any existing path."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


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


def resume(path, current_plan, *, expected_revision, check_report, evidence_root=None, expected_goal=None):
    """Accept a path or a single already-parsed snapshot of the checkpoint."""
    state = path if isinstance(path, dict) else load_state(path)
    validate_state(state)
    if expected_goal is not None:
        validate_text(expected_goal, "expected goal")
        if state["goal"] != expected_goal:
            raise ValueError("Checkpoint goal changed; reconcile before resuming")
    validate_text(expected_revision, "expected revision")
    if state["revision"] != expected_revision:
        raise ValueError("Checkpoint revision changed; reconcile before resuming")
    report = state["report"]
    if report["revision"] != expected_revision:
        raise ValueError("Report revision changed; reconcile before resuming")
    pending = check_report(report, expected_revision, evidence_root)
    rules_digest = instruction_digest(current_plan)
    if state["plan_digest"] != plan_digest(current_plan, rules_digest) or state["plan_digest"] != plan_digest(report, rules_digest):
        raise ValueError("Plan changed; reconcile before resuming")
    if pending != state["pending"]:
        raise ValueError("Checkpoint progress mismatch")
    return {"goal": state["goal"], "revision": state["revision"],
            "plan_digest": state["plan_digest"], "report": report, "pending": pending,
            "completed": [step["id"] for step in report["steps"] if step["id"] not in pending],
            "blockers": state["blockers"],
            "external_effects": "Reconcile externally before retrying any action"}
