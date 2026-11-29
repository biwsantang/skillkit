"""A small JSON Schema validator, standard library only.

It supports the part of draft-07 that the schemas in `schemas/` use, and refuses the rest, so a
schema cannot quietly ask for something the validator does not check:

    type  enum  const  required  properties  additionalProperties  patternProperties
    propertyNames  items  minItems  maxItems  uniqueItems  minLength  maxLength  pattern
    minimum  maximum  oneOf  anyOf  allOf  $ref (to `#/definitions/...`)

`$schema`, `$id`, `title`, `description`, `default`, `examples` and `definitions` are accepted and
ignored, and so is `format`, which is only a hint here. `validate` returns one `Violation` per
problem, each with a JSON pointer to the value that broke the schema. Nothing is fetched: a `$ref`
that is not a local pointer is an error.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

IGNORED = {
    "$schema",
    "$id",
    "title",
    "description",
    "default",
    "examples",
    "definitions",
    "format",
    "$comment",
}
SUPPORTED = {
    "type",
    "enum",
    "const",
    "required",
    "properties",
    "additionalProperties",
    "patternProperties",
    "propertyNames",
    "items",
    "minItems",
    "maxItems",
    "uniqueItems",
    "minLength",
    "maxLength",
    "pattern",
    "minimum",
    "maximum",
    "oneOf",
    "anyOf",
    "allOf",
    "$ref",
}
TYPES = {"object", "array", "string", "integer", "number", "boolean", "null"}


class SchemaError(ValueError):
    """The schema is not valid, uses an unsupported keyword, or cannot be read."""


@dataclass(frozen=True)
class Violation:
    """One place where a value breaks the schema."""

    pointer: str  # JSON pointer to the value, '' for the document itself
    message: str

    def __str__(self) -> str:
        return f"{self.pointer or '/'}: {self.message}"


def schema_path(name: str) -> Path:
    """The file for a built-in schema, in the action directory or an installed package."""
    candidate = Path(__file__).resolve().parent / "data" / "schemas" / name
    if candidate.is_file():
        return candidate
    raise SchemaError(f"Built-in schema is missing: {name}")


def load(name: str) -> dict[str, Any]:
    """Read and check a built-in schema."""
    try:
        schema = json.loads(schema_path(name).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SchemaError(f"Cannot read schema {name}: {exc}") from exc
    check_schema(schema)
    return schema  # type: ignore[no-any-return]


def check_schema(schema: Any, where: str = "#") -> None:
    """Raise SchemaError if the schema is malformed or uses a keyword this validator lacks."""
    if isinstance(schema, bool):
        return
    if not isinstance(schema, dict):
        raise SchemaError(f"{where}: a schema must be an object")
    for key in schema:
        if key not in SUPPORTED and key not in IGNORED:
            raise SchemaError(f'{where}: unsupported keyword "{key}"')
    for name, definition in schema.get("definitions", {}).items():
        check_schema(definition, f"{where}/definitions/{name}")
    declared = schema.get("type", [])
    if not set([declared] if isinstance(declared, str) else declared) <= TYPES:
        raise SchemaError(f"{where}: unknown type {declared}")
    for key in ("properties", "patternProperties"):
        for name, sub in schema.get(key, {}).items():
            check_schema(sub, f"{where}/{key}/{name}")
    for key in ("additionalProperties", "items", "propertyNames"):
        if key in schema:
            check_schema(schema[key], f"{where}/{key}")
    for key in ("oneOf", "anyOf", "allOf"):
        for position, sub in enumerate(schema.get(key, [])):
            check_schema(sub, f"{where}/{key}/{position}")
    for pattern in (
        [schema["pattern"]] if "pattern" in schema else list(schema.get("patternProperties", {}))
    ):
        try:
            re.compile(pattern)
        except re.error as exc:
            raise SchemaError(f"{where}: bad pattern {pattern!r}: {exc}") from exc
    if "$ref" in schema and not str(schema["$ref"]).startswith("#/definitions/"):
        raise SchemaError(f'{where}: only "#/definitions/..." references are supported')


def _kind(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    return "object"


def _is(value: Any, name: str) -> bool:
    kind = _kind(value)
    return kind == name or (name == "number" and kind == "integer")


def _pointer(base: str, part: str | int) -> str:
    return f"{base}/{str(part).replace('~', '~0').replace('/', '~1')}"


def validate(value: Any, schema: dict[str, Any]) -> list[Violation]:
    """Return every violation of `schema` by `value`; an empty list means it is valid."""
    return _check(value, schema, schema, "")


def _check(value: Any, schema: Any, root: dict[str, Any], pointer: str) -> list[Violation]:
    if schema is True or schema == {}:
        return []
    if schema is False:
        return [Violation(pointer, "is not allowed here")]
    if "$ref" in schema:
        name = schema["$ref"].removeprefix("#/definitions/")
        target = root.get("definitions", {}).get(name)
        if target is None:
            raise SchemaError(f"unresolved reference {schema['$ref']}")
        return _check(value, target, root, pointer)
    found: list[Violation] = []
    if "type" in schema:
        allowed = [schema["type"]] if isinstance(schema["type"], str) else list(schema["type"])
        if not any(_is(value, name) for name in allowed):
            return [Violation(pointer, f"must be {' or '.join(allowed)}, not {_kind(value)}")]
    if "const" in schema and (value != schema["const"] or _kind(value) != _kind(schema["const"])):
        found.append(Violation(pointer, f"must be {json.dumps(schema['const'])}"))
    if "enum" in schema and value not in schema["enum"]:
        found.append(
            Violation(
                pointer, "must be one of " + ", ".join(json.dumps(item) for item in schema["enum"])
            )
        )
    if isinstance(value, str):
        found += _string(value, schema, pointer)
    if _is(value, "number") and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            found.append(Violation(pointer, f"must be at least {schema['minimum']}"))
        if "maximum" in schema and value > schema["maximum"]:
            found.append(Violation(pointer, f"must be at most {schema['maximum']}"))
    if isinstance(value, list):
        found += _array(value, schema, root, pointer)
    if isinstance(value, dict):
        found += _object(value, schema, root, pointer)
    found += _combinators(value, schema, root, pointer)
    return found


def _string(value: str, schema: dict[str, Any], pointer: str) -> list[Violation]:
    found = []
    if "minLength" in schema and len(value) < schema["minLength"]:
        found.append(
            Violation(
                pointer,
                "must not be empty"
                if schema["minLength"] == 1
                else f"must be at least {schema['minLength']} characters",
            )
        )
    if "maxLength" in schema and len(value) > schema["maxLength"]:
        found.append(Violation(pointer, f"must be at most {schema['maxLength']} characters"))
    if "pattern" in schema and not re.search(schema["pattern"], value):
        found.append(Violation(pointer, f"must match {schema['pattern']}"))
    return found


def _array(
    value: list[Any], schema: dict[str, Any], root: dict[str, Any], pointer: str
) -> list[Violation]:
    found = []
    if "minItems" in schema and len(value) < schema["minItems"]:
        found.append(Violation(pointer, f"must have at least {schema['minItems']} item(s)"))
    if "maxItems" in schema and len(value) > schema["maxItems"]:
        found.append(Violation(pointer, f"must have at most {schema['maxItems']} item(s)"))
    if schema.get("uniqueItems") and len(
        {json.dumps(item, sort_keys=True) for item in value}
    ) != len(value):
        found.append(Violation(pointer, "must not repeat an item"))
    if "items" in schema:
        for position, item in enumerate(value):
            found += _check(item, schema["items"], root, _pointer(pointer, position))
    return found


def _object(
    value: dict[str, Any], schema: dict[str, Any], root: dict[str, Any], pointer: str
) -> list[Violation]:
    found = [
        Violation(_pointer(pointer, key), "is required")
        for key in schema.get("required", [])
        if key not in value
    ]
    properties = schema.get("properties", {})
    patterns = schema.get("patternProperties", {})
    for key, item in value.items():
        where = _pointer(pointer, key)
        if "propertyNames" in schema:
            found += [
                Violation(where, f"the name {violation.message}")
                for violation in _check(key, schema["propertyNames"], root, "")
            ]
        matched = False
        if key in properties:
            matched = True
            found += _check(item, properties[key], root, where)
        for pattern, sub in patterns.items():
            if re.search(pattern, key):
                matched = True
                found += _check(item, sub, root, where)
        if not matched and "additionalProperties" in schema:
            extra = schema["additionalProperties"]
            if extra is False:
                found.append(Violation(where, "is not a known setting"))
            elif extra is not True:
                found += _check(item, extra, root, where)
    return found


def _combinators(
    value: Any, schema: dict[str, Any], root: dict[str, Any], pointer: str
) -> list[Violation]:
    found = []
    for sub in schema.get("allOf", []):
        found += _check(value, sub, root, pointer)
    if "anyOf" in schema and not any(
        not _check(value, sub, root, pointer) for sub in schema["anyOf"]
    ):
        found.append(Violation(pointer, "does not match any allowed form"))
    if "oneOf" in schema:
        matching = sum(1 for sub in schema["oneOf"] if not _check(value, sub, root, pointer))
        if matching != 1:
            found.append(
                Violation(
                    pointer,
                    "does not match exactly one allowed form"
                    if matching
                    else "does not match any allowed form",
                )
            )
    return found
