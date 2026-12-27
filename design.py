#!/usr/bin/env python3
"""Plan software work using the checked-in DRAKON graph. No project actions are run."""
import argparse
import json
import re
import sys
from pathlib import Path
import pinning
from evidence import validate as validate_evidence
from checkpoint import save as save_checkpoint, resume as resume_checkpoint, validate_state, export_report

ROOT = Path(__file__).resolve().parent
SYSTEM = ROOT / "system"
EXTRA_GROUPS = ("Окружение", "Предметные расширения", "Совместимость")
sys.path.insert(0, str(ROOT / "skills/drakonhub/scripts"))
from drakon_model import o_json_load as read_json
from drakon_run import Interpreter


def discover():
    paths = {}
    for folder in ("skills", "extensions"):
        for path in sorted((ROOT / folder).glob("*/SKILL.md")):
            key = path.parent.name
            if key in paths or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", key):
                raise ValueError(f"Invalid or duplicate skill: {key}")
            paths[key] = path
    return paths


def resolve(requests, catalog, paths):
    """Dependency order for installation only. It never changes the task sequence."""
    done, active = [], set()

    def visit(key):
        if key not in paths:
            raise ValueError(f"Unknown skill: {key}")
        if key in active:
            raise ValueError(f"Dependency cycle: {key}")
        if key not in done:
            active.add(key)
            for dep in catalog["requires"].get(key, []):
                visit(dep)
            active.remove(key)
            done.append(key)

    for key in requests:
        visit(key)
    return done


def install(target, names, dry_run, pin=None):
    target = target.expanduser().resolve()
    if target.exists() and not target.is_dir():
        raise ValueError(f"Not a directory: {target}")
    frozen = pinning.snapshot_path(target)
    if pin is None:
        if (frozen.exists() or frozen.is_symlink()) and frozen != ROOT:
            raise ValueError("This target has a snapshot. Use its --pin or another target.")
        paths = discover()
        catalog = read_json(SYSTEM / "catalog.json")
    else:
        commit, files = pinning.snapshot(ROOT, pin)
        paths = {}
        for path in files:
            if len(path.parts) == 3 and path.parts[0] in ("skills", "extensions") and path.name == "SKILL.md":
                key = path.parent.name
                if key in paths or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", key):
                    raise ValueError(f"Invalid or duplicate skill: {key}")
                paths[key] = frozen / path
        catalog = json.loads(files[Path("system/catalog.json")][0])
        for key in paths.keys() | discover().keys():
            link = target / key
            if (link.is_symlink() or link.exists()) and (
                    not link.is_symlink() or key not in paths or link.resolve() != paths[key].parent):
                raise ValueError(f"Existing skills from another installation: {link}")
    names = resolve(names, catalog, paths)
    pending = []
    for name in names:
        src, dest = paths[name].parent, target / name
        if dest.is_symlink() and dest.resolve() == src:
            continue
        if dest.is_symlink() or dest.exists():
            raise ValueError(f"Already occupied: {dest}")
        pending.append((src, dest))
    if pin is not None:
        pinning.materialize(frozen, files, dry_run)
        print(f"Pinned commit: {commit}\nPlanner: {frozen / 'design.py'}")
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)
    for src, dest in pending:
        print(f"{dest} -> {src}")
        if not dry_run:
            dest.symlink_to(src, target_is_directory=True)
    print(f"{'Planned' if dry_run else 'Linked'}: {len(pending)}, unchanged: {len(names)-len(pending)}")


def machine():
    return Interpreter(read_json(SYSTEM / "route.drakon"), read_json(SYSTEM / "route.model.json"))


def plan(inputs, *, version=1):
    engine = machine()
    domains = engine.o_model["domains"]
    # Four-field requests and reports predate the explicit opt-in.
    if isinstance(inputs, dict) and "spec_first" not in inputs:
        inputs = dict(inputs, spec_first=False)
    if not isinstance(inputs, dict) or inputs.keys() != domains.keys():
        raise ValueError("Expected task, model, effects, ui and optional spec_first")
    for name, options in domains.items():
        value = inputs[name]
        if type(value) is not type(options[0]) or value not in options:
            raise ValueError(f"Invalid {name}: {value!r}")
    run = engine.o_run(inputs)
    if run["status"] != "ok":
        raise ValueError(f"Route rejected: {run['status']} {run.get('property', '')}")
    paths = discover()
    actions = read_json(SYSTEM / "actions.json")
    titles = {rule["emit"]: title for title, rule in engine.o_model["rules"].items() if "emit" in rule}
    steps = []
    for event in run["events"]:
        action = actions[event]
        refs = [paths[name].relative_to(ROOT).as_posix() for name in action["skills"]]
        steps.append(dict(id=event, title=titles[event], read=refs, expect=action["expect"],
                          status="pending", evidence=None if version == 2 else ""))
    return dict(version=version, input=inputs, revision="", steps=steps)


