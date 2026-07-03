import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bazaar_filemanager_icons_core import (  # noqa: E402
    BazaarStatus,
    aggregate_directory_statuses,
    get_filepath_from_uri,
    parse_bazaar_conflicts_output,
    parse_bazaar_ignored_output,
    parse_bazaar_status_output,
    status_to_emblem,
    strongest_status,
)


class BazaarStatusParserTests(unittest.TestCase):
    def test_status_to_emblem(self):
        self.assertEqual(status_to_emblem(BazaarStatus("modified")), "bzr-modified")
        self.assertEqual(status_to_emblem(BazaarStatus("added")), "bzr-added")
        self.assertEqual(status_to_emblem(BazaarStatus("removed")), "bzr-removed")
        self.assertEqual(status_to_emblem(BazaarStatus("missing")), "bzr-missing")
        self.assertEqual(status_to_emblem(BazaarStatus("renamed")), "bzr-renamed")
        self.assertEqual(status_to_emblem(BazaarStatus("unknown")), "bzr-unknown")
        self.assertEqual(status_to_emblem(BazaarStatus("ignored")), "bzr-ignored")
        self.assertEqual(status_to_emblem(BazaarStatus("conflicted")), "bzr-conflicted")
        self.assertEqual(status_to_emblem(BazaarStatus("clean"), repo_root=True), "bzr-repo")
        self.assertEqual(status_to_emblem(BazaarStatus("clean")), "bzr-clean")

    def test_parse_section_status_output(self):
        root = tempfile.mkdtemp()
        text = """
modified:
  src/main.c
added:
  src/new.c
removed:
  old.c
missing:
  gone.c
renamed:
  old-name.c => new-name.c
unknown:
  scratch.txt
ignored:
  build/cache.o
conflicts:
  Text conflict in conflicted.txt
"""
        statuses = parse_bazaar_status_output(text, root)
        self.assertEqual(statuses[os.path.join(root, "src", "main.c")], BazaarStatus("modified"))
        self.assertEqual(statuses[os.path.join(root, "src", "new.c")], BazaarStatus("added"))
        self.assertEqual(statuses[os.path.join(root, "old.c")], BazaarStatus("removed"))
        self.assertEqual(statuses[os.path.join(root, "gone.c")], BazaarStatus("missing"))
        self.assertEqual(statuses[os.path.join(root, "new-name.c")], BazaarStatus("renamed"))
        self.assertEqual(statuses[os.path.join(root, "scratch.txt")], BazaarStatus("unknown"))
        self.assertEqual(statuses[os.path.join(root, "build", "cache.o")], BazaarStatus("ignored"))
        self.assertEqual(statuses[os.path.join(root, "conflicted.txt")], BazaarStatus("conflicted"))

    def test_parse_short_status_output(self):
        root = tempfile.mkdtemp()
        text = """
M  modified.txt
A  added.txt
R  removed.txt
!  missing.txt
?  unknown.txt
I  ignored.txt
C  conflict.txt
"""
        statuses = parse_bazaar_status_output(text, root)
        self.assertEqual(statuses[os.path.join(root, "modified.txt")], BazaarStatus("modified"))
        self.assertEqual(statuses[os.path.join(root, "added.txt")], BazaarStatus("added"))
        self.assertEqual(statuses[os.path.join(root, "removed.txt")], BazaarStatus("removed"))
        self.assertEqual(statuses[os.path.join(root, "missing.txt")], BazaarStatus("missing"))
        self.assertEqual(statuses[os.path.join(root, "unknown.txt")], BazaarStatus("unknown"))
        self.assertEqual(statuses[os.path.join(root, "ignored.txt")], BazaarStatus("ignored"))
        self.assertEqual(statuses[os.path.join(root, "conflict.txt")], BazaarStatus("conflicted"))

    def test_parse_ignored_and_conflicts_output(self):
        root = tempfile.mkdtemp()
        ignored = parse_bazaar_ignored_output("build/output.o\n", root)
        conflicts = parse_bazaar_conflicts_output("Text conflict in src/app.c\n", root)
        self.assertEqual(ignored[os.path.join(root, "build", "output.o")], BazaarStatus("ignored"))
        self.assertEqual(conflicts[os.path.join(root, "src", "app.c")], BazaarStatus("conflicted"))

    def test_strongest_status_prefers_conflict_over_modified(self):
        result = strongest_status([BazaarStatus("modified"), BazaarStatus("conflicted"), BazaarStatus("unknown")])
        self.assertEqual(result, BazaarStatus("conflicted"))

    def test_aggregate_directory_statuses_to_immediate_children(self):
        root = tempfile.mkdtemp()
        src = os.path.join(root, "src")
        nested = os.path.join(src, "nested")
        snapshot = {
            os.path.join(src, "main.c"): BazaarStatus("modified"),
            os.path.join(nested, "generated.c"): BazaarStatus("unknown"),
            os.path.join(root, "README.md"): BazaarStatus("clean"),
        }
        result = aggregate_directory_statuses(root, snapshot, repo_root=root)
        self.assertEqual(result[src], "bzr-modified")
        self.assertEqual(result[os.path.join(root, "README.md")], "bzr-clean")

    def test_repo_root_clean_uses_repo_emblem(self):
        root = tempfile.mkdtemp()
        snapshot = {root: BazaarStatus("clean")}
        result = aggregate_directory_statuses(root, snapshot, repo_root=root)
        self.assertEqual(result[root], "bzr-repo")

    def test_file_uri_decoding(self):
        self.assertEqual(get_filepath_from_uri("file:///tmp/Bazaar%20Tree"), "/tmp/Bazaar Tree")


if __name__ == "__main__":
    unittest.main()
