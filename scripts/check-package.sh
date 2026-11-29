#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
uv build --out-dir "$tmp/dist" "$root"
uv venv "$tmp/venv"
uv pip install --python "$tmp/venv/bin/python" "$tmp"/dist/*.whl
"$tmp/venv/bin/python" - "$tmp"/dist/*.whl <<'PY'
import sys
from zipfile import ZipFile

with ZipFile(sys.argv[1]) as wheel:
    names = wheel.namelist()
    assert any(name.startswith("skillkit/data/") for name in names), "runtime data missing"
    assert not any(name.startswith(("authoring/", "tests/")) for name in names), "maintainer files shipped"
PY
uv venv "$tmp/sdist-venv"
uv pip install --python "$tmp/sdist-venv/bin/python" "$tmp"/dist/*.tar.gz
(cd "$tmp" && "$tmp/venv/bin/skillkit" --help >/dev/null && "$tmp/venv/bin/skillkit" inventory --help >/dev/null && "$tmp/sdist-venv/bin/skillkit" --help >/dev/null)
echo 'Wheel installed and CLI ran outside the checkout.'
