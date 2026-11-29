"""Properties for untrusted paths, metadata, and evaluation evidence."""

import json
import unittest
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from skillkit import spec
from skillkit.evaluation.runner import safe_path
from skillkit.evaluation.trace_adapters import parse_trace


class BoundaryProperties(unittest.TestCase):
    @given(st.lists(st.sampled_from(["..", "name", "child"]), min_size=1, max_size=8))
    def test_accepted_paths_remain_inside_fixture(self, parts):
        root = Path("/tmp/skillkit-property-fixture").resolve()
        try:
            path = safe_path(root, "/".join(parts))
        except ValueError:
            return
        self.assertTrue(path.is_relative_to(root))
        self.assertNotEqual(path, root)

    @given(
        st.text(alphabet=st.characters(whitelist_categories=("Ll", "Nd")), min_size=1, max_size=30)
    )
    def test_simple_metadata_round_trips(self, value):
        metadata, body = spec.parse_frontmatter(f"---\nname: {value}\n---\nBody")
        self.assertEqual(metadata["name"], value)
        self.assertEqual(body, "Body")

    @given(st.text().filter(lambda value: value != "expected"))
    def test_codex_output_mismatch_never_proves_read(self, output):
        records = [
            {
                "type": "item.completed",
                "item": {
                    "type": "command_execution",
                    "exit_code": 0,
                    "command": "/bin/cat /skill/SKILL.md",
                    "aggregated_output": output,
                },
            },
            {"type": "turn.completed"},
        ]
        trace = "\n".join(json.dumps(record) for record in records)
        result = parse_trace(trace, "codex", "skill", "/skill/SKILL.md", "expected")
        self.assertIsNone(result["read_observed"])
        self.assertIsNone(result["selected"])
