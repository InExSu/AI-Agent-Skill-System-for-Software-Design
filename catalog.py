"""Build the navigable index from the installation registry and skill metadata."""
import json
import re
import sys
from pathlib import Path
from design import ROOT, SYSTEM, EXTRA_GROUPS, discover, read_json, resolve


def description(path):
    # A strict subset of YAML. JSON quoting keeps ': ' and '#' inside the scalar.
    lines = path.read_text(encoding="utf-8").splitlines()
    if (len(lines) < 7 or lines[:3] != ["---", "name: " + path.parent.name, "license: MIT"]
            or lines[4] != "---" or not lines[3].startswith('description: "')
            or len(path.parent.name) > 64 or not "".join(lines[5:]).strip()):
        raise ValueError(f"Invalid skill header or empty body: {path}")
    text = json.loads(lines[3].removeprefix("description: "))
    if not 1 <= len(text.strip()) <= 1024 or '\n' in text:
        raise ValueError(f"Invalid description: {path}")
    return text


def render():
    paths = discover()
    index = read_json(SYSTEM / "catalog.json")
    names = [key for group in index["groups"].values() for key in group]
    if len(names) != len(set(names)) or set(names) != set(paths):
        raise ValueError("Catalog drift or duplicate entry: " + str(set(names) ^ set(paths)))
    if not set(index["requires"]) <= set(paths):
        raise ValueError("Unknown dependency owner")
    resolve(names, index, paths)
    primary = {name for group, members in index["groups"].items()
               if group not in EXTRA_GROUPS for name in members}
    for key in index["groups"]["Совместимость"]:
        owners = index["requires"].get(key, [])
        if len(owners) != 1 or owners[0] not in primary:
            raise ValueError(f"Expected a single core skill for {key}")
    legacy = len(index["groups"]["Совместимость"])
    extensions = sum(len(index["groups"].get(group, [])) for group in EXTRA_GROUPS
                     if group != "Совместимость")
    lines = ["# Каталог навыков", "",
             "Начните с [выбора задачи](../skills/software-design/SKILL.md). "
             "Зависимости нужны для установки. Система открывает инструкции по мере работы.",
             "", f"Основных навыков — {len(primary)}. "
             f"Расширений — {extensions}. Прежних имён — {legacy}."]
    for group, members in index["groups"].items():
        if group in EXTRA_GROUPS:
            lines += ["", "<details>", f"<summary>{group} ({len(members)})</summary>"]
        else:
            lines += ["", "## " + group]
        lines += ["", "| Навык | Когда использовать | Зависимости |", "|---|---|---|"]
        for key in members:
            path = paths[key]
            text = description(path).replace("|", r"\|")
            deps = ", ".join(f"[{dep}](../{paths[dep].relative_to(ROOT).as_posix()})"
                             for dep in index["requires"].get(key, [])) or "—"
            lines.append(f"| [{key}](../{path.relative_to(ROOT).as_posix()}) | {text} | {deps} |")
        if group in EXTRA_GROUPS:
            lines += ["", "</details>"]
    return "\n".join(lines) + "\n"


def check_links():
    for path in ROOT.rglob("*.md"):
        if set(path.parts) & {".git", ".cache", ".venv", "node_modules"}:
            continue
        body = re.sub(r"```.*?```|`[^`\n]*`", "", path.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\]\((?!https?:|mailto:|#)([^)\s]+)\)", body):
            resolved = (path.parent / target.split("#")[0]).resolve()
            if not resolved.is_relative_to(ROOT) or not resolved.exists():
                raise ValueError(f"Broken local link: {path} -> {target}")


if __name__ == "__main__":
    out = ROOT / "docs/catalog.md"
    if sys.argv[1:] == ["--check"]:
        if out.read_text(encoding="utf-8") != render():
            sys.exit("Stale docs/catalog.md. Run python3 catalog.py")
        check_links()
        print("OK catalog, metadata, dependencies and local links")
    elif not sys.argv[1:]:
        out.write_text(render(), encoding="utf-8")
    else:
        sys.exit("Usage: python3 catalog.py [--check]")
