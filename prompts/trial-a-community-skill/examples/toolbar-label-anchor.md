---
title: Trial a community skill
arguments:
  request: "Our spacing skill misses toolbar labels that drift while the buttons line up. Look for a useful community technique and design a small trial against our existing skill. Keep it proposal-only."
---

Try **separate label and control anchors**. Inspect UIKit's existing guide
first. If it already compares those anchors, the trial should isolate the
remaining miss before proposing new instructions.

Use the same toolbar in three fixtures. The control aligns both anchors.
The first variant moves a label 4 CSS px while its button stays put. The
second moves the control while preserving the label start. Score whether
the reviewer names the correct anchor and leaves the control unflagged.
Run the current and candidate guidance on identical inputs.

A source recommendation is still open until the upstream instructions and
revision are available. These fixtures and comparisons are proposed.
