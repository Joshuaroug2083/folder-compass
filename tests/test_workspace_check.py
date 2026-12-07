"""Test the workspace checker from a clean, project-local installation."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "folder-compass"


class WorkspaceCheckTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="folder-compass-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.root = self.base / "workspace with spaces"
        self.root.mkdir()
        self.installed = self.root / ".agents" / "skills" / SKILL.name
        shutil.copytree(SKILL, self.installed)

    def cli(self, action, *args):
        script = self.installed / "scripts" / "workspace_check.py"
        return subprocess.run(
            [
                sys.executable,
                "-B",
                str(script),
                action,
                "--root",
                str(self.root),
                *args,
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )

    def write(self, name, value):
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(value, encoding="utf-8")

    def test_inventory_limits_and_omits_generated_and_local_config(self):
        self.write("notes/current.md", "Working notes")
        self.write("node_modules/pkg/index.js", "")
        self.write(".git/config", "")
        self.write(".env.local", "local project setting")
        depth_one = json.loads(self.cli("inventory", "--depth", "1", "--json").stdout)
        paths = {item["path"] for item in depth_one["entries"]}
        self.assertEqual(paths, {".agents", "notes"})
        full = json.loads(self.cli("inventory", "--depth", "2", "--json").stdout)
        self.assertIn({"path": "notes/current.md", "type": "file"}, full["entries"])
        self.assertFalse(full["truncated"])
        limited = json.loads(self.cli("inventory", "--limit", "1", "--json").stdout)
        self.assertTrue(limited["truncated"])
        self.assertEqual(len(limited["entries"]), 1)

    def test_verifies_imports_spaces_and_relative_routes(self):
        self.write("AGENTS.md", "[A document](<docs/my brief.md>)\n")
        self.write("CLAUDE.md", "@./AGENTS.md\n")
        self.write("docs/my brief.md", "[Root guide](../AGENTS.md#purpose)\n")
        for guide in ("AGENTS.md", "CLAUDE.md", "docs/my brief.md"):
            with self.subTest(guide=guide):
                result = self.cli("verify", "--guide", guide, "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["checked"], 1)

    def test_reports_missing_and_outside_targets_and_skips_fences(self):
        (self.base / "elsewhere.md").write_text(
            "Outside this project", encoding="utf-8"
        )
        self.write(
            "AGENTS.md",
            (
                "# Workspace\n[Missing](missing.md)\n"
                "[Outside](../elsewhere.md)\n"
                "[Web](https://example.com/page)\n"
                "~~~markdown\n[Illustration](fake.md)\n~~~\n"
                "[Section](#workspace)\n"
            ),
        )
        result = self.cli("verify", "--json")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["checked"], 2)
        self.assertEqual(
            [(item["target"], item["status"]) for item in report["problems"]],
            [("missing.md", "missing"), ("../elsewhere.md", "outside")],
        )

    def test_missing_and_outside_guides_are_errors(self):
        outside = self.base / "guide.md"
        outside.write_text("# Outside", encoding="utf-8")
        for guide in ("missing.md", str(outside)):
            with self.subTest(guide=guide):
                result = self.cli("verify", "--guide", guide)
                self.assertEqual(result.returncode, 2)
                self.assertIn("Folder Compass", result.stderr)

    def test_directory_links_stay_in_inventory_and_outside_targets_fail(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "file.md").write_text("# Outside", encoding="utf-8")
        try:
            (self.root / "linked").symlink_to(outside, target_is_directory=True)
        except (NotImplementedError, OSError):
            self.skipTest("creating a directory symlink is unavailable")
        self.write("AGENTS.md", "[Linked file](linked/file.md)\n")
        scan = json.loads(self.cli("inventory", "--json").stdout)
        self.assertIn({"path": "linked", "type": "link"}, scan["entries"])
        self.assertNotIn("linked/file.md", {entry["path"] for entry in scan["entries"]})
        verify = self.cli("verify", "--json")
        self.assertEqual(verify.returncode, 1, verify.stderr)
        self.assertEqual(json.loads(verify.stdout)["problems"][0]["status"], "outside")

    def test_event_example_works_with_installed_checker(self):
        shutil.copytree(
            REPO / "examples" / "event-planning", self.root, dirs_exist_ok=True
        )
        result = self.cli("verify", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["checked"], 4)
        self.assertFalse((self.root / "outputs" / "venue-recommendation.md").exists())


if __name__ == "__main__":
    unittest.main()
