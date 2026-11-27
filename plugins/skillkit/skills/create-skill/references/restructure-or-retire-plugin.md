# Restructure or Retire a Plugin

Use this guide to split, merge, rename, deprecate, or retire a plugin. This is
a package migration, not a directory move: users must retain a clear supported
route and child skills must not become orphaned.

## Plan the Migration

1. Identify the current plugin, every child skill, all manifests, marketplace
   entries, README rows, prompt-library routes, shared runtime surfaces, and
   consumers of explicit skill routes.
2. Name the successor package or state why the plugin is being retired without
   replacement. Map every child skill to a retained, moved, merged, or retired
   outcome.
3. Define compatibility behavior: old routes, installs, hooks, MCP setup,
   assets, and external permissions. Never silently repoint a high-risk action
   to a package with a broader permission boundary.
4. Update the old plugin's lifecycle and replacement route in its maintainer
   guide before removing the package.

## Execute Safely

Keep manifests and both marketplace catalogs consistent. Preserve or replace
user-facing documentation and prompt routes. Move each child skill with its
own runtime files and maintainer evidence; do not make a child `SKILL.md`
depend on a new plugin-root reference.

Evaluate direct migration prompts, old-route prompts, new-route prompts, and
an adjacent prompt that must not route to either package. For stateful,
hook-bearing, MCP, or external-write packages, include rollback/no-op safety
checks and a human review. Run `review-security` where the runtime boundary is
affected, then run the repository validators.
