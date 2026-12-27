"""Offline evidence integrity checks; never execute supplied commands."""
import hashlib
import re
from pathlib import Path


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate(record, revision, root):
    if not isinstance(record, dict):
        raise ValueError("Expected structured evidence")
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
        raise ValueError("Expected full commit identifier")
    if record.get("revision") != revision:
        raise ValueError("Evidence revision mismatch")
    for key in ("producer", "environment"):
        if not nonempty(record.get(key)):
            raise ValueError("Missing " + key)
    ids = record.get("requirements")
    if not isinstance(ids, list) or not ids or not all(map(nonempty, ids)) or len(set(ids)) != len(ids):
        raise ValueError("Invalid requirement identifiers")
    kind = record.get("kind")
    if kind == "command":
        argv = record.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(x, str) for x in argv) or not argv[0]:
            raise ValueError("Invalid command arguments")
        if type(record.get("exit_code")) is not int or record["exit_code"] != 0:
            raise ValueError("Command did not pass")
    elif kind == "review":
        for key in ("reviewer", "scope", "findings"):
            if not nonempty(record.get(key)):
                raise ValueError("Missing " + key)
    else:
        raise ValueError("Unknown evidence kind")
    path = record.get("artifact")
    digest = record.get("sha256")
    if not nonempty(path) or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid artifact reference")
    relative = Path(path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Artifact must be relative")
    root = Path(root).resolve(strict=True)
    artifact = (root / relative).resolve(strict=True)
    if not artifact.is_relative_to(root) or not artifact.is_file():
        raise ValueError("Artifact outside evidence root or not a file")
    h = hashlib.sha256()
    with artifact.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            h.update(chunk)
    if h.hexdigest() != digest:
        raise ValueError("Artifact digest mismatch")
