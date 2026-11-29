# J4 numbering against the Molex drawings (ORDER.md §5.2), 2026-11-28

Both J4 headers, the C53 controller's J4 and the s57 power board's J4, were read against Molex's customer drawings on
2026-11-28. Molex's site refuses scripted downloads, so the PDFs were opened in a browser from the part pages; they are
not stored here.

| Board | Part | Drawing | What the drawing shows (PCB layout, component side) | Board footprint |
|---|---|---|---|---|
| C53 | 43045-1600, right angle, 2×8 | SD-43045-001 rev H1, EC 799654, 2024-09-27 (`430451600_sd.pdf`) | Two Ø3.00 pegs, pitch C = 16.70 for 16 circuits, 4.32 from the near pin row. Circuits 1..8 are in the row next to the pegs; with the pegs below the rows, circuit 1 is at the right end and circuit 2 is next to it on the left. Circuits 9..16 are in the far row; "last circuit" (16) is at the upper left, so 9 is above 1. Note 7: the header within 10.16 mm of the board edge. | Pads 1..8 in the row next to the pegs (Ø3.00, 16.70 apart, 4.32 away); turned so the pegs point down, pad 1 is at the right, pad 2 left of it, pad 9 above pad 1, pad 16 at the upper left. J4 sits at the left board edge, mating −X. **Pad n is circuit n.** |
| s57 | 43045-1612, vertical, 2×8, PCB polarizing pegs | SD-43045-005 (`430451612_sd.pdf`) | Pegs Ø1.02, pitch C = 27.00 for 16 circuits (3.00 beyond each end column), 0.94 beyond the near row. Circuits 1..8 are in the row away from the pegs; with the pegs above the rows, circuit 1 is at the right end, circuit 2 left of it. Circuits 9..16 are in the peg row; "last circuit" (16) is at the upper left. | Pads 1..8 in the row away from the pegs (Ø1.02, 27.00 apart); turned so the pegs point up, pad 1 is at the right, pad 2 left of it, pad 9 above pad 1, pad 16 at the upper left. **Pad n is circuit n.** |

Each library is therefore right against Molex, not only against the other library (set 11 review B1), and the
crimped harness (43025-1600 housings both ends) is wired circuit n to circuit n.

Re-runnable check: `cross_board_harness_audit.py` (KiCad Python) encodes both layouts as geometry (row next to the pegs,
right-to-left numbering, n+8 straight across from n, peg pitch) and must fail on a mirror-image footprint. Its output,
`cross-board-harness-audit.json`, also checks the other two harnesses position n to position n (J7–J7 12-way XH,
J8–J9 10-way SH), each with a reversed-cable fault injection, and records each header's pin-1 coordinates, side and
rotation. The board hashes are in the JSON: s57 `25596d8e…`, C53 `3efed65c…`, UI `ef24952c…`, tab `e9272bff…`.
