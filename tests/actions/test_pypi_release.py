"""Exercise the release workflow's tag gate and safe dispatch default."""

import os
import subprocess
import sys
import unittest
from importlib.metadata import version
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


class ReleaseWorkflowTest(unittest.TestCase):
    def test_manual_dry_run_and_tag_gate(self):
        workflow = yaml.safe_load((ROOT / ".github/workflows/publish-pypi.yml").read_text())
        # PyYAML 1.1 resolves the key `on` as True.
        trigger = workflow.get("on", workflow.get(True))
        self.assertEqual(list(trigger), ["workflow_dispatch"])
        self.assertIs(trigger["workflow_dispatch"]["inputs"]["publish"]["default"], False)
        self.assertEqual(workflow["jobs"]["publish"]["if"], "inputs.publish")
        step = next(
            item
            for item in workflow["jobs"]["build"]["steps"]
            if item.get("name") == "Check release tag and version"
        )
        env = {
            **os.environ,
            "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
        }
        for ref, expected in (
            (f"refs/tags/v{version('biwsantang-skillkit')}", 0),
            ("refs/tags/v9.9.9", 1),
        ):
            result = subprocess.run(
                ["bash", "-e", "-c", step["run"]],
                cwd=ROOT,
                env={**env, "RELEASE_REF": ref},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
