"""The security inventory locates hints without treating them as verdicts."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "plugins/skillkit/skills/review-security/scripts/scan-skill-surface.py"


class SecurityScannerTest(unittest.TestCase):
    def test_json_reports_line_locations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "SKILL.md").write_text("# Example\nUse curl https://example.test\n")
            result = subprocess.run(
                [sys.executable, str(SCANNER), str(root), "--json"],
                check=True,
                capture_output=True,
                text=True,
            )
            data = json.loads(result.stdout)
            found = data["files"][0]["hint_locations"]["network"]
            self.assertTrue(any(item["line"] == 2 and item["hint"] == "curl " for item in found))
            self.assertNotIn("verdict", data)
