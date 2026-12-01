"""Load, compose and validate marketplace policy files.

A policy is data-only JSON. It may declare ``extends`` to inherit from the
built-in ``default`` preset or from another policy file (a path relative to the
extending file). Scalars from the extending file replace inherited values;
arrays are merged as an ordered union. ``$schema`` is accepted for editors.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from . import layout

Policy = dict[str, Any]


class PolicyError(ValueError):
    """A policy file is unreadable, invalid or cannot be resolved."""


PRESETS = {
    "default": "default.json",
    "recommended": "default.json",
    "minimal": "minimal.json",
    "strict": "strict.json",
}
MAX_DEPTH = 5
POLICY_FILE = ".skillkit.json"

FLAGS = {
    "require-maintainer-guides",
    "enforce-action-names",
    "validate-python-hooks",
    "composition-checks",
    "require-prompt-coverage",
    "allow-plugin-references",
}
NAME_ARRAYS = {
    "skill-name-exceptions",
    "skill-action-prefixes",
    "skill-action-suffixes",
    "retired-skill-ids",
    "retired-skill-routes",
}
PATH_ARRAYS = {"reference-scan-paths", "legacy-external-reference-skills", "extra-validators"}
ARRAYS = NAME_ARRAYS | PATH_ARRAYS
STRINGS = {"plugin-namespace-prefix"}
LIMITS = {
    "max-body-lines",
    "max-code-block-lines",
    "max-list-depth",
    "max-reference-depth",
    "duplicate-block-min-words",
    "max-paragraph-words",
}
CHOICES = {"layout": layout.LAYOUTS, "duplicate-scope": ("plugin", "marketplace")}
FOLDERS = set(layout.FOLDER_SETTINGS.values())
META = {"$schema", "extends"}
SEVERITY_KEYS = {"rules", "overrides"}
KEYS = FLAGS | ARRAYS | STRINGS | LIMITS | SEVERITY_KEYS | set(CHOICES) | FOLDERS


def preset_path(name: str) -> Path:
    """Return the file for a built-in preset, in the action or an installed package."""
    candidate = Path(__file__).resolve().parent / "data" / "presets" / PRESETS[name]
    if candidate.is_file():
        return candidate
    raise PolicyError(f"Built-in policy preset is missing: {name}")


def _relative(value: Any, key: str) -> None:
    if (
        not isinstance(value, str)
        or not value
        or "\n" in value
        or "\r" in value
        or value.startswith(("/", "-"))
        or ".." in value.split("/")
    ):
        raise PolicyError(f"{key} must contain repository-relative paths")


def discover(root: str | Path) -> Path | None:
    """Find the single project configuration."""
    current = Path(root) / POLICY_FILE
    return current if current.is_file() else None


def read_project(path: str | Path) -> Policy:
    """Read the single project configuration and validate its top-level shape."""
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError) as exc:
        raise PolicyError(f"Cannot read marketplace validation policy {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise PolicyError("Marketplace validation policy must be an object")
    identity = {
        "repository-name",
        "developer-name",
        "repository-url",
        "license",
        "keywords",
        "brand-color",
        "logo",
    }
    unknown = set(data) - identity - {"$schema", "lint", "prose"}
    if unknown:
        raise PolicyError("Unknown Skillkit project setting: " + ", ".join(sorted(unknown)))
    if not isinstance(data.get("lint", {}), dict):
        raise PolicyError("Skillkit lint configuration must be an object")
    if not isinstance(data.get("prose", {}), dict):
        raise PolicyError("Skillkit prose configuration must be an object")
    return data


def _read(path: str | Path) -> Policy:
    if Path(path).name == POLICY_FILE:
        return read_project(path).get("lint", {"extends": "default"})
    try:
        data = json.loads(Path(path).read_text())
    except (OSError, ValueError) as exc:
        raise PolicyError(f"Cannot read marketplace validation policy {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise PolicyError("Marketplace validation policy must be an object")
    return data


def _check(policy: Policy) -> None:
    for key, value in policy.items():
        if key in META:
            continue
        if key in FLAGS:
            if not isinstance(value, bool):
                raise PolicyError(f"{key} must be boolean")
        elif key in ARRAYS:
            if not isinstance(value, list) or any(
                not isinstance(item, str) or not item or "\n" in item or "\r" in item
                for item in value
            ):
                raise PolicyError(f"{key} must contain nonempty single-line strings")
            for item in value:
                if key in PATH_ARRAYS:
                    _relative(item, key)
                elif not re.fullmatch(r"[a-z0-9][a-z0-9-]*(?::[a-z0-9][a-z0-9-]*)?", item):
                    raise PolicyError(f"Invalid name in {key}")
        elif key == "rules":
            if not isinstance(value, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in value.items()
            ):
                raise PolicyError("rules must map rule ids to severities")
        elif key == "overrides":
            if not isinstance(value, list) or not all(isinstance(entry, dict) for entry in value):
                raise PolicyError("overrides must be a list of objects")
        elif key in CHOICES:
            if value not in CHOICES[key]:
                raise PolicyError(f"{key} must be one of: {', '.join(CHOICES[key])}")
        elif key in FOLDERS:
            _relative(value, key)
            if any(part in ("", ".") for part in value.split("/")):
                raise PolicyError(f"{key} must be a normalized relative folder")
        elif key in STRINGS:
            if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9-]*", value):
                raise PolicyError("Invalid plugin namespace prefix")
        elif key in LIMITS:
            if type(value) is not int or value < 1:
                raise PolicyError(f"{key} must be a positive integer")
        else:
            raise PolicyError(f"Unknown marketplace validation setting: {key}")


def _parents(policy: Policy, path: Path) -> list[Path]:
    value = policy.get("extends", [])
    names = [value] if isinstance(value, str) else value
    if not isinstance(names, list) or any(not isinstance(n, str) or not n for n in names):
        raise PolicyError("extends must be a preset name, a relative path, or a list of them")
    resolved = []
    for name in names:
        if name in PRESETS:
            resolved.append(preset_path(name))
        else:
            _relative(name, "extends")
            resolved.append((Path(path).resolve().parent / name).resolve())
    return resolved


def _merge(base: Policy, over: Policy) -> Policy:
    merged = dict(base)
    for key, value in over.items():
        if key in ARRAYS:
            merged[key] = list(dict.fromkeys([*merged.get(key, []), *value]))
        elif key == "rules":
            merged[key] = {**merged.get(key, {}), **value}
        elif key == "overrides":
            merged[key] = [*merged.get(key, []), *value]
        else:
            merged[key] = value
    return merged


def _load(path: str | Path, seen: tuple[Path, ...]) -> Policy:
    path = Path(path).resolve()
    if path in seen:
        raise PolicyError(f"Policy extends cycle at {path.name}")
    if len(seen) >= MAX_DEPTH:
        raise PolicyError(f"Policy extends nesting exceeds {MAX_DEPTH} levels")
    policy = _read(path)
    _check(policy)
    merged: dict[str, Any] = {}
    for parent in _parents(policy, path):
        merged = _merge(merged, _load(parent, (*seen, path)))
    return _merge(merged, {k: v for k, v in policy.items() if k not in META})


def _sources(
    path: Path, seen: tuple[Path, ...], label: str
) -> tuple[dict[str, list[tuple[str, str]]], list[str]]:
    """Each `rules` key's history and the source of each merged `overrides` entry, in merge order."""
    policy = _read(path)
    rules: dict[str, list[tuple[str, str]]] = {}
    overrides: list[str] = []
    declared = policy.get("extends", [])
    for written, parent in zip(
        [declared] if isinstance(declared, str) else declared, _parents(policy, path), strict=True
    ):
        name = f"preset {written}" if written in PRESETS else f"extends {written}"
        inherited_rules, inherited_overrides = _sources(parent, (*seen, path), name)
        for key, history in inherited_rules.items():
            rules.setdefault(key, []).extend(history)
        overrides += inherited_overrides
    for key, value in policy.get("rules", {}).items():
        rules.setdefault(key, []).append((label, value))
    overrides += [label] * len(policy.get("overrides", []))
    return rules, overrides


def sources(path: str | Path) -> tuple[dict[str, list[tuple[str, str]]], list[str]]:
    """Where each setting of a resolved policy came from, for `skill-quality explain`.

    Returns, for each `rules` key, the settings that named it as (source, severity) pairs in
    merge order (the last one is what the resolved policy holds), and a source per entry of the
    merged `overrides` list. A source is `policy` for the file itself, `preset <name>` for a
    built-in preset and `extends <file>` for a policy it inherits from. Call `load` first: it
    validates the files.
    """
    return _sources(Path(path).resolve(), (), "policy")


def load(path: str | Path) -> Policy:
    """Return the fully resolved policy, raising PolicyError with a clear reason."""
    resolved = _load(path, ())
    problem = layout.conflicts(layout.folders(resolved))
    if problem:
        raise PolicyError(problem)
    return resolved


def validate(path: str | Path) -> None:
    """Validate a policy file and everything it extends."""
    load(path)
