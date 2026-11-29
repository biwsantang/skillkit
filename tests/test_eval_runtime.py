"""Isolated plugin-reference packaging without network or model calls."""

import tempfile
import unittest
from pathlib import Path

from skillkit.evaluation.runner import copy_tree
from skillkit.evaluation.runtime import materialize_shared, verify_shared


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.plugin = self.root / "plugin"
        write(self.plugin / ".codex-plugin/plugin.json", "{}")
        self.skill = self.plugin / "skills/target"
        write(self.skill / "SKILL.md", "[guide](../../references/guide.md)")
        write(self.plugin / "references/guide.md", "[next](nested/next.md)")
        write(self.plugin / "references/nested/next.md", "# Shared\n")

    def install(self, host):
        dest = self.root / host / "skills/target"
        copy_tree(self.skill, dest, runtime_only=True)
        return dest

    def test_transitive_shared_references_and_hashes_for_both_hosts(self):
        for host in (".agents", ".claude"):
            dest = self.install(host)
            refs = materialize_shared(self.skill, dest)
            self.assertEqual(set(refs), {"references/guide.md", "references/nested/next.md"})
            self.assertEqual(
                (dest.parent.parent / "references/nested/next.md").read_text(), "# Shared\n"
            )
            self.assertTrue(
                all(
                    len(value["sha256"]) == 64 and value["mode"].startswith("0o")
                    for value in refs.values()
                )
            )
            self.assertTrue(verify_shared(dest, refs))
            installed_file = dest.parent.parent / "references/nested/next.md"
            installed_file.write_text("# Tampered\n")
            self.assertFalse(verify_shared(dest, refs))
            installed_file.write_text("# Shared\n")
            self.assertFalse((dest.parent / "other/SKILL.md").exists())
            write(self.plugin / "references/nested/next.md", "# Changed\n")
            # Existing materialization must not be silently overwritten.
            with self.assertRaisesRegex(ValueError, "conflicting"):
                materialize_shared(self.skill, dest)
            write(self.plugin / "references/nested/next.md", "# Shared\n")

    def test_escape_symlink_missing_and_peer_skill_are_rejected(self):
        for link in ("../../../outside.md", "../../references/missing.md", "../other/SKILL.md"):
            write(self.skill / "SKILL.md", f"[bad]({link})")
            with self.subTest(link=link), self.assertRaises(ValueError):
                materialize_shared(self.skill, self.install("run-" + str(len(link))))
        write(self.skill / "SKILL.md", "[bad](../../references/link.md)")
        (self.plugin / "references/link.md").symlink_to(self.plugin / "references/guide.md")
        with self.assertRaisesRegex(ValueError, "symlink"):
            materialize_shared(self.skill, self.install("symlink"))
        (self.plugin / "references/link-dir").symlink_to(
            self.plugin / "references", target_is_directory=True
        )
        write(self.skill / "SKILL.md", "[bad](../../references/link-dir/../guide.md)")
        with self.assertRaisesRegex(ValueError, "symlink"):
            materialize_shared(self.skill, self.install("symlink-parent"))

    def test_real_improve_skill_materializes_shared_guides(self):
        actual = Path(__file__).resolve().parents[1] / "plugins/skillkit/skills/improve-skill"
        dest = self.root / ".agents/skills/improve-skill"
        copy_tree(actual, dest, runtime_only=True)
        refs = materialize_shared(actual, dest)
        self.assertIn("skills/create-skill/references/maintain-skill.md", refs)
        self.assertFalse((dest.parent / "create-skill/SKILL.md").exists())

    def test_shared_script_preserves_executable_mode(self):
        script = write(self.plugin / "scripts/check.sh", "#!/bin/sh\n")
        script.chmod(0o755)
        write(self.skill / "SKILL.md", "[script](../../scripts/check.sh)")
        dest = self.install(".agents")
        refs = materialize_shared(self.skill, dest)
        self.assertEqual(refs["scripts/check.sh"]["mode"], "0o755")
        self.assertEqual((dest.parent.parent / "scripts/check.sh").stat().st_mode & 0o777, 0o755)

    def test_replacing_skill_directory_with_symlink_invalidates_evidence(self):
        dest = self.install(".agents")
        refs = materialize_shared(self.skill, dest)
        dest.parent.rename(dest.parent.with_name("moved-skills"))
        dest.parent.symlink_to(dest.parent.with_name("moved-skills"), target_is_directory=True)
        self.assertFalse(verify_shared(dest, refs))


if __name__ == "__main__":
    unittest.main()
