"""The CLI dispatches only bundled authoring tools and preserves target roots."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class AuthoringCliTest(unittest.TestCase):
    def test_scaffold_dry_run_uses_explicit_root_and_preserves_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "README.md").write_text("# Test\n")
            (root / "plugins/example/skills").mkdir(parents=True)
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "skillkit",
                    "--root",
                    str(root),
                    "author",
                    "scaffold",
                    "skill",
                    "example",
                    "review-note",
                    "--description",
                    "Review a note.",
                    "--type",
                    "workflow",
                    "--support",
                    "knowledge",
                    "--dry-run",
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("domain-guide.md", result.stdout)
            self.assertFalse((root / "plugins/example/skills/review-note").exists())

    def test_unknown_utility_is_rejected(self):
        result = subprocess.run(
            [sys.executable, "-m", "skillkit", "author", "execute-anything"],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("invalid choice", result.stderr)


if __name__ == "__main__":
    unittest.main()
