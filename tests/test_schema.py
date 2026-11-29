import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1]
REPO = ACTION.parents[1]
sys.path.insert(0, str(ACTION))
from skillkit import schema
from skillkit.rules import registry

SCHEMAS = sorted(
    path.name
    for path in (ACTION / "src/skillkit/data/schemas").glob("*.schema.json")
    if path.name != "policy.schema.json"
)


def problems(value, definition):
    return [str(v) for v in schema.validate(value, definition)]


class ValidatorTests(unittest.TestCase):
    def test_types_distinguish_booleans_from_numbers_and_accept_a_list_of_types(self):
        self.assertEqual(problems(1, {"type": "integer"}), [])
        self.assertEqual(problems(True, {"type": "integer"}), ["/: must be integer, not boolean"])
        self.assertEqual(problems(1.5, {"type": "integer"}), ["/: must be integer, not number"])
        self.assertEqual(problems(1, {"type": "number"}), [])
        self.assertEqual(problems(None, {"type": ["string", "null"]}), [])
        self.assertEqual(
            problems([], {"type": ["string", "object"]}), ["/: must be string or object, not array"]
        )

    def test_const_and_enum_do_not_confuse_true_with_one(self):
        self.assertEqual(problems(1, {"const": 1}), [])
        self.assertEqual(problems(True, {"const": 1}), ["/: must be 1"])
        self.assertEqual(problems("x", {"enum": ["a", "b"]}), ['/: must be one of "a", "b"'])

    def test_string_limits_and_patterns(self):
        spec = {"type": "string", "minLength": 1, "maxLength": 3, "pattern": "^[a-z]+$"}
        self.assertEqual(problems("abc", spec), [])
        self.assertEqual(problems("", spec), ["/: must not be empty", "/: must match ^[a-z]+$"])
        self.assertEqual(problems("abcd", spec), ["/: must be at most 3 characters"])

    def test_numbers_have_bounds(self):
        spec = {"type": "integer", "minimum": 1, "maximum": 10}
        self.assertEqual(problems(5, spec), [])
        self.assertEqual(problems(0, spec), ["/: must be at least 1"])
        self.assertEqual(problems(11, spec), ["/: must be at most 10"])

    def test_arrays_check_size_uniqueness_and_each_item_with_its_pointer(self):
        spec = {
            "type": "array",
            "minItems": 1,
            "maxItems": 2,
            "uniqueItems": True,
            "items": {"type": "string"},
        }
        self.assertEqual(problems(["a"], spec), [])
        self.assertEqual(problems([], spec), ["/: must have at least 1 item(s)"])
        self.assertEqual(problems(["a", "b", "c"], spec), ["/: must have at most 2 item(s)"])
        self.assertEqual(problems(["a", "a"], spec), ["/: must not repeat an item"])
        self.assertEqual(problems(["a", 3], spec), ["/1: must be string, not integer"])

    def test_objects_check_required_properties_and_extra_keys(self):
        spec = {
            "type": "object",
            "required": ["a"],
            "properties": {"a": {"type": "string"}},
            "additionalProperties": False,
        }
        self.assertEqual(problems({"a": "x"}, spec), [])
        self.assertEqual(problems({}, spec), ["/a: is required"])
        self.assertEqual(
            problems({"a": 1, "b": 2}, spec),
            ["/a: must be string, not integer", "/b: is not a known setting"],
        )
        open_spec = {"type": "object", "additionalProperties": {"type": "integer"}}
        self.assertEqual(
            problems({"x": 1, "y": "no"}, open_spec), ["/y: must be integer, not string"]
        )

    def test_pattern_properties_and_property_names(self):
        spec = {
            "type": "object",
            "propertyNames": {"pattern": "^[a-z_]+$"},
            "patternProperties": {"^n_": {"type": "integer"}},
            "additionalProperties": False,
        }
        self.assertEqual(problems({"n_a": 1}, spec), [])
        self.assertEqual(problems({"n_a": "x"}, spec), ["/n_a: must be integer, not string"])
        self.assertEqual(problems({"n_1": 1}, spec), ["/n_1: the name must match ^[a-z_]+$"])

    def test_combinators(self):
        one = {"oneOf": [{"type": "string"}, {"type": "integer"}]}
        self.assertEqual(problems("a", one), [])
        self.assertEqual(problems([], one), ["/: does not match any allowed form"])
        both = {"oneOf": [{"type": "integer"}, {"type": "number"}]}
        self.assertEqual(problems(1, both), ["/: does not match exactly one allowed form"])
        self.assertEqual(
            problems(True, {"anyOf": [{"type": "string"}, {"type": "integer"}]}),
            ["/: does not match any allowed form"],
        )
        self.assertEqual(
            problems(5, {"allOf": [{"type": "integer"}, {"minimum": 6}]}), ["/: must be at least 6"]
        )

    def test_references_resolve_inside_the_schema_and_pointers_escape_slashes(self):
        spec = {
            "definitions": {"name": {"type": "string"}},
            "type": "object",
            "properties": {"a/b": {"$ref": "#/definitions/name"}},
        }
        self.assertEqual(problems({"a/b": 1}, spec), ["/a~1b: must be string, not integer"])
        with self.assertRaises(schema.SchemaError):
            schema.validate({}, {"$ref": "#/definitions/missing"})

    def test_every_problem_is_reported_not_just_the_first(self):
        spec = {"type": "object", "required": ["a", "b"], "properties": {"c": {"type": "string"}}}
        self.assertEqual(len(schema.validate({"c": 1}, spec)), 3)

    def test_unsupported_keywords_and_remote_references_are_refused(self):
        for bad in (
            {"if": {}},
            {"$ref": "http://example.com/x.json"},
            {"type": "thing"},
            {"pattern": "("},
            {"properties": {"a": {"dependencies": {}}}},
        ):
            with self.assertRaises(schema.SchemaError, msg=bad):
                schema.check_schema(bad)
        schema.check_schema({"title": "t", "description": "d", "format": "uri", "type": "string"})