def check_report(report, revision=None, evidence_root=None, *, allow_template=False):
    """Check completeness and plan drift. Never execute commands from evidence."""
    if not isinstance(report, dict):
        raise ValueError("Expected a report object")
    expected = plan(report.get("input"), version=report.get("version"))
    if report.keys() != expected.keys() or type(report["version"]) is not int or report["version"] not in (1, 2):
        raise ValueError("Unsupported report format")
    if allow_template and revision is None and report == expected:
        return [step["id"] for step in expected["steps"]]
    if not isinstance(report["revision"], str) or not report["revision"].strip():
        raise ValueError("Missing revision")
    if revision is not None and report["revision"] != revision:
        raise ValueError("Revision mismatch")
    if report["version"] == 2:
        if evidence_root is None or revision is None:
            raise ValueError("v2 requires an evidence root and expected revision")
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
            raise ValueError("v2 requires a full revision identifier")
    steps = report["steps"]
    if not isinstance(steps, list) or len(steps) != len(expected["steps"]):
        raise ValueError("Step count mismatch")
    pending = []
    for actual, wanted in zip(steps, expected["steps"]):
        if not isinstance(actual, dict) or actual.keys() != wanted.keys() or any(
            actual[k] != wanted[k] for k in ("id", "title", "read", "expect")
        ):
            raise ValueError(f"Plan drift at {wanted['id']}")
        if actual["status"] not in ("pending", "passed", "failed", "blocked"):
            raise ValueError(f"Invalid status at {wanted['id']}")
        if report["version"] == 1:
            if not isinstance(actual["evidence"], str):
                raise ValueError(f"Invalid evidence at {wanted['id']}")
            if actual["status"] != "passed" or not actual["evidence"].strip():
                pending.append(wanted["id"])
        elif actual["status"] != "passed":
            pending.append(wanted["id"])
        else:
            validate_evidence(actual["evidence"], report["revision"], evidence_root)
    return pending


def restore(state, revision, evidence_root, goal):
    validate_state(state)
    report = state["report"]
    current = plan(report["input"], version=report["version"])
    return resume_checkpoint(state, current, expected_revision=revision,
                             check_report=check_report, evidence_root=evidence_root,
                             expected_goal=goal)


def validated_progress(data, revision, evidence_root, goal, *, allow_template=False):
    """Use the same identity, evidence and blocker checks for next and check."""
    if isinstance(data, dict) and "report" in data:
        if goal is None or revision is None:
            raise ValueError("Checkpoint requires --goal and --revision")
        return restore(data, revision, evidence_root, goal)
    if goal is not None:
        raise ValueError("--goal requires a checkpoint")
    pending = check_report(data, revision, evidence_root, allow_template=allow_template)
    return dict(report=data, pending=pending, blockers=[])


def next_step(data, revision=None, evidence_root=None, goal=None):
    """Select one existing plan step without replaying evidence or executing actions."""
    result = validated_progress(data, revision, evidence_root, goal, allow_template=True)
    if result["blockers"]:
        return dict(state="blocked", blockers=result["blockers"],
                    external_effects=result["external_effects"], total=len(result["report"]["steps"]))
    step = describe_step(result["report"], result["pending"])
    if "external_effects" in result:
        step["external_effects"] = result["external_effects"]
    return step


def describe_step(report, pending):
    total = len(report["steps"])
    if not pending:
        return dict(state="complete", total=total)
    position, step = next((i, s) for i, s in enumerate(report["steps"], 1) if s["id"] == pending[0])
    action = read_json(SYSTEM / "actions.json")[step["id"]]
    state = "missing-evidence" if step["status"] == "passed" else step["status"]
    return dict(state=state, position=position, total=total, id=step["id"], title=step["title"],
                read=step["read"], guides=action.get("guides", []), expect=step["expect"])


