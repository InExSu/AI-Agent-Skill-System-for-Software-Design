#!/usr/bin/env python3
"""Offline verification of routes, diagrams, compilers and examples."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SKILLS = ROOT / "skills"
HUB = SKILLS / "drakonhub"
CODE = SKILLS / "drakon-4-code"
SIL = SKILLS / "drakon-silhouette"
PY = sys.executable


def run(*args, cwd=ROOT, quiet=False):
    if not quiet:
        print("+", *args, flush=True)
    subprocess.run(args, cwd=cwd, check=True, timeout=420,
                   stdout=subprocess.DEVNULL if quiet else None)


def templates(tmp):
    for path in sorted((SIL / "templates").glob("*.sil")):
        run(PY, "scripts/sil_compile.py", "to-drakon", path, tmp / (path.stem + ".drakon"), cwd=SIL)
    for path in sorted((HUB / "templates").iterdir()):
        if path.suffix in (".drakon", ".graf", ".seq", ".sm"):
            run(PY, "scripts/drakon_tool.py", "check", path, cwd=HUB, quiet=True)
        if path.suffix in (".drakon", ".seq", ".sm"):
            run(PY, "scripts/drakon_tool.py", "read", path, cwd=HUB, quiet=True)
        if path.suffix == ".drakon":
            run(PY, "scripts/drakon_dsl.py", "roundtrip", path, cwd=HUB, quiet=True)
    run(PY, "scripts/drakon_dsl.py", "to-drakon", "templates/workout.dsl", tmp/"workout.drakon", cwd=HUB)
    run(PY, "scripts/drakon_tool.py", "check", tmp/"workout.drakon", cwd=HUB)
    run(PY, "scripts/drakon_dsl.py", "to-dsl", tmp/"workout.drakon", tmp/"workout.dsl", cwd=HUB)
    run(PY, "scripts/drakon_render.py", "map", "templates/minimal.drakon", cwd=HUB, quiet=True)
    for name, fmt, marker in [
        ("silhouette.drakon", "svg", "<svg"), ("silhouette.drakon", "mermaid", "flowchart"),
        ("oauth2-flow.seq", "mermaid", "sequenceDiagram"), ("order-state.sm", "mermaid", "stateDiagram-v2")
    ]:
        target = tmp / (name + "." + fmt)
        run(PY, "scripts/drakon_render.py", fmt, "templates/"+name, target, cwd=HUB)
        if marker not in target.read_text(encoding="utf-8"):
            raise ValueError(f"Unexpected output for {name} ({fmt})")


def javascript():
    run("node", "--test", SKILLS / "quality-tests/cart.test.mjs")
    run("node", "--test", "examples/project-js/test.mjs", cwd=CODE)
    run(PY, "examples/native-orders/build.py", "--check", cwd=CODE)
    run(PY, "examples/native-orders/verify.py", cwd=CODE)
    for compiler, manifest, example, module in [
        ("hierarchy", "hierarchy/hierarchy.json", "hierarchy-js", "machines.mjs"),
        ("concurrent", "concurrent-order/group.json", "concurrent-js", "group.mjs"),
        ("compose", "composed-order.json", "composition-js", "")
    ]:
        folder = CODE / "examples" / example
        run(PY, CODE / f"scripts/compile_{compiler}_js.py", HUB / "examples" / manifest,
            folder / "generated" / module, "--check")
        run(PY, folder / "verify.py")


def php_example(tmp):
    demo = tmp / "php"
    shutil.copytree(CODE / "examples", demo, ignore=shutil.ignore_patterns("generated","*-js","native-orders"))
    for cmd in [("generate.php",), ("generate.php", "--check"), ("verify.php",), ("recovery_model.php",)]:
        run("php", *cmd, cwd=demo)


def verify_pinned(ref, flags):
    """Run the selected version's own verifier, then check the installation again."""
    from design import install
    from pinning import snapshot_path

    with TemporaryDirectory() as directory:
        target = Path(directory) / "skills"
        entry = "software-design"
        install(target, [entry], dry_run=False, pin=ref)
        snapshot = snapshot_path(target)
        commit = (snapshot / ".design-commit").read_text().strip()
        print("Checking pinned revision", commit, *flags, flush=True)
        subprocess.run([PY, "verify.py", *flags], cwd=snapshot, check=True)

        # Reinstallation alone could recreate a deleted link and hide a regression.
        link = target / entry
        if not link.is_symlink() or link.resolve(strict=True) != snapshot / "skills" / entry:
            raise ValueError("Verification changed the entry link")
        install(target, [entry], dry_run=False, pin=commit)
        print("OK pinned revision", commit, *flags)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="System, routes, catalog and specification checks")
    parser.add_argument("--php", action="store_true", help="Also require PHP 8.3+ CLI")
    parser.add_argument("--pin", metavar="TAG_OR_SHA",
                        help="Install and run a trusted local revision in a temporary directory")
    args = parser.parse_args()
    if args.quick and args.php:
        parser.error("--php requires the full run")
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    if args.pin is not None:
        flags = ["--quick"] if args.quick else ["--php"] if args.php else []
        return verify_pinned(args.pin, flags)
    os.environ["DRAKONHUB_DIR"] = str(HUB)
    run(PY, "-m", "unittest", "discover", "-s", "tests")
    run(PY, SKILLS / "spec-first-engineering/scripts/check_demo_model.py")
    run(PY, SKILLS / "spec-first-engineering/scripts/trace_audit.py", ROOT / "docs/order.md")
    run(PY, HUB/"scripts/drakon_run.py", "check", "system/route.drakon", "system/route.model.json", "--json")
    if args.quick:
        print("OK quick checks only")
        return
    with TemporaryDirectory() as directory:
        tmp = Path(directory)
        run(PY, "-m", "unittest", "discover", "-s", "drakonhub/tests", cwd=SKILLS)
        run(PY, "drakon-silhouette/tests/test_sil.py", cwd=SKILLS)
        templates(tmp)
        javascript()
        report = tmp / "review.json"
        with report.open("w", encoding="utf-8") as output:
            subprocess.run([PY, "examples/order_review.py"], cwd=ROOT, stdout=output, check=True, timeout=90)
        run(PY, "design.py", "check", report)
        if args.php:
            php_example(tmp)
        else:
            print("SKIP optional PHP example (run with --php)")
    print("OK offline suite. Desktop, real services and agent hosts were not exercised.")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        sys.exit(str(error))
