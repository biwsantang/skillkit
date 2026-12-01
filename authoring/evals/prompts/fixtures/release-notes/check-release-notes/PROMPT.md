---
name: check-release-notes
license: Apache-2.0
description: Review existing release notes before tagging and report any missing instructions customers need to upgrade.
arguments:
  - name: base-tag
    description: Tag for the previous release.
  - name: target-ref
    description: Local Git ref for the proposed release.
  - name: notes-path
    description: Path to the existing release notes to review.
skills:
  - releasekit:review-release-notes
---

Review `{{notes-path}}` against the changes from `{{base-tag}}` to `{{target-ref}}` before I tag the release. Tell me where the notes leave customers without instructions for a removed setting or a required manual migration. For each gap, give me the evidence, who is affected, and wording I can add to the notes.

Use `releasekit:review-release-notes` when available to verify the release range and compare required customer actions with the notes. If the skill is unavailable, say so and use the available read-only local Git and file evidence if the client permits. Keep the notes and repository unchanged and leave approval, tagging, and publication to me.

If a ref or notes file is missing, mark the review incomplete and name the missing input. Use the requested range and local evidence only. If you complete the comparison and find no missing migration instructions, say so for that range.
