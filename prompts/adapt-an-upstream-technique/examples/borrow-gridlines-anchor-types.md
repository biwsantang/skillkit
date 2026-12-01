---
title: "Borrow anchor roles for UIKit"
arguments:
  request: "Steal the good parts of pritamux/gridlines for UIKit:spacing. I want the icon versus label insight in our first pass. Propose the change before editing and keep our browser workflow."
---

Borrow **the distinction between icon centers, label starts, and control
boxes**. Gridlines derives these using different geometry for text and icons,
then draws guides so a person can validate what it inferred. Its probe is MIT
licensed. A short local guide and fixtures can carry the design rule without
bringing in the probe or its page overlay. [Pinned Gridlines implementation](https://github.com/pritamux/gridlines/blob/ae393199f0adcc1e09fec3f916444b03bf721d15/skills/gridlines/probe.js)

In UIKit’s `spacing/references/guides.md`, tell the reviewer to choose an
anchor from the component role and compare it with the same role in equivalent
rows. Prefer the declared inset. Use bounded inference if the design has no
named guide and keep ambiguous relationships for review. Start by recording the
method and signed difference in the existing evidence. UIKit already handles
several card, grid, and form relationships, so those checks can keep their
current scope.

The fixture should pair two different SVG sizes with the same intended icon
center, one label shifted 3 px, and one deliberate control inset. The review
should flag the label shift and accept both valid differences. If the browser
can show only the icon box, call it box-center evidence and confirm the
visible alignment using the capture.
