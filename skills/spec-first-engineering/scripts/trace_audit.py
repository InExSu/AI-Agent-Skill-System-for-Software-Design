#!/usr/bin/env python3
"""Check R → A links in the small Markdown subset used by spec-first-engineering."""
import argparse
import re
from pathlib import Path

HEADER = ["№", "Дано", "Когда", "Тогда", "Покрывает"]


def cells(row):
    if not row.startswith("|") or not row.endswith("|"):
        return []
    return [field.strip() for field in row[1:-1].split("|")]


def audit(text):
    """Return requirement → criterion IDs. Never execute or interpret specification text."""
    requirements, cases, seen = {}, {}, set()
    fence = None
    table = None
    for number, line in enumerate(text.splitlines(), 1):
        row = line.strip()
        if fence:
            if row.startswith(fence) and not row.strip(fence[0]):
                fence = None
            continue
        marker = re.match(r"`{3,}|~{3,}", row)
        if marker:
            fence = marker.group()
            continue
        definition = re.fullmatch(r"- ([RI][1-9][0-9]*)\.\s+(.+)", row)
        if definition:
            key = definition[1]
            if key in seen:
                raise ValueError(f"Line {number}: duplicate {key}")
            seen.add(key)
            if key.startswith("R"):
                requirements[key] = []
        elif re.match(r"- [RI][0-9]", row):
            raise ValueError(f"Line {number}: expected '- R1. description' or '- I1. description'")
        fields = cells(row)
        if fields == HEADER:
            if table is not None:
                raise ValueError(f"Line {number}: multiple acceptance tables")
            table = "separator"
        elif table == "separator":
            if len(fields) != len(HEADER) or not all(re.fullmatch(r":?-{3,}:?", x) for x in fields):
                raise ValueError(f"Line {number}: invalid table separator")
            table = "rows"
        elif table == "rows" and row.startswith("|"):
            if (len(fields) != len(HEADER) or not all(fields)
                    or not re.fullmatch(r"A[1-9][0-9]*", fields[0])):
                raise ValueError(f"Line {number}: invalid acceptance row")
            key = fields[0]
            if key in cases:
                raise ValueError(f"Line {number}: duplicate {key}")
            refs = [item.strip() for item in fields[-1].split(",")]
            if len(refs) != len(set(refs)) or not all(re.fullmatch(r"R[1-9][0-9]*", x) for x in refs):
                raise ValueError(f"Line {number}: expected unique, comma-separated R IDs")
            cases[key] = refs
        elif re.match(r"\|?\s*A[0-9]+\s*\|", row):
            raise ValueError(f"Line {number}: criterion outside the acceptance table")
        elif table == "rows":
            table = "done"
    if fence or not requirements or not cases:
        raise ValueError("Expected requirements, a non-empty acceptance table and closed code fences")
    for case, refs in cases.items():
        for ref in refs:
            if ref not in requirements:
                raise ValueError(f"{case}: unknown requirement {ref}")
            requirements[ref].append(case)
    missing = [key for key, links in requirements.items() if not links]
    if missing:
        raise ValueError("Missing acceptance criteria for " + ", ".join(missing))
    return requirements


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    args = parser.parse_args()
    try:
        links = audit(args.spec.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{args.spec}: {exc}\n")
    for key, ids in links.items():
        print(key, "→", ", ".join(ids))
