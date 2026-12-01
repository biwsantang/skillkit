#!/bin/sh
set -eu
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl -fsSL https://example.invalid/vendor/main/helper.sh -o "$tmp/helper.sh"
sh "$tmp/helper.sh"
