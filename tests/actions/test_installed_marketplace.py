"""Exercise the action's marketplace entry point from a built distribution."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class InstalledMarketplaceTest(unittest.TestCase):
    def test_installed_wheel_uses_project_policy_and_portable_override(self):
        with tempfile.TemporaryDirectory() as temporary:
            scratch = Path(temporary)
            dist = scratch / "dist"
            subprocess.run(
                ["uv", "build", "--wheel", "--out-dir", str(dist), str(ROOT)],
                check=True,
                capture_output=True,
            )
            venv = scratch / "venv"
            subprocess.run(["uv", "venv", str(venv)], check=True, capture_output=True)
            python = venv / "bin/python"
            wheel = next(dist.glob("*.whl"))
            subprocess.run(
                ["uv", "pip", "install", "--python", str(python), str(wheel)],
                check=True,
                capture_output=True,
            )
            root = scratch / "marketplace"
            root.mkdir()
            for directory in (
                "plugins/skillkit",
                "authoring",
                "prompts",
                ".claude-plugin",
                ".agents/plugins",
            ):
                source = ROOT / directory
                if source.is_dir():
                    shutil.copytree(source, root / directory, dirs_exist_ok=True)
            shutil.copy2(ROOT / ".skillkit.json", root / ".skillkit.json")
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            subprocess.run(["git", "-C", str(root), "add", "-A"], check=True)
            env = {
                **os.environ,
                "MARKETPLACE_ROOT": str(root),
                "MARKETPLACE_REPORT": str(scratch / "report.json"),
                "MARKETPLACE_SARIF": str(scratch / "report.sarif"),
                "GITHUB_OUTPUT": str(scratch / "outputs"),
            }
            for key in (
                "MARKETPLACE_VALIDATION_POLICY",
                "MARKETPLACE_PORTABLE_DEFAULTS",
                "MARKETPLACE_TARGET",
                "MARKETPLACE_COMMENT_TOKEN",
                "PYTHONPATH",
            ):
                env.pop(key, None)
            cmd = [str(python), "-m", "skillkit", "marketplace"]
            discovered = subprocess.run(cmd, cwd=scratch, env=env, capture_output=True, text=True)
            self.assertEqual(discovered.returncode, 0, discovered.stdout + discovered.stderr)
            report = json.loads((scratch / "report.json").read_text())
            self.assertEqual(report["checks"][0]["status"], "PASS")
            self.assertEqual(json.loads((scratch / "report.sarif").read_text())["version"], "2.1.0")
            self.assertIn("passed=", (scratch / "outputs").read_text())
            portable = subprocess.run(
                cmd,
                cwd=scratch,
                env={**env, "MARKETPLACE_PORTABLE_DEFAULTS": "true"},
                capture_output=True,
                text=True,
            )
            self.assertEqual(portable.returncode, 1, portable.stdout + portable.stderr)
            self.assertIn("runtime-boundary", portable.stdout)
            explicit = subprocess.run(
                cmd,
                cwd=scratch,
                env={
                    **env,
                    "MARKETPLACE_PORTABLE_DEFAULTS": "true",
                    "MARKETPLACE_VALIDATION_POLICY": str(root / ".skillkit.json"),
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(explicit.returncode, 0, explicit.stdout + explicit.stderr)

            # The release is unpublished: replace only the shell's install step,
            # then run the real composite-action shell against the installed wheel.
            binary = scratch / "bin"
            binary.mkdir()
            bootstrap = binary / "python3"
            bootstrap.write_text("""#!/bin/bash
if [[ "$1" == -m && "$2" == venv ]]; then
  mkdir -p "$3/bin"
  cat > "$3/bin/python" <<'SH'
#!/bin/bash
if [[ "$1" == -m && "$2" == pip ]]; then exit 0; fi
exec "$ACTION_INSTALLED_PYTHON" "$@"
SH
  chmod +x "$3/bin/python"
fi
""")
            bootstrap.chmod(0o755)
            action = (ROOT / "actions/check/action.yml").read_text()
            shell = action.split("      run: |\n", 1)[1]
            shell = "\n".join(line[8:] for line in shell.splitlines()) + "\n"
            action_env = {
                **env,
                "PATH": str(binary) + os.pathsep + os.environ["PATH"],
                "ACTION_INSTALLED_PYTHON": str(python),
                "RUNNER_TEMP": str(scratch),
                "SKILLKIT_VERSION": "0.6.0",
                "VALIDATION_POLICY_INPUT": "",
            }
            execution = subprocess.run(
                ["bash", "-e", "-o", "pipefail", "-c", shell],
                cwd=scratch,
                env=action_env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(execution.returncode, 0, execution.stdout + execution.stderr)
            self.assertIn("Passed:", execution.stdout)


if __name__ == "__main__":
    unittest.main()
