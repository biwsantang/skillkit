# Authoring and evaluation journey — 2026-12-01

The current uncommitted Skillkit source was exercised in two trusted Codex CLI
fixture runs using requested model `gpt-6.1-terra`. The UI case compared the
revised UIKit spacing skill to its previous version; the task requested a
spacing review without naming the known grid or action differences. Both
mechanical file-existence checks passed and both responses described those
differences. Neither trace establishes a viewer call, native skill selection,
or actual model identity. The report correctly marks the comparison
INCONCLUSIVE. No claim of visual inspection or improvement follows from the
written responses. The fixture is synthetic and the candidate did not change it.

The non-UI authoring case used the existing `adapt-skill` shell-limited-host
fixture with candidate and no-skill baseline. Both mechanical checks passed;
selection, baseline absence, and observed model identity remain unestablished,
so comparison is INCONCLUSIVE. Outputs proposed adapted skills but no real UI
host or production action was exercised. No reliability or security conclusion
follows from a single case.

The new Markdown renderer was run against both result directories; it shows
mechanical results, selection, comparison reasons, and links to outputs and
traces, with artifact quality, visual review, and security unreviewed. Run
artifacts are local temporary data at `/tmp/skillkit-verify-spacing-results-20261201`
and `/tmp/skillkit-nonui-results-20261201`; these paths are not durable release
artifacts and may disappear. The earlier spacing pilot and its rendered before
and after captures are retained in the personal repository's
`authoring/results/uikit/spacing-pilot-2026-12-01/`.

A wheel built from this uncommitted checkout was run with `uvx` from a separate
synthetic consumer directory. `skillkit inventory --format json` listed its
sample skill and correctly reported installation status as unknown. This does
not test a hosted action, installed plugin, external network workflows, or a
published release. Wheel and plugin are separate distribution surfaces.

## Explicit image-input retry

A first run using the new image-input option was INVALID: Codex consumed the
prompt as an image argument. The command now inserts an argument separator and
the first failed result remains at `/tmp/skillkit-verify-spacing-images-20261201`.
A fresh run at `/tmp/skillkit-verify-spacing-images-fixed-20261201` passed both
`before.png` and `after.png` as explicit initial Codex image inputs to candidate
and previous-skill sessions. Both produced reviews identifying the grid and action
offsets from the normal prompt. Mechanical checks passed, but selection and
observed model identity remain UNKNOWN; the comparison is INCONCLUSIVE. A single
run does not prove reliable discovery, causation, or complete design quality.
The report records the image paths as submitted inputs, not proof of correct
interpretation. Image attachments for the Claude runner are explicitly unsupported.

## Creator journey

An existing create-skill case was first run with its original synthetic fixture.
The candidate declined to create the skill because the fixture had no real
plugin manifest, Git checkout, or checklist; its file-existence check failed.
The no-skill baseline produced the requested file. That fixture does not prove
that the candidate failed a well-formed creator task. The original run is at
`/tmp/skillkit-creator-results-20261201`.

A revised disposable fixture included a real scaffolded plugin, a release
checklist, and explicit permission to initialize local fixture Git state. Both
candidate and no-skill sessions created read-only release-checklist skills, and
both mechanical file checks passed. The candidate directly authored the skill;
its trace did not show use of the new scaffold. Skill selection, baseline absence,
and observed model identity remain UNKNOWN, so the comparison is INCONCLUSIVE.
The run and generated review are at `/tmp/skillkit-creator-proper-results-20261201`.
The candidate created temporary Git state outside the fixture, which confirms
the documented limitation that a disposable directory is not isolation.

## Composition pilot

The personal-skills chat revised UIKit's composition guidance and tested the
same Northstar dashboard with a normal request, a muted notice, and an approved
asymmetry. Both previous and revised skills identified the competing notice;
the revised response led with that finding, but both suggested further optional
compaction in the muted case. The pilot does not show a clear improvement in
handling intentional asymmetry. The fresh sessions explicitly read their assigned
skill instructions; native discovery and reliable causal improvement remain
unverified. Its source and results are retained under the personal repository's
`authoring/results/uikit/composition-pilot/`.

## Bundled CLI authoring utilities

A local wheel built from the uncommitted source was installed by `uvx` in a
separate synthetic consumer and ran `skillkit author scaffold ... --dry-run`.
It found the bundled scaffold and linked helper and proposed the expected
files without creating the skill. This does not establish public release or
installed plugin compatibility. The plugin's scripts remain independently usable.
