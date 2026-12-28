#!/usr/bin/env python3
"""Read-only architecture budget and declared module dependency check."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re
import sys

SUFFIXES = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".css", ".html",
            ".json", ".drakon", ".dsl", ".py", ".php", ".svg"}
JS = {".js", ".mjs", ".ts", ".tsx", ".jsx"}
IMPORT = re.compile(r"""\b(?:import\s*(?:\(\s*|(?:[^;'"]*?\bfrom\s*)?)|export\s+[^;'"]*?\bfrom\s*)['"]([^'"]+)['"]""")

def check(root):
    root = Path(root).resolve()
    data = json.loads((root / "architecture.json").read_text(encoding="utf-8"))
    if data["version"] != 1 or not data["roots"] or not data["modules"]:
        raise ValueError("Expected nonempty architecture v1")
    def path(name):
        p = PurePosixPath(name)
        if p.is_absolute() or not p.parts or ".." in p.parts or "\\" in name:
            raise ValueError(f"Not a relative project path: {name}")
        target = root / p
        if not target.resolve().is_relative_to(root):
            raise ValueError(f"Path leaves root: {name}")
        return target
    errors, owners = [], {}
    modules = data["modules"]
    for name, module in modules.items():
        if not module["files"] or len(set(module["depends"])) != len(module["depends"]):
            raise ValueError(f"Empty module or duplicate dependencies: {name}")
        for dep in module["depends"]:
            if dep not in modules:
                raise ValueError(f"Unknown module {dep}")
        for file in module["files"]:
            target = path(file)
            if file in owners or not target.is_file() or target.is_symlink():
                raise ValueError(f"Duplicate, absent or linked file: {file}")
            owners[file] = name
    closed = set()
    def visit(name, stack):
        if name in stack:
            errors.append("Dependency cycle: " + " -> ".join([*stack, name]))
            return
        if name in closed:
            return
        for dep in modules[name]["depends"]:
            visit(dep, [*stack, name])
        closed.add(name)
    for name in modules:
        visit(name, [])
    seen = set()
    for name in data["roots"]:
        p = path(name)
        if not p.exists():
            raise ValueError(f"Missing source root: {name}")
        for f in ([p] if p.is_file() else p.rglob("*")):
            if f.is_symlink():
                errors.append(f"Linked source: {f.relative_to(root)}")
            elif f.is_file() and f.suffix in SUFFIXES:
                seen.add(f.relative_to(root).as_posix())
    for file in sorted(seen - owners.keys()):
        errors.append(f"Unowned source: {file}")
    for file in sorted(owners.keys() - seen):
        errors.append(f"Declared file outside scanned sources: {file}")
    generated = data.get("generated", {})
    exceptions = data.get("exceptions", {})
    limits = data.get("limits", {})
    max_lines, max_icons = limits.get("lines", 1000), limits.get("icons", 100)
    if not all(type(x) is int and x > 0 for x in (max_lines, max_icons)):
        raise ValueError("Limits must be positive integers")
    for file, build in generated.items():
        if file not in owners or not isinstance(build, str) or not build.strip():
            raise ValueError(f"Generated file needs owner and regeneration description: {file}")
    for file, exc in exceptions.items():
        if file not in owners or not isinstance(exc.get("reason"), str) or not exc["reason"].strip():
            raise ValueError(f"Exception needs existing file and justification: {file}")
        if not {"lines", "icons"} & exc.keys() or any(type(exc[k]) is not int or exc[k] <= 0
                                                      for k in ("lines", "icons") if k in exc):
            raise ValueError(f"Exception needs finite positive limit: {file}")
    for file in sorted(seen & owners.keys()):
        full = path(file)
        body = full.read_text(encoding="utf-8")
        exc = exceptions.get(file, {})
        if file not in generated:
            count = len(body.splitlines())
            if count > exc.get("lines", max_lines):
                errors.append(f"{file}: {count} lines > {exc.get('lines', max_lines)}")
        if full.suffix == ".drakon":
            items = json.loads(body)["items"]
            if not isinstance(items, dict):
                raise ValueError(f"Not a DRAKON item dictionary: {file}")
            if len(items) > exc.get("icons", max_icons):
                errors.append(f"{file}: {len(items)} icons > {exc.get('icons', max_icons)}")
        if full.suffix in JS:
            if re.search(r"""\bimport\s*\(\s*[^\s'"]""", body):
                errors.append(f"{file}: computed dynamic import is outside this profile")
            for target in IMPORT.findall(body):
                if not target.startswith("."):
                    continue
                resolved = (full.parent / target).resolve()
                try:
                    relative = resolved.relative_to(root).as_posix()
                except ValueError:
                    errors.append(f"{file}: import leaves project {target}")
                    continue
                if relative not in owners:
                    errors.append(f"{file}: import without owner {target}")
                elif owners[relative] != owners[file] and owners[relative] not in modules[owners[file]]["depends"]:
                    errors.append(f"{file}: undeclared dependency on {owners[relative]} ({target})")
    return errors, len(seen)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    try:
        errors, count = check(p.parse_args().root)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        print(f"OK architecture: {count} files")
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
