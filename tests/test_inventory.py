"""Inventory lists filesystem entries without implying installation."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from skillkit.inventory import collect


class InventoryTests(unittest.TestCase):
    def test_plugin_and_skill_scopes_and_invalid_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, content in [
                ("one", "---\nname: one\ndescription: Use when testing.\n---\nDo work.\n"),
                ("bad", "No frontmatter"),
            ]:
                folder = root / "plugins/kit/skills" / name
                folder.mkdir(parents=True)
                (folder / "SKILL.md").write_text(content)
            result = collect(root)
            self.assertEqual(result["installed"], "unknown")
            self.assertEqual([s["skill"] for s in result["skills"]], ["bad", "one"])
            self.assertTrue(result["skills"][0]["metadata_errors"])
            self.assertEqual(len(collect(root, target=root / "plugins/kit")["skills"]), 2)
            self.assertEqual(
                collect(root, target=root / "plugins/kit/skills/one")["skills"][0]["skill"], "one"
            )

    def test_rejects_escaping_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "plugins").mkdir()
            with self.assertRaises(ValueError):
                collect(root, target=root)


if __name__ == "__main__":
    unittest.main()
