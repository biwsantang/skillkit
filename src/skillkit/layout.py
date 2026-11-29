"""Where a skill's maintainer material lives: the inline and the separate layout (ADR 0014).

Inline is today's layout. The material sits inside the thing it describes, so a plugin install
copies it too:

    plugins/<p>/maintainer/MAINTAINER.md, composition.json, evals/composition.json
    plugins/<p>/skills/<s>/maintainer/MAINTAINER.md, contract.md, evals/, evidence/, tests/

Separate keeps one top-level folder per purpose, mirrored by `<plugin>/<skill>`, and nothing
outside `plugins/` ships:

    docs/<p>/index.md                  docs/<p>/<s>.md
    specs/<p>/composition.json         specs/<p>/<s>.md
    evals/<p>/composition.json         evals/<p>/<s>/  (cases.json, suite.json, fixtures/)
    results/<p>/<s>/                   tests/<p>/<s>/

The five folder names are policy settings (`docs-folder` and so on), because `docs/` may
collide with a repository's own documentation. A folder setting may be a nested relative path,
for example `docs/skills`.

`locate` maps a runtime path to both sets of places. Findings keep reporting the runtime path
whatever the layout, so inline disables, `overrides` and baselines keep working.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

LAYOUTS = ("inline", "separate", "auto")
KINDS = ("docs", "specs", "evals", "results", "tests")
FOLDER_SETTINGS = {kind: f"{kind}-folder" for kind in KINDS}
DEFAULT_FOLDERS = {kind: kind for kind in KINDS}
NAME = re.compile(r"[A-Za-z0-9_-]+")


@dataclass(frozen=True)
class Places:
    """The locations of one plugin's or skill's maintainer material, relative to the root.

    A skill has all five. A plugin has a `doc` (its index), a `spec` (the composition file), the
    `evals` file of composition cases and no results or tests. `None` means there is no such place.
    """

    doc: str | None = None
    spec: str | None = None
    evals: str | None = None
    results: str | None = None
    tests: str | None = None

    def paths(self) -> list[str]:
        return [
            path for path in (self.doc, self.spec, self.evals, self.results, self.tests) if path
        ]


@dataclass(frozen=True)
class Location:
    """A runtime path mapped to the maintainer places of both layouts."""

    plugin: str
    skill: str | None
    inline: Places
    separate: Places

    def places(self, layout: str) -> Places:
        return self.separate if layout == "separate" else self.inline


def folders(cfg: dict[str, Any] | None = None) -> dict[str, str]:
    """The folder of each kind: the policy's settings over the defaults, without a trailing slash."""
    cfg = cfg or {}
    return {kind: str(cfg.get(FOLDER_SETTINGS[kind]) or kind).strip("/") for kind in KINDS}


def conflicts(found: dict[str, str]) -> str | None:
    """Why the folder names cannot work together, or None. Two kinds may not share or nest folders."""
    for index, first in enumerate(KINDS):
        for second in KINDS[index + 1 :]:
            a, b = found[first], found[second]
            if a == b or a.startswith(b + "/") or b.startswith(a + "/"):
                return f"{FOLDER_SETTINGS[first]} ({a}) and {FOLDER_SETTINGS[second]} ({b}) must be separate folders that do not contain each other"
    return None


def parse(path: str, directory: str = "plugins") -> tuple[str, str | None] | None:
    """The (plugin, skill) a runtime path belongs to; skill is None for a plugin-level path.

    Accepts `plugins/<p>`, `plugins/<p>/skills/<s>` and anything below them, such as
    `plugins/<p>/skills/<s>/SKILL.md`. Returns None for a path outside any plugin.
    """
    parts = Path(path).as_posix().strip("/").split("/")
    if len(parts) < 2 or parts[0] != directory or not NAME.fullmatch(parts[1]):
        return None
    if len(parts) >= 4 and parts[2] == "skills" and NAME.fullmatch(parts[3]):
        return parts[1], parts[3]
    return parts[1], None


def inline_places(plugin: str, skill: str | None, directory: str = "plugins") -> Places:
    """Today's places: a `maintainer/` folder inside the plugin or the skill."""
    if skill is None:
        base = f"{directory}/{plugin}/maintainer"
        return Places(
            f"{base}/MAINTAINER.md", f"{base}/composition.json", f"{base}/evals/composition.json"
        )
    base = f"{directory}/{plugin}/skills/{skill}/maintainer"
    return Places(
        f"{base}/MAINTAINER.md",
        f"{base}/contract.md",
        f"{base}/evals",
        f"{base}/evidence",
        f"{base}/tests",
    )


def separate_places(plugin: str, skill: str | None, found: dict[str, str] | None = None) -> Places:
    """The places in the separate layout, under the configured folder names."""
    f = found or DEFAULT_FOLDERS
    if skill is None:
        return Places(
            f"{f['docs']}/{plugin}/index.md",
            f"{f['specs']}/{plugin}/composition.json",
            f"{f['evals']}/{plugin}/composition.json",
        )
    return Places(
        f"{f['docs']}/{plugin}/{skill}.md",
        f"{f['specs']}/{plugin}/{skill}.md",
        f"{f['evals']}/{plugin}/{skill}",
        f"{f['results']}/{plugin}/{skill}",
        f"{f['tests']}/{plugin}/{skill}",
    )


def locate(
    path: str, found: dict[str, str] | None = None, directory: str = "plugins"
) -> Location | None:
    """Map a runtime path to the maintainer places of both layouts, or None outside a plugin."""
    parsed = parse(path, directory)
    if parsed is None:
        return None
    plugin, skill = parsed
    return Location(
        plugin,
        skill,
        inline_places(plugin, skill, directory),
        separate_places(plugin, skill, found),
    )


def detect(root: str | Path, cfg: dict[str, Any] | None = None, directory: str = "plugins") -> str:
    """Resolve the `layout` setting to `inline` or `separate`.

    `inline` and `separate` are taken as written. `auto` detects recognizable maintainer
    artifacts for a known plugin, rather than an unrelated plugin-named directory.
    """
    setting = (cfg or {}).get("layout", "auto")
    if setting in ("inline", "separate"):
        return str(setting)
    root = Path(root)
    found = folders(cfg)
    for plugin in (root / directory).glob("*"):
        if not plugin.is_dir():
            continue
        places = separate_places(plugin.name, None, found)
        if any((root / path).is_file() for path in places.paths()):
            return "separate"
        for skill in (plugin / "skills").glob("*"):
            if not (skill / "SKILL.md").is_file():
                continue
            places = separate_places(plugin.name, skill.name, found)
            if any((root / path).exists() for path in places.paths()):
                return "separate"
    return "inline"
