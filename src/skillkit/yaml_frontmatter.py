"""Safe YAML loader for frontmatter with unique string keys."""

from typing import Any

import yaml  # type: ignore[import-untyped]


class UniqueKeyLoader(yaml.SafeLoader):
    def construct_mapping(self, node: Any, deep: bool = False) -> dict[Any, Any]:
        result: dict[Any, Any] = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in result:
                raise ValueError(f"invalid or duplicate frontmatter key: {key!r}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result
