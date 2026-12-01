---
name: review-release-notes
description: "Use when asked to review existing release notes against a base tag and target ref for missing upgrade instructions. Requests solely to approve a release or create a tag are outside scope."
license: "Apache-2.0"
---

# Review Release Notes

Compare the release diff with the existing notes and report customer-facing upgrade instructions that are missing or incorrect. Use read-only local Git and file inspection. Leave the notes and repository state untouched. Approval, tagging, and publication belong to the release process.

## Gather evidence

1. Use the operator's base tag, target ref, and existing release-notes path. Get any missing input before drawing a conclusion. Resolve the base under `refs/tags/`, resolve the target ref, and verify that both resolve locally to commits and that the notes are readable. Disable lazy fetching in partial clones. If any required evidence is unavailable, mark the review **Incomplete**, name the missing item and what would unblock the review, and identify any partial findings as such.
2. Compare the resolved base commit directly with the resolved target commit using Git diff with external diff and text conversion disabled. Use the changed paths to guide inspection, then read the relevant patch and surrounding code or configuration to verify what an upgrading customer must do. Check for compatibility aliases or fallbacks before calling a renamed setting a required migration. Read the supplied notes even if their current contents are outside the target commit.
3. Cross-check each removed setting and each required manual migration step against the notes. A setting renamed without a fallback requires upgrade instructions. For example, if the target accepts `CACHE_DIR` in place of `CACHE_PATH` with no fallback, the notes must tell existing users to replace `CACHE_PATH` with `CACHE_DIR` before upgrading. A generic caching summary leaves that action undocumented. Ignore purely internal changes, such as a parser rename with no customer action.

## Report the review

State the range, notes path, and whether the review is complete. For each gap, cite the diff location and the relevant notes line or section where available, explain who is affected and what they need to do, and suggest wording when the evidence supports it. If complete evidence reveals no migration gaps, say so for the reviewed range. If any necessary evidence is missing, report an incomplete review even when partial inspection reveals no gaps.
