#!/usr/bin/env bash
set -euo pipefail
requirements="$(mktemp)"
trap 'rm -f "$requirements"' EXIT
uv export --locked --no-dev --no-emit-project --format requirements-txt -o "$requirements" >/dev/null
uv run --locked pip-audit -r "$requirements"
npm audit --prefix actions/release/tooling --omit=dev
npm audit --prefix actions/release/publisher --omit=dev
