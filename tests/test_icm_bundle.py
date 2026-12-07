"""Exercise the bundled ICM utilities from the distributed skill."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

UPSTREAM = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "folder-compass"
    / "assets"
    / "icm-architect"
)


class IcmBundleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="compass-icm-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def write(self, relative, value):
        file = self.root / relative
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(value, encoding="utf-8")

    def run_tool(self, name, *args):
        return subprocess.run(
            [sys.executable, "-B", str(UPSTREAM / "scripts" / name), *map(str, args)],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )

    def test_advanced_templates_and_notices_are_available(self):
        for name in (
            "LICENSE",
            "SKILL.md",
            "references/forms.md",
            "references/core.md",
            "references/bundle-from-sources.md",
            "references/system-map.md",
            "assets/templates/stage-CONTEXT.md",
            "assets/templates/context-map-node.md",
        ):
            with self.subTest(name=name):
                self.assertTrue((UPSTREAM / name).is_file())

    def test_bundle_creates_valid_links_graph_and_index(self):
        self.write("AGENTS.md", "# Event workflow\n\n[Brief](notes/brief.md)\n")
        self.write("notes/brief.md", "# Workshop plan\n\n[Budget](budget.md)\n")
        self.write("notes/budget.md", "# Budget\n\nVenue cap is 400.\n")
        result = self.run_tool("index.py", "notes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "[Workshop plan](brief.md)", (self.root / "notes/_index.md").read_text()
        )

        result = self.run_tool("links.py", ".", "--graph", "map.jsonl")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((self.root / "map.jsonl").is_file())
        result = self.run_tool("viz.py", "map.jsonl", "-o", "workspace.html")
        self.assertEqual(result.returncode, 0, result.stderr)
        html = (self.root / "workspace.html").read_text(encoding="utf-8")
        self.assertIn("Workshop plan", html)
        self.assertIn("DOMPurify.sanitize", html)
        self.assertIn("bodyEl.replaceChildren", html)

    def test_link_and_quote_checkers_reject_a_missing_workspace(self):
        for name in ("links.py", "quotes.py"):
            with self.subTest(name=name):
                result = self.run_tool(name, "missing-workspace")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("workspace root is not a directory", result.stderr)

    def test_graph_rejects_paths_outside_declared_workspace(self):
        self.write("workspace/note.md", "# Note")
        self.write("outside.md", "# Outside workspace")
        self.write(
            "map.jsonl",
            '{"root":"workspace"}\n{"node":"../outside.md","title":"Outside","type":"","description":""}\n',
        )
        result = self.run_tool("viz.py", "map.jsonl", "-o", "workspace.html")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("outside its workspace", result.stderr)
        self.assertFalse((self.root / "workspace.html").exists())

    def test_quote_check_checks_original_source_and_rejects_altered_words(self):
        self.write(
            "sources/raw/interview.md", "Page 1\nThe community center opens at noon.\n"
        )
        self.write(
            "notes/venue.md",
            '# Venue\n\n## In their words\n- "The community center opens at noon." (interview page 1)\n',
        )
        result = self.run_tool("quotes.py", ".")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1 quotes checked", result.stdout)

        self.write(
            "notes/venue.md",
            '# Venue\n\n## In their words\n- "The community center opens at dusk." (interview page 1)\n',
        )
        result = self.run_tool("quotes.py", ".")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
