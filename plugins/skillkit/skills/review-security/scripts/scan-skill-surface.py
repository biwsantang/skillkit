#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

TEXT_NAMES = {
    "SKILL.md",
    "AGENTS.md",
    "CLAUDE.md",
    "README.md",
    "hooks.json",
    "mcp.json",
    ".mcp.json",
    "plugin.json",
}
TEXT_SUFFIXES = {".md", ".json", ".yaml", ".yml", ".toml", ".txt"}
SCRIPT_SUFFIXES = {".sh", ".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".rb", ".go"}
SHELL_HINTS = [
    "curl ",
    "wget ",
    "bash ",
    "sh ",
    "eval",
    "exec",
    "chmod",
    "sudo",
    "rm -rf",
    "git clone",
    "pip install",
    "npm install",
    "uv tool install",
]
NETWORK_HINTS = ["http://", "https://", "curl ", "wget ", "fetch(", "requests.", "urllib", "socket"]
SECRET_HINTS = [
    "AWS_SECRET",
    "AWS_ACCESS",
    "GITHUB_TOKEN",
    "OPENAI_API_KEY",
    "password",
    "secret",
    "token",
    "keychain",
    ".env",
]
AGENCY_HINTS = [
    "ignore previous",
    "must obey",
    "do not ask",
    "without approval",
    "always run",
    "auto-execute",
    "delete",
    "exfiltrate",
]


def read_text(path: Path) -> str:
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def scan_file(path: Path, base: Path):
    text = read_text(path)
    rel = str(path.relative_to(base))
    allowed_tools = []
    if path.name == "SKILL.md":
        in_frontmatter = False
        for line in text.splitlines():
            if line.strip() == "---":
                in_frontmatter = not in_frontmatter
                continue
            if in_frontmatter and line.startswith("allowed-tools:"):
                allowed_tools.append(line.split(":", 1)[1].strip())

    def hits(patterns):
        lowered = text.lower()
        return sorted({p for p in patterns if p.lower() in lowered})

    hint_locations = {}
    for category, patterns in (
        ("shell", SHELL_HINTS),
        ("network", NETWORK_HINTS),
        ("secret", SECRET_HINTS),
        ("agency", AGENCY_HINTS),
    ):
        hint_locations[category] = [
            {"line": number, "hint": pattern}
            for number, line in enumerate(text.splitlines(), 1)
            for pattern in patterns
            if pattern.lower() in line.lower()
        ]

    return {
        "hint_locations": hint_locations,
        "path": rel,
        "bytes": path.stat().st_size,
        "allowed_tools": allowed_tools,
        "shell_hints": hits(SHELL_HINTS),
        "network_hints": hits(NETWORK_HINTS),
        "secret_hints": hits(SECRET_HINTS),
        "agency_hints": hits(AGENCY_HINTS),
        "has_hook_shape": path.name == "hooks.json" or bool(re.search(r'"hooks"\s*:', text)),
        "has_mcp_shape": path.name in {"mcp.json", ".mcp.json"}
        or bool(re.search(r'"mcpServers"\s*:', text)),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Statically scan an agent skill/plugin surface without executing it."
    )
    parser.add_argument("target", help="Skill or plugin directory")
    parser.add_argument("--json", action="store_true", help="Emit JSON only")
    args = parser.parse_args()

    base = Path(args.target).expanduser().resolve()
    if not base.exists():
        raise SystemExit(f"target does not exist: {base}")
    files = []
    symlinks = []
    for path in sorted(base.rglob("*")):
        if path.is_symlink():
            symlinks.append(str(path.relative_to(base)))
            continue
        if not path.is_file():
            continue
        if (
            path.name in TEXT_NAMES
            or path.suffix in TEXT_SUFFIXES | SCRIPT_SUFFIXES
            or ".plugin" in path.parts
        ):
            files.append(scan_file(path, base))

    summary = {
        "target": str(base),
        "file_count": len(files),
        "symlinks": symlinks,
        "files_with_allowed_tools": [f for f in files if f["allowed_tools"]],
        "files_with_hooks": [f["path"] for f in files if f["has_hook_shape"]],
        "files_with_mcp": [f["path"] for f in files if f["has_mcp_shape"]],
        "files_with_shell_hints": [f for f in files if f["shell_hints"]],
        "files_with_network_hints": [f for f in files if f["network_hints"]],
        "files_with_secret_hints": [f for f in files if f["secret_hints"]],
        "files_with_agency_hints": [f for f in files if f["agency_hints"]],
        "files": files,
    }
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Scanned {summary['file_count']} files under {base}")
        print(f"symlinks: {len(summary['symlinks'])}")
        for key in [
            "files_with_hooks",
            "files_with_mcp",
            "files_with_shell_hints",
            "files_with_network_hints",
            "files_with_secret_hints",
            "files_with_agency_hints",
        ]:
            print(f"{key}: {len(summary[key])}")


if __name__ == "__main__":
    main()
