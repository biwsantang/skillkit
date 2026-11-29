"""Exercise the composite action shell without publishing or network access."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[2] / "actions" / "check" / "action.yml"


class ActionTest(unittest.TestCase):
    def run_action(self, version, fail_install=False):
        text = ACTION.read_text()
        script = text.split("      run: |\n", 1)[1]
        script = "\n".join(line[8:] for line in script.splitlines()) + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = root / "bin"
            binary.mkdir()
            fake = binary / "python3"
            fake.write_text("""#!/bin/bash
if [[ "$1" == -m && "$2" == venv ]]; then
  mkdir -p "$3/bin"
  cat > "$3/bin/python" <<'SH'
#!/bin/bash
printf '%s\\n' "$*" >> "$ACTION_TEST_LOG"
if [[ "$1" == -m && "$2" == pip && "${ACTION_TEST_FAIL_INSTALL:-}" == 1 ]]; then exit 1; fi
SH
  chmod +x "$3/bin/python"
fi
""")
            fake.chmod(0o755)
            log = root / "calls"
            env = {
                **os.environ,
                "PATH": str(binary) + os.pathsep + os.environ["PATH"],
                "RUNNER_TEMP": tmp,
                "MARKETPLACE_ROOT": tmp,
                "VALIDATION_POLICY_INPUT": "",
                "SKILLKIT_VERSION": version,
                "ACTION_TEST_LOG": str(log),
                "ACTION_TEST_FAIL_INSTALL": "1" if fail_install else "0",
            }
            result = subprocess.run(
                ["bash", "-e", "-o", "pipefail", "-c", script],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
            )
            return result.returncode, log.read_text() if log.exists() else "", result.stderr

    def test_installs_exact_version_and_invokes_engine(self):
        code, log, _ = self.run_action("0.5.0")
        self.assertEqual(code, 0)
        self.assertIn("-m pip install biwsantang-skillkit==0.5.0", log)
        self.assertIn("-m skillkit marketplace", log)

    def test_rejects_shell_injection_in_version(self):
        code, log, err = self.run_action("1.0.0;touch HACKED")
        self.assertEqual(code, 2)
        self.assertEqual(log, "")
        self.assertIn("Invalid skillkit version", err)

    def test_install_failure_does_not_run_validator(self):
        code, log, _ = self.run_action("0.5.0", fail_install=True)
        self.assertNotEqual(code, 0)
        self.assertIn("-m pip install", log)
        self.assertNotIn("-m skillkit marketplace", log)


if __name__ == "__main__":
    unittest.main()
