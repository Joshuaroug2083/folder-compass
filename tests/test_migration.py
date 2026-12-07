"""Exercise migration approvals and undo against temporary workspaces."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "folder-compass"
    / "scripts"
    / "migration.py"
)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="compass-migration-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "workspace"
        self.root.mkdir()
        self.plan = self.base / "plan.json"
        self.receipt = self.base / "receipt.json"

    def file(self, relative, content):
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    def changes(self, *pairs):
        self.plan.write_text(
            json.dumps(
                {
                    "moves": [
                        {"source": source, "destination": destination}
                        for source, destination in pairs
                    ],
                }
            ),
            encoding="utf-8",
        )

    def cli(self, action, *args):
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(SCRIPT),
                action,
                "--root",
                str(self.root),
                *map(str, args),
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )

    def preview(self):
        result = self.cli("preview", "--plan", self.plan)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)["approval"]

    def apply(self, approved):
        return self.cli(
            "apply",
            "--plan",
            self.plan,
            "--approve",
            approved,
            "--receipt",
            self.receipt,
        )

    def undo(self):
        return self.cli("undo", "--receipt", self.receipt)

    def test_preview_apply_undo_and_repeat_undo(self):
        source = self.file("brief.md", "Approved brief")
        other = self.file("budget/quote.md", "Recorded quote")
        self.changes(
            ("brief.md", "reference/brief.md"), ("budget/quote.md", "work/quote.md")
        )
        approval = self.preview()
        self.assertTrue(source.is_file())
        self.assertFalse(self.receipt.exists())
        self.assertFalse((self.root / "reference").exists())

        response = self.apply(approval)
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertFalse(source.exists())
        self.assertFalse(other.exists())
        self.assertEqual(
            (self.root / "reference/brief.md").read_text(), "Approved brief"
        )
        self.assertTrue(self.receipt.is_file())

        response = self.undo()
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertTrue(source.is_file())
        self.assertEqual(other.read_text(), "Recorded quote")
        self.assertFalse((self.root / "reference/brief.md").exists())
        self.assertIn("Restored 0", self.undo().stdout)
        self.assertFalse((self.root / ".folder-compass.lock").exists())

    def test_source_edits_require_a_new_preview(self):
        source = self.file("brief.md", "Original")
        self.changes(("brief.md", "reference/brief.md"))
        approval = self.preview()
        source.write_text("Edited after review", encoding="utf-8")
        response = self.apply(approval)
        self.assertEqual(response.returncode, 2)
        self.assertIn("preview again", response.stderr)
        self.assertEqual(source.read_text(), "Edited after review")
        self.assertFalse(self.receipt.exists())

    def test_rejects_case_collisions_and_outside_paths(self):
        self.file("brief.md", "Source")
        self.file("Reference/brief.md", "Preserve me")
        for destination in ("../outside.md", "reference/brief.md", ".git/config"):
            with self.subTest(destination=destination):
                self.changes(("brief.md", destination))
                response = self.cli("preview", "--plan", self.plan)
                self.assertEqual(response.returncode, 2)
        self.assertEqual((self.root / "Reference/brief.md").read_text(), "Preserve me")

    def test_preview_rejects_conflicting_spelling_for_a_new_shared_directory(self):
        self.file("budget.md", "Approved budget")
        self.file("quotes.md", "Vendor quotes")
        self.changes(
            ("budget.md", "NewShelf/budget.md"), ("quotes.md", "newshelf/quotes.md")
        )
        result = self.cli("preview", "--plan", self.plan)
        self.assertEqual(result.returncode, 2)
        self.assertIn("case-insensitive directory collision", result.stderr)
        self.assertFalse((self.root / "NewShelf").exists())

    def test_undo_preflights_every_move_before_reversing_any(self):
        self.file("first.md", "First")
        self.file("second.md", "Second")
        self.changes(("first.md", "work/first.md"), ("second.md", "work/second.md"))
        response = self.apply(self.preview())
        self.assertEqual(response.returncode, 0, response.stderr)
        self.file("work/first.md", "User changed this after migration")

        response = self.undo()
        self.assertEqual(response.returncode, 2)
        self.assertIn("missing or changed", response.stderr)
        self.assertTrue((self.root / "work/second.md").is_file())
        self.assertFalse((self.root / "second.md").exists())

    def test_undo_recovers_interrupted_link_phase(self):
        source = self.file("brief.md", "Source bytes")
        self.changes(("brief.md", "reference/brief.md"))
        state = self.cli("preview", "--plan", self.plan)
        self.assertEqual(state.returncode, 0, state.stderr)
        self.receipt.write_text(state.stdout, encoding="utf-8")
        linked = self.root / "reference/brief.md"
        linked.parent.mkdir()
        os.link(source, linked)

        response = self.undo()
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertTrue(source.is_file())
        self.assertFalse(linked.exists())

    def test_apply_rolls_back_completed_moves_after_failure(self):
        source = self.file("first.md", "First")
        other = self.file("second.md", "Second")
        self.changes(("first.md", "work/first.md"), ("second.md", "work/second.md"))
        approval = self.preview()
        spec = importlib.util.spec_from_file_location(
            "compass_migration_under_test", SCRIPT
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        move_one = module.move_one

        def simulate_failure(root, source, destination, expected):
            if source == "second.md":
                raise OSError("simulated move failure")
            return move_one(root, source, destination, expected)

        with (
            patch.object(module, "move_one", simulate_failure),
            self.assertRaisesRegex(ValueError, "restored 1 completed moves"),
        ):
            module.apply(
                self.root.resolve(), module.read_json(self.plan), approval, self.receipt
            )

        self.assertEqual(source.read_text(), "First")
        self.assertEqual(other.read_text(), "Second")
        self.assertFalse((self.root / "work/first.md").exists())
        self.assertTrue(self.receipt.is_file())

    def test_conflicting_receipt_is_never_overwritten(self):
        source = self.file("brief.md", "Source bytes")
        self.changes(("brief.md", "reference/brief.md"))
        approval = self.preview()
        self.receipt.write_text("Leave this alone", encoding="utf-8")
        response = self.apply(approval)
        self.assertEqual(response.returncode, 2)
        self.assertEqual(self.receipt.read_text(), "Leave this alone")
        self.assertTrue(source.is_file())


if __name__ == "__main__":
    unittest.main()
