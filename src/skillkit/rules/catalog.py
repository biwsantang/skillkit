"""Plugin manifests and the Codex and Claude marketplace catalogues."""

from __future__ import annotations

import json
import os
import re
from typing import Any

from . import ids, schemas
from .context import Abort, Context

SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$")
CATALOGS = (
    ("Codex", "MARKETPLACE_CODEX_CATALOG", ".agents/plugins/marketplace.json"),
    ("Claude", "MARKETPLACE_CLAUDE_CATALOG", ".claude-plugin/marketplace.json"),
)

EntryList = list[dict[str, Any]]


def load_catalogs(ctx: Context) -> list[EntryList]:
    """Read both catalogues and return their plugin entries; abort if either is unreadable."""
    catalogs = [
        ctx.read_json(os.environ.get(variable, default), ids.CATALOG_JSON)
        for _, variable, default in CATALOGS
    ]
    if any(catalog is None for catalog in catalogs):
        raise Abort
    for (label, variable, default), catalog in zip(CATALOGS, catalogs, strict=True):
        schemas.check_catalog(ctx, label, os.environ.get(variable, default), catalog)
    return [_entries(catalog) for catalog in catalogs]


def _entries(catalog: Any) -> EntryList:
    plugins = catalog.get("plugins", []) if isinstance(catalog, dict) else []
    return (
        [entry for entry in plugins if isinstance(entry, dict)] if isinstance(plugins, list) else []
    )


def collect_plugin_names(ctx: Context, entry_lists: list[EntryList]) -> set[str]:
    """Names of tracked plugin folders plus catalogue entries; abort if git cannot list files."""
    inventory = ctx.run("git", "ls-files", "-z", "--", ctx.directory)
    if inventory.returncode:
        ctx.findings.fail(
            ids.GIT_INVENTORY, ctx.directory, inventory.stderr or "Cannot enumerate tracked plugins"
        )
        raise Abort
    tracked = inventory.stdout.split("\0")
    names = {path.split("/")[1] for path in tracked if len(path.split("/")) >= 3}
    names.update(
        entry["name"]
        for group in entry_lists
        for entry in group
        if isinstance(entry.get("name"), str) and entry["name"]
    )
    if ctx.target and ctx.target.split("/")[1] not in names:
        ctx.findings.fail(ids.TARGET, ctx.target, "Target plugin is not tracked or listed")
        raise Abort
    return names


def check_plugin(ctx: Context, name: str, entry_lists: list[EntryList]) -> None:
    """Check one plugin's manifests, catalogue entries and skills directory."""
    _check_manifests(ctx, name)
    _check_catalog_entries(ctx, name, entry_lists)
    if not (ctx.root / ctx.directory / name / "skills").is_dir():
        ctx.findings.fail(ids.PLUGIN_SKILLS, name, "Missing skills directory")


def _check_manifests(ctx: Context, name: str) -> None:
    versions: list[Any] = []
    manifests: list[dict[str, Any]] = []
    for kind in ("codex", "claude"):
        path = f"{ctx.directory}/{name}/.{kind}-plugin/plugin.json"
        data = ctx.read_json(path, ids.MANIFEST_JSON)
        if data is None:
            versions.append(None)
            continue
        if not isinstance(data, dict):
            ctx.findings.fail(ids.MANIFEST_OBJECT, path, "Manifest must be an object")
            versions.append(None)
            continue
        manifests.append(data)
        version = data.get("version", "")
        versions.append(version)
        accepted = True
        if data.get("name") != name:
            ctx.findings.fail(ids.MANIFEST_NAME, path, "Manifest name must match plugin folder")
            accepted = False
        if not isinstance(version, str) or not SEMVER.fullmatch(version):
            ctx.findings.fail(ids.MANIFEST_VERSION, path, "Version must be strict semver")
            accepted = False
        if data.get("skills") != "./skills/":
            ctx.findings.fail(ids.MANIFEST_SKILLS, path, "skills must be './skills/'")
            accepted = False
        if accepted:
            schemas.check_manifest(ctx, kind, path, data)
    if None not in versions and versions[0] != versions[1]:
        ctx.findings.fail(ids.MANIFEST_VERSION_PARITY, name, "Codex and Claude versions must match")
    if len(manifests) == 2:
        for field in ("description", "repository", "license"):
            left, right = manifests[0].get(field), manifests[1].get(field)
            if left != right and (isinstance(left, str) or isinstance(right, str)):
                ctx.findings.report(
                    ids.MANIFEST_IDENTITY_DRIFT,
                    f"{ctx.directory}/{name}",
                    f"Codex and Claude manifest {field} differ.",
                    "warn",
                )


def _entry_path(entry: dict[str, Any], label: str) -> Any:
    source = entry.get("source")
    if isinstance(source, dict):
        return source.get("path")
    return source if label == "Claude" else None


def _check_catalog_entries(ctx: Context, name: str, entry_lists: list[EntryList]) -> None:
    for (label, _, _), group in zip(CATALOGS, entry_lists, strict=True):
        matches = [entry for entry in group if entry.get("name") == name]
        if len(matches) != 1:
            ctx.findings.fail(ids.CATALOG_ENTRY, name, f"{label} requires one entry")
        if [_entry_path(entry, label) for entry in matches] != [f"./{ctx.directory}/{name}"]:
            ctx.findings.fail(ids.CATALOG_PATH, name, f"{label} source path mismatch")
        manifest = ctx.root / ctx.directory / name / f".{label.lower()}-plugin" / "plugin.json"
        if len(matches) == 1:
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, ValueError):
                continue  # The manifest check owns unreadable files.
            if isinstance(data, dict):
                for field in ("description", "repository", "license"):
                    left, right = matches[0].get(field), data.get(field)
                    if isinstance(left, str) and isinstance(right, str) and left != right:
                        ctx.findings.report(
                            ids.CATALOG_IDENTITY_DRIFT,
                            f"{ctx.directory}/{name}",
                            f"{label} catalogue and manifest {field} differ.",
                            "warn",
                        )


def check_catalog_inventory(ctx: Context, entry_lists: list[EntryList], names: set[str]) -> None:
    """Each catalogue must list exactly the plugins found on disk."""
    for (label, _, _), group in zip(CATALOGS, entry_lists, strict=True):
        actual = sorted(entry["name"] for entry in group if isinstance(entry.get("name"), str))
        if actual != sorted(names):
            ctx.findings.fail(ids.CATALOG_INVENTORY, label, "Marketplace plugin list mismatch")
