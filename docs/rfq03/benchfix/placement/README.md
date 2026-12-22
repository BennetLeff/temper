# Bench 1 placement preview

Checked on 22 December 2026 for board `523c889b…`. The board is still on HOLD. Nothing was ordered or put in the cart.

`sh check.sh` compares the placement file with JLCPCB's own footprint records, for both choices of U71 and of the buffer. It must also catch seven parts turned the wrong way.

| Check | Result |
|---|---|
| Placement file against JLCPCB's records | 451 of 461 parts compared, none wrong |
| Upload | Read as 4 layers, 290 x 190 mm. 2 oz copper on all layers, ENIG, epoxy filled and capped vias and NP-155F accepted |
| JLCPCB's preview, looked at by eye | On every chip drawn, pin 1 sits on the board's own mark. Diodes and C126 to C129 are the right way round |
| Price | $531.69 before shipping: 5 boards, 2 assembled, Standard PCBA. It leaves out the seven lines below and all hand-soldered parts |

## Not drawn by the preview

| Part | Why | What is known |
|---|---|---|
| U15, U24, U40, U59, U66, U90 to U95 | No stock (DBVT) | Same JLCPCB record as U3 and U37 to U39, which are drawn correctly. DBVR shares its record with U6 and others, also correct |
| U71 | No stock | AMC3311QDWERQ1 shares its record with U9 and U32 to U34, drawn correctly. **AMC3311DWER is checked by calculation only** |
| U36 | No stock | Calculation only |
| R83, R101, R116 | JLCPCB has 11, wants 20 | Plain resistors, no direction |
| **T1, U1, U2, U41, U42** | JLCPCB has no such part, so no record | **Not checked against JLCPCB at all.** They need JLCPCB's placement confirmation after the order |

R51, R52, R55, R56 and R159 have no footprint record; the preview draws a placeholder. They are plain resistors.

The preview is JLCPCB's picture, not its production data. When this board is ordered, turn on Confirm Parts Placement, tick "Do not confirm automatically", and look at pin 1 of the parts above.