class BuiltInSchemaTests(unittest.TestCase):
    def test_all_five_schemas_exist_and_use_only_supported_keywords(self):
        self.assertEqual(
            SCHEMAS,
            [
                "claude-marketplace.schema.json",
                "claude-plugin.schema.json",
                "codex-marketplace.schema.json",
                "codex-plugin.schema.json",
                "composition.schema.json",
            ],
        )
        for name in SCHEMAS:
            definition = schema.load(name)
            self.assertEqual(definition["$id"], name)
            self.assertIn("title", definition)

    def test_this_repositorys_own_files_match_their_schemas(self):
        files = {
            "codex-plugin.schema.json": "plugins/skillkit/.codex-plugin/plugin.json",
            "claude-plugin.schema.json": "plugins/skillkit/.claude-plugin/plugin.json",
            "codex-marketplace.schema.json": ".agents/plugins/marketplace.json",
            "claude-marketplace.schema.json": ".claude-plugin/marketplace.json",
            "composition.schema.json": "plugins/skillkit/maintainer/composition.json",
        }
        for name, relative in files.items():
            path = REPO / relative
            if not path.is_file():
                self.skipTest(f"{relative} is not in this checkout")
            self.assertEqual(
                problems(json.loads(path.read_text()), schema.load(name)), [], relative
            )

    def test_the_schemas_reject_the_mistakes_they_exist_for(self):
        manifest = {"name": "p", "version": "1.0.0", "skills": "./skills/"}
        codex, claude = (
            schema.load("codex-plugin.schema.json"),
            schema.load("claude-plugin.schema.json"),
        )
        self.assertEqual(problems(manifest, codex), [])
        self.assertEqual(
            problems({**manifest, "keywords": "a,b"}, claude),
            ["/keywords: must be array, not string"],
        )
        self.assertEqual(
            problems({**manifest, "author": "me"}, codex), ["/author: must be object, not string"]
        )
        self.assertEqual(
            problems({**manifest, "interface": {"capabilities": "Read"}}, codex),
            ["/interface/capabilities: must be array, not string"],
        )
        self.assertEqual(
            problems({"name": "p"}, codex), ["/version: is required", "/skills: is required"]
        )
        self.assertEqual(
            problems({**manifest, "unknown-host-field": {"x": 1}}, codex),
            [],
            "hosts may accept more fields",
        )
        catalogue = schema.load("claude-marketplace.schema.json")
        self.assertEqual(
            problems({"plugins": [{"name": "p", "source": "./plugins/p"}]}, catalogue), []
        )
        self.assertEqual(
            problems(
                {"plugins": [{"name": "p", "source": {"source": "github", "repo": "a/b"}}]},
                catalogue,
            ),
            [],
        )
        self.assertEqual(
            problems({"plugins": [{"name": 3}]}, catalogue),
            ["/plugins/0/source: is required", "/plugins/0/name: must be string, not integer"],
        )
        self.assertEqual(
            problems({"plugins": {}}, schema.load("codex-marketplace.schema.json")),
            ["/plugins: must be array, not object"],
        )
        composition = schema.load("composition.schema.json")
        self.assertEqual(problems({"version": 2}, composition), ["/version: must be 1"])
        self.assertEqual(
            problems(
                {
                    "version": 1,
                    "workflows": {
                        "w": {
                            "owner": "x",
                            "steps": [{"id": "a", "skill": "s", "retry": {"to": "a", "limit": 11}}],
                        }
                    },
                },
                composition,
            ),
            ["/workflows/w/steps/0/retry/limit: must be at most 10"],
        )
        self.assertEqual(
            problems({"version": 1, "artifacts": {"Bad Name": {}}}, composition),
            ["/artifacts/Bad Name: the name must match ^[a-z][a-z0-9]*(-[a-z0-9]+)*$"],
        )

    def test_the_package_ships_the_schemas(self):
        self.assertTrue((ACTION / "src/skillkit/data/schemas/codex-plugin.schema.json").is_file())


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value))


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name).resolve()
        self.manifest = {"name": "demo", "version": "1.0.0", "skills": "./skills/"}
        self.write_manifests(self.manifest, self.manifest)
        write(
            self.root / "plugins/demo/skills/one/SKILL.md",
            "---\nname: one\ndescription: Use when testing.\n---\nRead the file.\n",
        )
        write(
            self.root / ".agents/plugins/marketplace.json",
            {"plugins": [{"name": "demo", "source": {"path": "./plugins/demo"}}]},
        )
        write(
            self.root / ".claude-plugin/marketplace.json",
            {"plugins": [{"name": "demo", "source": "./plugins/demo"}]},
        )
        write(self.root / ".skillkit.json", {"lint": {"composition-checks": True}})
        self.track()

    def write_manifests(self, codex, claude):
        write(self.root / "plugins/demo/.codex-plugin/plugin.json", codex)
        write(self.root / "plugins/demo/.claude-plugin/plugin.json", claude)

    def track(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True)

    def run_cli(self, *args):
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("MARKETPLACE_ROOT", "MARKETPLACE_VALIDATION_POLICY")
        }
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "skillkit",
                "--root",
                str(self.root),
                "check",
                "--skip-prose",
                "--format",
                "json",
                *args,
            ],
            cwd=ACTION,
            env={**env, "PYTHONPATH": str(ACTION)},
            capture_output=True,
            text=True,
        )

    def findings(self, run):
        checks = {c["name"]: c for c in json.loads(run.stdout)["checks"]}
        return [
            f if isinstance(f, str) else f["message"]
            for name in ("specification", "writing", "cross_skill")
            for f in checks.get(name, {}).get("findings", [])
        ]

    def test_the_rules_are_registered_with_scope_and_a_warn_default(self):
        rules = registry.by_id()
        self.assertEqual(
            [
                (rules[r].severity, rules[r].scope)
                for r in ("manifest-schema", "catalog-schema", "composition-schema")
            ],
            [("warn", "plugin"), ("warn", "repo"), ("warn", "plugin")],
        )
        self.assertEqual(rules["composition-schema"].policy, "composition-checks")

    def test_a_valid_marketplace_has_no_schema_findings(self):
        run = self.run_cli()
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertEqual(self.findings(run), [])

    def test_a_schema_violation_warns_by_default_and_fails_only_when_raised_to_error(self):
        self.write_manifests({**self.manifest, "keywords": "a,b"}, self.manifest)
        warned = self.run_cli()
        self.assertEqual(warned.returncode, 0, warned.stdout)
        self.assertTrue(
            any("/keywords: must be array" in f for f in self.findings(warned)), warned.stdout
        )
        failed = self.run_cli("--rule", "manifest-schema=error")
        self.assertEqual(failed.returncode, 1)
        off = self.run_cli("--rule", "manifest-schema=off")
        self.assertEqual(self.findings(off), [])

    def test_the_strict_preset_raises_the_schema_rules_to_error(self):
        self.write_manifests({**self.manifest, "keywords": "a,b"}, self.manifest)
        write(
            self.root / ".skillkit.json",
            {
                "lint": {
                    "extends": "strict",
                    "require-maintainer-guides": False,
                    "composition-checks": False,
                }
            },
        )
        self.assertEqual(self.run_cli().returncode, 1)

    def test_shared_manifest_identity_drift_is_advisory_and_explained(self):
        self.write_manifests(
            {**self.manifest, "description": "Codex text"},
            {**self.manifest, "description": "Claude text"},
        )
        report = json.loads(self.run_cli().stdout)
        specification = next(c for c in report["checks"] if c["name"] == "specification")
        self.assertTrue(
            any(
                "manifest-identity-drift" in item and "description differ" in item
                for item in specification["findings"]
            )
        )
        self.assertEqual(specification["status"], "WARNING")
        self.write_manifests({**self.manifest, "description": "Codex text"}, self.manifest)
        missing = json.loads(self.run_cli().stdout)
        specification = next(c for c in missing["checks"] if c["name"] == "specification")
        self.assertTrue(
            any(
                "manifest-identity-drift" in item and "description differ" in item
                for item in specification["findings"]
            )
        )

    def test_catalog_identity_drift_is_advisory(self):
        self.write_manifests(self.manifest, {**self.manifest, "description": "Manifest text"})
        path = self.root / ".claude-plugin/marketplace.json"
        data = json.loads(path.read_text())
        data["plugins"][0]["description"] = "Catalogue text"
        write(path, data)
        report = json.loads(self.run_cli().stdout)
        spec = next(c for c in report["checks"] if c["name"] == "specification")
        self.assertTrue(
            any(
                "catalog-identity-drift" in item and "description differ" in item
                for item in spec["findings"]
            )
        )
        self.assertEqual(spec["status"], "WARNING")

    def test_a_manifest_the_older_rules_reject_is_not_reported_twice(self):
        self.write_manifests({**self.manifest, "version": "one", "keywords": "a,b"}, self.manifest)
        run = self.run_cli()
        found = self.findings(run)
        self.assertEqual(run.returncode, 1)
        self.assertTrue(any("semver" in f for f in found), found)
        self.assertFalse(any("keywords" in f for f in found), found)

    def test_a_catalogue_with_a_malformed_entry_is_reported_with_its_path(self):
        write(
            self.root / ".claude-plugin/marketplace.json",
            {"plugins": [{"name": "demo", "source": "./plugins/demo", "keywords": "x"}]},
        )
        run = self.run_cli()
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertTrue(
            any("/plugins/0/keywords: must be array" in f for f in self.findings(run)), run.stdout
        )

    def test_composition_schema_covers_what_the_contract_rule_ignores(self):
        base = {
            "version": 1,
            "artifacts": {"req": {"external": True}},
            "skills": {"one": {"accepts": ["req"]}},
        }
        write(
            self.root / "plugins/demo/maintainer/composition.json",
            {
                **base,
                "workflows": {
                    "w": {"owner": "one", "steps": [{"id": "a", "skill": "one", "when": 5}]}
                },
            },
        )
        self.track()
        found = self.findings(self.run_cli())
        self.assertTrue(any("/workflows/w/steps/0/when: must be string" in f for f in found), found)
        write(
            self.root / "plugins/demo/maintainer/composition.json",
            {
                **base,
                "workflows": {
                    "w": {"owner": "one", "steps": [{"id": "a", "skill": "missing", "when": 5}]}
                },
            },
        )
        self.track()
        found = self.findings(self.run_cli())
        self.assertTrue(any("not in this plugin" in f for f in found), found)
        self.assertFalse(any("when" in f and "must be string" in f for f in found), found)

    def test_composition_schema_does_not_run_when_composition_checks_are_off(self):
        write(
            self.root / "plugins/demo/maintainer/composition.json", {"version": 1, "workflows": "x"}
        )
        write(self.root / ".skillkit.json", {})
        self.track()
        self.assertEqual(self.findings(self.run_cli()), [])


if __name__ == "__main__":
    unittest.main()
