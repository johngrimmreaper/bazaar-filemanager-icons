#!/usr/bin/env python3
"""Core Bazaar/Breezy status logic for bazaar-filemanager-icons.

The module deliberately avoids importing GI so it can be tested without
Nautilus, Nemo, or Caja installed. The file-manager extension imports this
module and only adds the GI-specific InfoProvider glue.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence
from urllib.parse import unquote, urlparse

PROJECT_NAME = "bazaar-filemanager-icons"
CONFIG_DIR = os.path.join(os.getenv("XDG_CONFIG_HOME", os.path.join(os.getenv("HOME", ""), ".config")), PROJECT_NAME)
BLACKLIST_FILE = os.path.join(CONFIG_DIR, "blacklist.conf")

BLACKLIST_TEMPLATE = """# bazaar-filemanager-icons blacklist file.
#
# The extension ignores files in any directories listed in this file and in
# their subdirectories.
#
# Blank lines and lines beginning with '#' are ignored. End-of-line comments
# are not supported; a '#' inside a line is treated as part of the path.
#
# Example:
# /home/reaper/vendor/huge-bazaar-working-tree
"""


class BazaarError(RuntimeError):
    """Base class for Bazaar/Breezy status errors."""


class BazaarNotAvailable(BazaarError):
    """Raised when neither brz nor bzr is available."""


class BazaarNotAWorkingTree(BazaarError):
    """Raised when a path is not inside a Bazaar/Breezy working tree."""


@dataclass(frozen=True)
class BazaarStatus:
    """Collapsed Bazaar/Breezy status for one path."""

    item: str = "none"

    @property
    def severity(self) -> int:
        return status_severity(self)

    @property
    def emblem(self) -> Optional[str]:
        return status_to_emblem(self)


STATUS_SEVERITY = {
    "none": 0,
    "clean": 1,
    "ignored": 2,
    "unknown": 3,
    "renamed": 4,
    "added": 5,
    "removed": 6,
    "missing": 7,
    "modified": 8,
    "conflicted": 10,
}

SECTION_STATUSES = {
    "modified": "modified",
    "added": "added",
    "removed": "removed",
    "deleted": "missing",
    "missing": "missing",
    "renamed": "renamed",
    "kind changed": "modified",
    "unknown": "unknown",
    "ignored": "ignored",
    "conflicts": "conflicted",
    "conflict": "conflicted",
}

SHORT_STATUS_LETTERS = {
    "M": "modified",
    "A": "added",
    "R": "removed",
    "D": "missing",
    "!": "missing",
    "?": "unknown",
    "I": "ignored",
    "C": "conflicted",
    "K": "modified",  # kind changed in some Bazaar/Breezy short output variants
}

CONFLICT_PATH_PATTERNS = [
    re.compile(r"^(?:Text|Contents|Path|Duplicate|Parent loop|Unversioned parent|Deleting parent) conflict(?: in)?\s+(?P<path>.+)$", re.I),
    re.compile(r"^Conflict(?: adding| moving| deleting)?(?: file| directory)?\s+(?P<path>.+)$", re.I),
]


def status_severity(status: BazaarStatus) -> int:
    return STATUS_SEVERITY.get(status.item, STATUS_SEVERITY["conflicted"])


def status_to_emblem(status: BazaarStatus, *, repo_root: bool = False) -> Optional[str]:
    """Map a parsed Bazaar/Breezy status to an installed emblem name."""
    if status.item == "conflicted":
        return "bzr-conflicted"
    if status.item == "modified":
        return "bzr-modified"
    if status.item == "added":
        return "bzr-added"
    if status.item == "removed":
        return "bzr-removed"
    if status.item == "missing":
        return "bzr-missing"
    if status.item == "renamed":
        return "bzr-renamed"
    if status.item == "unknown":
        return "bzr-unknown"
    if status.item == "ignored":
        return "bzr-ignored"
    if status.item in {"clean", "none"}:
        return "bzr-repo" if repo_root else "bzr-clean"
    return "bzr-error"


def strongest_status(statuses: Iterable[BazaarStatus]) -> BazaarStatus:
    statuses = list(statuses)
    if not statuses:
        return BazaarStatus("clean")
    return max(statuses, key=lambda s: s.severity)


def ensure_blacklist_file() -> None:
    try:
        os.makedirs(os.path.dirname(BLACKLIST_FILE), exist_ok=True)
        if not os.path.exists(BLACKLIST_FILE):
            with open(BLACKLIST_FILE, "w", encoding="utf-8") as f:
                f.write(BLACKLIST_TEMPLATE)
    except OSError:
        # A broken home/config directory should not break the file manager.
        return


def read_blacklist() -> List[str]:
    ensure_blacklist_file()
    paths: List[str] = []
    try:
        with open(BLACKLIST_FILE, encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                paths.append(os.path.abspath(os.path.expanduser(line)).rstrip(os.sep) + os.sep)
    except OSError:
        return []
    return paths


def blacklisted(path: str, blacklist: Optional[Sequence[str]] = None) -> bool:
    path = os.path.abspath(path).rstrip(os.sep) + os.sep
    for entry in blacklist if blacklist is not None else read_blacklist():
        if path.startswith(entry):
            return True
    return False


def get_filepath_from_uri(uri: str) -> Optional[str]:
    """Extract an absolute local path from a file-manager URI."""
    parsed = urlparse(uri)
    if parsed.scheme != "file":
        return None
    netloc = unquote(parsed.netloc)
    path = unquote(parsed.path)
    return os.path.abspath(os.path.join(os.sep + netloc, path.lstrip(os.sep)))


def get_filepath(file_info) -> Optional[str]:
    """Extract an absolute local path from a Nautilus/Nemo/Caja FileInfo."""
    try:
        return get_filepath_from_uri(file_info.get_uri())
    except Exception:
        return None


def find_bazaar_command() -> str:
    """Return the preferred Bazaar-compatible command.

    Breezy (`brz`) is preferred because it is the maintained Python 3 fork of
    Bazaar. Legacy Bazaar (`bzr`) is accepted as a fallback.
    """
    for command in ("brz", "bzr"):
        if shutil.which(command):
            return command
    raise BazaarNotAvailable("neither brz nor bzr command is installed")


def find_bazaar_admin_ancestor(path: str) -> Optional[str]:
    """Return nearest ancestor containing a .bzr admin dir/file, if any."""
    current = Path(path).resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        admin = candidate / ".bzr"
        if admin.exists():
            return str(candidate)
    return None


def bazaar_call(args: Sequence[str], cwd: Optional[str] = None) -> str:
    command = find_bazaar_command()
    cmd = [command, *args]
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise BazaarNotAvailable("neither brz nor bzr command is installed") from exc

    if proc.returncode != 0:
        raise BazaarNotAWorkingTree((proc.stderr or proc.stdout or "Bazaar/Breezy command failed").strip())
    return proc.stdout


def working_tree_root(path: str) -> Optional[str]:
    if blacklisted(path):
        return None
    admin = find_bazaar_admin_ancestor(path)
    if admin is None:
        return None

    # `root` exists in Bazaar and Breezy. The ancestor precheck avoids spawning
    # a process for every ordinary non-versioned directory.
    try:
        root = bazaar_call(["root"], cwd=admin).strip()
    except BazaarError:
        return None
    return os.path.abspath(root) if root else os.path.abspath(admin)


def _absolute_from_bazaar_path(root: str, relpath: str) -> str:
    relpath = _normalise_reported_path(relpath)
    relpath = relpath.replace("/", os.sep)
    return os.path.abspath(os.path.join(root, relpath))


def _normalise_reported_path(path: str) -> str:
    path = path.strip()
    if not path:
        return path
    if " => " in path:
        path = path.split(" => ", 1)[1].strip()
    path = re.sub(r"\s+\(.*\)$", "", path).strip()
    path = path.strip('"')
    return path


def _parse_section_path(line: str, current_status: str) -> Optional[str]:
    line = line.strip()
    if not line:
        return None

    if current_status == "conflicted":
        conflict = _extract_conflict_path(line)
        return conflict or line

    return _normalise_reported_path(line)


def _extract_conflict_path(line: str) -> Optional[str]:
    line = line.strip()
    for pattern in CONFLICT_PATH_PATTERNS:
        match = pattern.match(line)
        if match:
            return _normalise_reported_path(match.group("path"))
    if ":" in line:
        # Breezy has had several conflict message styles. As a conservative
        # fallback, use the text after the final colon when it looks path-like.
        candidate = line.rsplit(":", 1)[1].strip()
        if candidate and not candidate.lower().startswith(("this", "see ")):
            return _normalise_reported_path(candidate)
    return None


def parse_bazaar_status_output(text: str, root: str) -> Dict[str, BazaarStatus]:
    """Parse `brz status` / `bzr status` output into absolute path statuses.

    The normal Bazaar status format is section based, for example:

        modified:
          file.txt
        unknown:
          scratch.txt

    This parser also accepts common short-status lines so unit tests and future
    command changes are handled in one place.
    """
    root = os.path.abspath(root)
    statuses: Dict[str, BazaarStatus] = {}
    current_status: Optional[str] = None

    for raw in text.splitlines():
        if not raw.strip():
            continue

        stripped = raw.strip()
        lower = stripped.rstrip(":").lower()
        if stripped.endswith(":") and lower in SECTION_STATUSES:
            current_status = SECTION_STATUSES[lower]
            continue

        if raw[0].isspace() and current_status:
            path = _parse_section_path(raw, current_status)
            if path:
                statuses[_absolute_from_bazaar_path(root, path)] = BazaarStatus(current_status)
            continue

        # Best-effort support for short status output such as `M  file` or
        # `?   file`. Bazaar's long output remains the primary target.
        code = stripped[0]
        if code in SHORT_STATUS_LETTERS:
            path = stripped[1:].strip()
            if path:
                statuses[_absolute_from_bazaar_path(root, path)] = BazaarStatus(SHORT_STATUS_LETTERS[code])

    return statuses


def parse_bazaar_ignored_output(text: str, root: str) -> Dict[str, BazaarStatus]:
    """Parse `brz ignored` / `bzr ignored` output as ignored paths."""
    root = os.path.abspath(root)
    statuses: Dict[str, BazaarStatus] = {}
    for raw in text.splitlines():
        path = raw.strip()
        if not path or path.startswith("#"):
            continue
        if path.lower().startswith("ignored ") and ":" in path:
            path = path.split(":", 1)[1].strip()
        statuses[_absolute_from_bazaar_path(root, path)] = BazaarStatus("ignored")
    return statuses


def parse_bazaar_conflicts_output(text: str, root: str) -> Dict[str, BazaarStatus]:
    """Parse `brz conflicts` / `bzr conflicts` output as conflicted paths."""
    root = os.path.abspath(root)
    statuses: Dict[str, BazaarStatus] = {}
    for raw in text.splitlines():
        path = _extract_conflict_path(raw) or raw.strip()
        if not path:
            continue
        statuses[_absolute_from_bazaar_path(root, path)] = BazaarStatus("conflicted")
    return statuses


def bazaar_status_snapshot(path: str) -> Dict[str, BazaarStatus]:
    """Return a recursive local Bazaar/Breezy status snapshot for a path."""
    root = working_tree_root(path)
    if root is None:
        raise BazaarNotAWorkingTree(f"not a Bazaar/Breezy working tree: {path}")

    output = bazaar_call(["status"], cwd=root)
    statuses = parse_bazaar_status_output(output, root)

    # Ignored and conflict reporting have varied across Bazaar/Breezy versions,
    # so these probes are best effort. Normal status data remains useful even if
    # a legacy client lacks one of these commands.
    try:
        ignored_output = bazaar_call(["ignored"], cwd=root)
    except BazaarError:
        ignored_output = ""
    for path_key, status in parse_bazaar_ignored_output(ignored_output, root).items():
        statuses.setdefault(path_key, status)

    try:
        conflicts_output = bazaar_call(["conflicts"], cwd=root)
    except BazaarError:
        conflicts_output = ""
    statuses.update(parse_bazaar_conflicts_output(conflicts_output, root))
    return statuses


def _immediate_child(directory: str, path: str) -> Optional[str]:
    directory = os.path.abspath(directory)
    path = os.path.abspath(path)
    if path == directory:
        return directory
    try:
        rel = os.path.relpath(path, directory)
    except ValueError:
        return None
    if rel.startswith("..") or rel == os.curdir:
        return None
    first = rel.split(os.sep, 1)[0]
    return os.path.join(directory, first)


def aggregate_directory_statuses(directory: str, snapshot: Mapping[str, BazaarStatus], *, repo_root: Optional[str] = None) -> Dict[str, str]:
    """Aggregate a recursive Bazaar/Breezy snapshot to immediate children."""
    directory = os.path.abspath(directory)
    grouped: Dict[str, List[BazaarStatus]] = {}

    for path, status in snapshot.items():
        child = _immediate_child(directory, path)
        if child is None:
            continue
        grouped.setdefault(child, []).append(status)

    results: Dict[str, str] = {}
    for child, statuses in grouped.items():
        status = strongest_status(statuses)
        emblem = status_to_emblem(status, repo_root=(repo_root is not None and os.path.abspath(child) == os.path.abspath(repo_root)))
        if emblem:
            results[child] = emblem
    return results


def directory_status(directory: str) -> Dict[str, str]:
    """Return emblem names for immediate children of a displayed directory."""
    directory = os.path.abspath(directory)
    if blacklisted(directory):
        return {}

    root = working_tree_root(directory)
    if root is None:
        # Not itself inside a working tree; still detect Bazaar working-tree
        # roots directly below the displayed folder.
        results: Dict[str, str] = {}
        try:
            names = os.listdir(directory)
        except OSError:
            return {}
        for name in names:
            child = os.path.join(directory, name)
            if not os.path.isdir(child):
                continue
            child_root = working_tree_root(child)
            if child_root and os.path.abspath(child_root) == os.path.abspath(child):
                try:
                    snapshot = bazaar_status_snapshot(child)
                    root_status = strongest_status(snapshot.values())
                    results[child] = status_to_emblem(root_status, repo_root=True) or "bzr-repo"
                except BazaarError:
                    results[child] = "bzr-repo"
        return results

    try:
        snapshot = bazaar_status_snapshot(directory)
    except BazaarError:
        return {}
    return aggregate_directory_statuses(directory, snapshot, repo_root=root)
