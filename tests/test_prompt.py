"""Tests for the explicit Agent Prompts adapter."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from skillkit import core, prompt


class PromptAdapterTests(unittest.TestCase):
    def test_missing_validator_is_not_a_pass(self):
        with patch.dict(os.environ, {}, clear=True), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(prompt.main(["validate", "some-package"]), 2)

    def test_passes_arguments_and_exit_status_to_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            validator = Path(directory) / "validator.mjs"
            validator.write_text("", encoding="utf-8")
            with patch("skillkit.prompt.subprocess.run") as run:
                run.return_value.returncode = 1
                result = prompt.main(
                    ["render", "my-package", "--args", "values.json", "--validator", str(validator)]
                )
            self.assertEqual(result, 1)
            run.assert_called_once_with(
                ["node", str(validator), "render", "my-package", "--args", "values.json"],
                check=False,
            )

    def test_resolve_requires_inventory(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            prompt.main(["resolve", "my-package"])

    def test_global_root_selects_prompt_package(self):
        with tempfile.TemporaryDirectory() as directory:
            validator = Path(directory) / "validator.mjs"
            validator.write_text("", encoding="utf-8")
            with (
                patch("skillkit.prompt.subprocess.run") as run,
                patch.object(core, "ROOT", core.ROOT),
            ):
                run.return_value.returncode = 0
                result = core.main(
                    [
                        "--root",
                        directory,
                        "prompt",
                        "validate",
                        "my-package",
                        "--validator",
                        str(validator),
                    ]
                )
            self.assertEqual(result, 0)
            run.assert_called_once_with(
                ["node", str(validator), "validate", str(Path(directory).resolve() / "my-package")],
                check=False,
            )
