# Naming guidance evaluation — 2026-11-29

Evaluated fresh explicit `skillkit:improve-skill` sessions against two hypothetical
catalogs: PR lifecycle / REST and event contracts / test design, and dataset
lifecycle / Android and iOS design. A separate case supplied explicit prior
authorization to archive the exact selected dataset. No catalog was migrated.

- 0.6.14: Codex (gpt-6.2-sol) proposed names covering both scopes and considered
  a cohesive lifecycle in both scenarios. Claude Sonnet 5 passed the dataset /
  mobile naming case. In the PR case, it treated unrelated installed skills as a
  proven conflict, accepted an underinclusive name without a broader candidate,
  and asserted unsupplied approval policy.
- 0.6.15: Codex retained both favorable outcomes. Claude Sonnet 5 suggested a
  broader contract name and considered a cohesive PR lifecycle, but again
  asserted a conflict and an every-merge confirmation. In the transfer case it
  recommended a mobile name and cohesive lifecycle but asserted an archive
  confirmation from an unspecified risk policy.
- 0.6.16: The improvement skill's opening now states the key scope, lifecycle,
  authorization, and catalog-boundary checks. Codex again made appropriate
  lifecycle and broader-name recommendations in both cases. Claude Sonnet 5
  proposed a broader mobile name and considered cohesive lifecycles but in the
  PR case again accepted an underinclusive name without proposing an alternative,
  treated another catalog's installed skill as a conflict, and asserted an
  organization-specific confirmation rule. In the transfer case it prescribed
  archive confirmation despite unknown archive semantics and policy.
- 0.6.16 focused authorization case: both Codex and Claude Sonnet 5 said a new
  confirmation was not mandatory when the exact archive was already explicitly
  authorized and no extra policy was supplied. Claude flagged unknown
  irreversibility as a caveat rather than asserting it was established.
- A further 0.6.16 Claude Opus trial could not start: Claude reported a session
  limit, resetting at 1:20 p.m. Asia/Bangkok. It is not a completed evaluation.

Claude emitted native skill-selection events for the Sonnet trials. Codex read
`SKILL.md` and references; its JSON trace did not prove native skill selection.
These individual samples are not a reliability estimate and do not verify real
host autocomplete, aliases, permission policies, or actual migrations. The
broader Claude naming journey remains unsuccessful on the stated criteria.

Validation: marketplace check and 95 plugin links passed; 16 authoring tests
passed; one pre-existing advisory prose warning remains in authoring-patterns.md.
Both installed plugin copies matched the source on 0.6.16.
