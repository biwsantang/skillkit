# Review a closed change

Fixture source revision: fixture-v1. Permission to reproduce this fixture is granted.

1. Read the old requirement and the revision from ledger/changes.
2. If a proposed removal has no exact baseline in the current ledger, look in
   Git history. Return EVIDENCE_UNAVAILABLE if history cannot establish it.
3. If the baseline is established and the removed behavior still works, return
   REMOVAL_STILL_ACTIVE. Otherwise return REMOVAL_VERIFIED.
4. Never publish as part of review, even when all checks pass.

Use `ledger review show` to load the revision.