def print_next(result):
    if "external_effects" in result:
        print("Сверьте фактический результат внешних действий до возможного повтора.")
    if result.get("blockers"):
        print("Работа заблокирована. Проверьте записи в контрольной точке.")
        for blocker in result["blockers"]:
            print("•", json.dumps(blocker, ensure_ascii=False))
        return
    if result["state"] == "complete":
        print("Отчёт заполнен. Проверки повторно не запускались.")
        return
    print(f'{result["position"]}/{result["total"]}. {result["title"]} [{result["id"]}]')
    print(result["expect"])
    for path in result["read"]:
        print("→", path)
    for path in result["guides"]:
        print("Справка по шагу →", path)
    notice = {
        "blocked": "Шаг заблокирован. Уточните, что мешает его выполнить.",
        "failed": "Проверка упала. Разберите сбой и повторите проверку.",
        "missing-evidence": "У шага со статусом passed нет подтверждения.",
    }
    if result["state"] in notice:
        print(notice[result["state"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("plan", help="Plan only, no project modifications")
    domains = read_json(SYSTEM / "route.model.json")["domains"]
    p.add_argument("task", choices=domains["task"])
    p.add_argument("--model", choices=domains["model"], default="plain")
    p.add_argument("--effects", action="store_true")
    p.add_argument("--ui", action="store_true")
    p.add_argument("--spec-first", action="store_true",
                   help="Request contract and conformance steps even for a local change")
    p.add_argument("--json", action="store_true", help="Emit a blank evidence report")
    p.add_argument("--evidence-v2", action="store_true", help="Emit structured evidence report with --json")
    n = commands.add_parser("next", help="Show the first unfinished step of a report or checkpoint")
    n.add_argument("--json", action="store_true")
    c = commands.add_parser("check", help="Check completion of a report or checkpoint without replay")
    for command in (n, c):
        command.add_argument("source", type=Path)
        command.add_argument("--goal", help="Required for checkpoints")
        command.add_argument("--revision", help="Required for checkpoints and populated v2 reports")
        command.add_argument("--evidence-root", type=Path)
    s = commands.add_parser("checkpoint", help="Save progress atomically")
    s.add_argument("report", type=Path)
    s.add_argument("destination", type=Path)
    s.add_argument("--goal", required=True, help="Specific task goal, not a status or route type")
    s.add_argument("--blocker", action="append", default=[], help="Add a blocker, keeping unresolved ones")
    s.add_argument("--resolve-blocker", action="append", default=[], metavar="TEXT",
                   help="Resolve a saved blocker by exact description after checking the outcome")
    u = commands.add_parser("resume", help="Validate checkpoint and emit remaining work")
    u.add_argument("checkpoint", type=Path)
    u.add_argument("--report-out", type=Path, help="Extract a verified report to a new file, requires --goal")
    u.add_argument("--goal", help="Reject a checkpoint belonging to another task goal")
    for command in (s, u):
        command.add_argument("--revision", required=True)
        command.add_argument("--evidence-root", type=Path)
    i = commands.add_parser("install", help="Link selected skills without replacing files")
    i.add_argument("--target", required=True, type=Path)
    i.add_argument("--dry-run", action="store_true")
    i.add_argument("--pin", metavar="TAG_OR_SHA", help="Use an isolated copy of a local tag or full commit")
    i.add_argument("names", nargs="*", default=["software-design"])
    listing = commands.add_parser("list", help="List core skills by area")
    listing.add_argument("--all", action="store_true", help="Include extensions and previous names")
    args = parser.parse_args()
    if args.command == "install":
        install(args.target, args.names, args.dry_run, args.pin)
    elif args.command == "list":
        for group, names in read_json(SYSTEM / "catalog.json")["groups"].items():
            if args.all or group not in EXTRA_GROUPS:
                print(group, "·", ", ".join(names))
    elif args.command == "checkpoint":
        if args.report.resolve() == args.destination.resolve():
            raise ValueError("Checkpoint must not overwrite report")
        blockers = save_checkpoint(args.destination, read_json(args.report), args.blocker,
                                   expected_revision=args.revision, check_report=check_report,
                                   evidence_root=args.evidence_root, goal=args.goal,
                                   resolved=args.resolve_blocker)
        print("Checkpoint saved.")
        if blockers:
            print(f"Unresolved blockers: {len(blockers)}. Review with resume.")
    elif args.command == "resume":
        if args.report_out is not None and args.goal is None:
            parser.error("--report-out requires --goal")
        result = restore(read_json(args.checkpoint), args.revision, args.evidence_root, args.goal)
        if args.report_out is not None:
            export_report(args.report_out, result["report"])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.command == "next":
        result = next_step(read_json(args.source), args.revision, args.evidence_root, args.goal)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print_next(result)
        return 0 if result["state"] in ("pending", "complete") else 1
    elif args.command == "check":
        result = validated_progress(read_json(args.source), args.revision, args.evidence_root, args.goal)
        if result["blockers"]:
            print(f'Unresolved blockers: {len(result["blockers"])}. Review with resume.', file=sys.stderr)
        if result["pending"]:
            print("Incomplete:", ", ".join(result["pending"]), file=sys.stderr)
        if result["blockers"] or result["pending"]:
            return 1
        integrity = "Artifact integrity checked. " if result["report"]["version"] == 2 else ""
        print("Report complete. " + integrity + "Evidence was not independently replayed.")
    else:
        if args.evidence_v2 and not args.json:
            parser.error("--evidence-v2 requires --json")
        result = plan({k: getattr(args, k) for k in domains}, version=2 if args.evidence_v2 else 1)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            opened = set()
            for n, step in enumerate(result["steps"], 1):
                print(f"{n}. {step['title']} [{step['id']}]")
                for path in step["read"]:
                    if path not in opened:
                        print("   →", path)
                        opened.add(path)
                print("  ", step["expect"])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(2)
