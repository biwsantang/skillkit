---
title: Cache setting rename in v2.0.0
arguments:
  base-tag: v1.9.0
  target-ref: refs/heads/release/v2.0.0
  notes-path: RELEASE_NOTES.md
---

`RELEASE_NOTES.md` is missing a required upgrade instruction for `v1.9.0` → `refs/heads/release/v2.0.0`.

The release diff renames `CACHE_PATH` to `CACHE_DIR` without a fallback. Users who set `CACHE_PATH` need to update their configuration before upgrading. The notes only say “improved caching,” so those users have no instruction to change their setting.

Suggested wording for the upgrade section:

> Before upgrading to v2.0.0, replace `CACHE_PATH` with `CACHE_DIR` in your configuration. v2.0.0 no longer reads `CACHE_PATH`.
