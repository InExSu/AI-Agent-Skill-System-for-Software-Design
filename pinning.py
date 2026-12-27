"""Make a task-local copy of an exact local Git commit without running its code."""
import io
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


def snapshot_path(target):
    return target.with_name("." + target.name + ".design")


def git(root, *args):
    proc = subprocess.run(["git", "-C", root, *args], capture_output=True)
    if proc.returncode:
        raise ValueError("Cannot read local version. Supply an available tag or full commit ID.")
    return proc.stdout


def snapshot(root, ref):
    if not (root / ".git").exists():
        raise ValueError("Run install --pin from the system's Git checkout")
    if re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", ref):
        rev = ref.lower()
    else:
        rev = "refs/tags/" + ref
        git(root, "check-ref-format", rev)
    commit = git(root, "rev-parse", "--verify", "--end-of-options", rev + "^{commit}").decode().strip()
    if not rev.startswith("refs/") and rev != commit:
        raise ValueError("Provide a full commit ID, not another Git object")
    files = {}
    archive = git(root, "archive", "--format=tar", commit)
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        for member in tar:
            if member.isdir():
                continue
            path = Path(member.name)
            if (not member.isfile() or path.is_absolute() or ".." in path.parts
                    or path in files or path == Path(".design-commit")):
                raise ValueError(f"Unsupported snapshot entry: {path}")
            files[path] = (tar.extractfile(member).read(), member.mode & 0o777)
    if not {Path("design.py"), Path("system/catalog.json"), Path("skills/software-design/SKILL.md")} <= files.keys():
        raise ValueError("Commit does not contain the skill system")
    files[Path(".design-commit")] = ((commit + "\n").encode(), 0o644)
    return commit, files


def verify_copy(destination, files):
    """Reject a different version or locally modified files. Ignore Python caches."""
    if destination.is_symlink() or not destination.is_dir():
        raise ValueError(f"Snapshot location occupied: {destination}")
    actual = set()
    for directory, dirs, names in os.walk(destination):
        for name in dirs + names:
            if (Path(directory) / name).is_symlink():
                raise ValueError("Unexpected link inside snapshot")
        dirs[:] = [name for name in dirs if name != "__pycache__"]
        actual.update((Path(directory) / name).relative_to(destination) for name in names)
    if actual != files.keys() or any((destination / path).read_bytes() != data
                                     for path, (data, _) in files.items()):
        raise ValueError("Different or modified snapshot. Use a separate target for a new task.")


def materialize(destination, files, dry_run):
    if destination.exists() or destination.is_symlink():
        verify_copy(destination, files)
        return
    if dry_run:
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        stage = Path(tmp) / "snapshot"
        for path, (data, mode) in files.items():
            out = stage / path
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            out.chmod(mode)
        stage.rename(destination)
