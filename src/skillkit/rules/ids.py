"""Rule identifiers. Defined once so code, tests and reports agree on the strings."""

from __future__ import annotations

# Setup and inventory
POLICY = "policy"
PLUGIN_DIRECTORY = "plugin-directory"
TARGET = "target"
ROOT_SKILLS = "root-skills"
CATALOG_JSON = "catalog-json"
GIT_INVENTORY = "git-inventory"
DEPENDENCY = "dependency"

# Plugin manifests and catalogues
MANIFEST_JSON = "manifest-json"
MANIFEST_OBJECT = "manifest-object"
MANIFEST_NAME = "manifest-name"
MANIFEST_VERSION = "manifest-version"
MANIFEST_SKILLS = "manifest-skills"
MANIFEST_VERSION_PARITY = "manifest-version-parity"
MANIFEST_IDENTITY_DRIFT = "manifest-identity-drift"
CATALOG_ENTRY = "catalog-entry"
CATALOG_PATH = "catalog-path"
CATALOG_INVENTORY = "catalog-inventory"
CATALOG_IDENTITY_DRIFT = "catalog-identity-drift"
PLUGIN_SKILLS = "plugin-skills"
MANIFEST_SCHEMA = "manifest-schema"
CATALOG_SCHEMA = "catalog-schema"

# Skills
DUPLICATE_SKILL = "duplicate-skill"
SPEC = "spec"
SKILL_NAME = "skill-name"
ALLOWED_TOOLS = "allowed-tools"
SKILL_TAXONOMY = "skill-taxonomy"
SKILL_ACTION_NAME = "skill-action-name"
SKILL_NAMESPACE = "skill-namespace"
SIZE_READ = "size-read"
SIZE = "size"
BODY_LINES = "body-lines"
CODE_BLOCK_LINES = "code-block-lines"
BIDI_CONTROL = "bidi-control"
SOURCE_BOM = "source-bom"
SOURCE_NULL_BYTE = "source-null-byte"
MIXED_LINE_ENDINGS = "mixed-line-endings"
EXAMPLE_PYTHON_SYNTAX = "example-python-syntax"
EXAMPLE_JSON_SYNTAX = "example-json-syntax"
LIST_DEPTH = "list-depth"
DUPLICATE_PARAGRAPH = "duplicate-paragraph"
REFERENCE_DEPTH = "reference-depth"
CROSS_SKILL_DUPLICATE_BLOCK = "cross-skill-duplicate-block"
DUPLICATE_DESCRIPTION = "duplicate-description"
DUPLICATE_CODE_BLOCK = "duplicate-code-block"
PARAGRAPH_WORDS = "paragraph-words"
OUTPUT_CONTRACT = "output-contract"
PROMPT_COVERAGE = "prompt-coverage"
PROMPT_CATALOG = "prompt-catalog"

# Provenance
PROVENANCE_GUIDE = "provenance-guide"
PROVENANCE_VALUE = "provenance-value"
PROVENANCE_REVIEWED = "provenance-reviewed"
PROVENANCE_SECTION = "provenance-section"
PROVENANCE_ORIGINAL = "provenance-original"
PROVENANCE_SOURCES = "provenance-sources"
PROVENANCE_ADAPTATION = "provenance-adaptation"

# Maintainer material and runtime boundaries
MAINTAINER_HIDDEN = "maintainer-hidden"
MAINTAINER_LEGACY = "maintainer-legacy"
MAINTAINER_RUNTIME_LINK = "maintainer-runtime-link"
MAINTAINER_EVALS = "maintainer-evals"
MAINTAINER_GUIDE = "maintainer-guide"
MAINTAINER_HEADINGS = "maintainer-headings"
MAINTAINER_ORPHAN = "maintainer-orphan"
RUNTIME_BOUNDARY = "runtime-boundary"
RUNTIME_BOUNDARY_LEGACY = "runtime-boundary-legacy"

# Composition (advisory)
COMPOSITION_OVERLAP = "composition-overlap"
COMPOSITION_DRIFT = "composition-drift"
COMPOSITION_HANDOFF = "composition-handoff"
COMPOSITION_CONTRACT = "composition-contract"  # an error: the author declared the file
COMPOSITION_COVERAGE = "composition-coverage"  # advisory: a declared workflow has no eval cases
COMPOSITION_SCHEMA = "composition-schema"  # advisory: the file does not match its JSON Schema

# Rules backed by an external program: off unless a setting turns them on
MARKDOWNLINT = "markdownlint"
EXTERNAL_LINKS = "external-links"
EXTERNAL_LINKS_UNAVAILABLE = "external-links-unavailable"
AGNIX = "agnix"

# References and hooks
REFERENCE_SCAN_BOUNDARY = "reference-scan-boundary"
RETIRED_ID = "retired-id"
RETIRED_ROUTE = "retired-route"
HOOKS = "hooks"

# A finding with one of these ids means the check could not run to completion, so its
# counts are unknown rather than zero.
INCOMPLETE = frozenset({POLICY, PLUGIN_DIRECTORY, TARGET, CATALOG_JSON, DEPENDENCY, GIT_INVENTORY})
