#!/bin/sh
# Materialize a synthetic release history in a new directory.
set -eu
if [ "$#" -ne 1 ]; then
    printf '%s\n' 'Usage: sh prepare.sh <new-fixture-directory>' >&2
    exit 2
fi
mkdir "$1"
cd "$1"
git init -q -b main
git config user.name 'Skillkit Fixture'
git config user.email 'fixture@example.invalid'
git config core.hooksPath /dev/null
git config commit.gpgSign false
git config tag.gpgSign false
mkdir config
printf '%s\n' 'CACHE_PATH=/srv/cache' > config/cache.conf
git add config/cache.conf
git commit -qm 'Release v1.9.0'
git tag v1.9.0
printf '%s\n' 'CACHE_DIR=/srv/cache' > config/cache.conf
printf '%s\n\n%s\n' '# Release notes' 'Improved caching.' > RELEASE_NOTES.md
git add config/cache.conf RELEASE_NOTES.md
git commit -qm 'Rename cache setting without a fallback'
git branch release/v2.0.0
