"""JSON Schema checks for plugin manifests, marketplace catalogues and composition files.

These are ordinary rules (`manifest-schema`, `catalog-schema`, `composition-schema`). They check
the shape of a file against a schema in `schemas/`, using the small validator in `schema.py`. The
older hand-written rules stay and keep their behavior. To avoid reporting one mistake twice, the
manifest and composition schema rules only look at a file that passed the older checks, so they
add the type and shape problems those checks never looked at. They default to `warn`, so a
repository that passed before still passes.
"""

from __future__ import annotations

from typing import Any

from .. import schema
from . import ids
from .context import Context

MAX_REPORTED = 20
MANIFESTS = {"codex": "codex-plugin.schema.json", "claude": "claude-plugin.schema.json"}
CATALOGS = {"Codex": "codex-marketplace.schema.json", "Claude": "claude-marketplace.schema.json"}
COMPOSITION = "composition.schema.json"


def _report(ctx: Context, rule: str, path: str, data: Any, schema_name: str) -> None:
    """Validate `data` and report each violation under `rule`, up to a limit per file."""
    try:
        violations = schema.validate(data, schema.load(schema_name))
    except schema.SchemaError as exc:
        ctx.findings.fail(ids.DEPENDENCY, schema_name, str(exc))
        return
    for violation in violations[:MAX_REPORTED]:
        ctx.findings.warn(rule, path, str(violation))
    if len(violations) > MAX_REPORTED:
        ctx.findings.warn(
            rule, path, f"and {len(violations) - MAX_REPORTED} more schema violations"
        )


def check_manifest(ctx: Context, kind: str, path: str, data: Any) -> None:
    """Check a plugin manifest that the older manifest rules accepted."""
    _report(ctx, ids.MANIFEST_SCHEMA, path, data, MANIFESTS[kind])


def check_catalog(ctx: Context, label: str, path: str, data: Any) -> None:
    """Check a marketplace catalogue (`Codex` or `Claude`) that was read as JSON."""
    _report(ctx, ids.CATALOG_SCHEMA, path, data, CATALOGS[label])


def check_composition(ctx: Context, path: str, data: Any) -> None:
    """Check a composition file that the older composition rule accepted."""
    _report(ctx, ids.COMPOSITION_SCHEMA, path, data, COMPOSITION)
