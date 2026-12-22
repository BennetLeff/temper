# Bench 1 land check

Every footprint with a part (509 refs) was compared with a manufacturer drawing or size table.
`lands.tsv` has 523 rows; a row is one check, not one part. Verdicts are computed from the board.

| Board | SHA-256 | MATCH | MISFIT | MARGINAL | UNVERIFIED | WRONG PINOUT |
|---|---|---|---|---|---|---|
| **Final** (`copper/...Study-HOLD.zip`) | `523c889b...` | 520 | 1 | 1 | 1 | 0 |
| Reference (`benchio/...IO-Study.zip`) | `e1096a63...` | 512 | 3 | 7 | 1 | 0 |

## Open on the final board

| Item | Row | State | To close |
|---|---|---|---|
| RV1 forming | RV1-offset, MISFIT | Leads are offset 1.5 to 4.0 as supplied; holes are in one line | Hand-form the leads at assembly (`copper` assembly notes) |
| PS2 pin tolerance | PS2-drill, MARGINAL | 1.04 pin, ±1 general tolerance, 1.6 hole (passes at 2.55 with bigger pads) | Accepted as open, holes kept: sample fit or Mean Well |
| PS2 fifth position | PS2-extra, UNVERIFIED | Unlabelled circle 5.5 below AC/L; board has a 2.2 NPTH, no pad | Mean Well: not a physical pin (U937). Keepout unanswered; NPTH kept |

MARGINAL means the nominal part fits, but the largest lead (plus printed pin tolerance, for rigid pins)
does not fit the hole at its low limit, taken as nominal -0.08.

## Findings on the reference board

| Ref | Verdict | Drawing | Board | Passes at |
|---|---|---|---|---|
| L1 B82726S2203A020 | MISFIT | pin rows 19.5 ±0.5 (TDK p.3) | 25.0, holes 2.5 | 19.5, holes 2.9 |
| RV1 TMOV20RP175E | MISFIT | lead offset e1 1.5 to 4.0 (p.6) | holes in one line | form the lead or move a hole |
| Q2 Q3 Q5 Q6 | MARGINAL | lead up to 1.40 x 0.89, diagonal 1.66 (Infineon p.12) | hole 1.5 | 1.8 |
| J1 | MARGINAL | pin 0.9 square, diagonal 1.27 | hole 1.3 | 1.4 |
| J6 | MARGINAL | pin 1.1 x 0.8, diagonal 1.36 | hole 1.4 | 1.45 |
| J12 | MARGINAL | post 0.64 square, diagonal 0.905 (JST XH p.5) | hole 0.95 | 1.0 |
| U70 | MARGINAL | pin 0.813, pitch ±0.25 (OKI p.15) | hole 1.0 | 1.15 |
| PS1 | MARGINAL | pin 1.04, ±0.5 in two axes (MPM-20 p.4) | hole 1.5 | 1.85 |
| PS2 | MARGINAL | pin 1.04, ±1 in two axes (MPM-30 p.4) | hole 1.6 | 2.55 |
| PS2 | UNVERIFIED | unlabelled fifth position 5.5 below AC/L | 2.2 NPTH, no pad | ask Mean Well |

The final board enlarges these holes (J6 1.5, PS1 1.9, the rest as listed) and moves L1. PS2 keeps 1.6.

### Judgement calls that change the count

| Call | If you disagree |
|---|---|
| Wire and lead-frame leads are bent to suit the holes, so their pitch tolerance is not counted | C1-C4, C21-C23, C38-C41, C151, C152, BR1, RV1, U77-U80, U82 would be MARGINAL (`check.py` lists them) |
| Where the maker prints a board hole pattern (Würth, Molex, JST, Phoenix), it covers their own pin position | Würth's ±0.1 general tolerance (ISO 2768-m, value from memory) puts J2, J5, J7-J10, J13, J14 over by 0.02; Molex's ±0.25 title block would flag J4, J11 |
| Square pins use the sharp-corner diagonal | J12 is 0.035 over at the low limit on the reference board and real posts have broken corners. J3 passes by only 0.008 |
| A pin tolerance applies to the dimension between two pins | Applied to each pin's own position instead, PS1 and L1 need larger holes |

## Fits, but check before assembly

PS2 silk, missing on the reference board, is added on the final one.

| Ref | Point |
|---|---|
| D3, D17 | 12.7 pitch for a 9.1 body and 1.32 lead: the bend starts about 0.5 from the body |
| J1 / RV1 | J1 wire entry faces RV1, about 3.7 away. Already open in `ratings/Inlet.md` |
| J1 | Phoenix data table says pin spacing 15.24; its drawing (p.5) and part name say 5.08 |
| J3 / PS2 | Mated VH housing about 0.2 from the PS2 body |
| J6 | Symmetric pins: the block can be fitted with its entry reversed |
| BR1 | Body back face is about 0.5 outside its courtyard |
| U4 | Pad gap 8.85; TI's example is 9.1. For the creepage owner |
| R5 | Sense pads are 1.4 long; Vishay recommends 1.70 |
| T1 | Footprint origin and pad-centre midpoint differ by 1.1. Check placement in the JLC preview |
| F1 | The cartridge's rejection tip leaves about 6 of the 11.1 clip jaw in contact at that end |
| U70 | A reversed module still fits the holes. The final board adds a pin-1 mark; the reference has none |

Not a land issue: the net `v15_ls` is programmed to 17.0 V by U26.

## Run

```sh
sh check.sh          # both boards from the ZIPs, then the injected errors; exit 0 = as tabled above
PCB=/path/board.kicad_pcb sh check.sh --audit-only      # one of the two boards, by SHA-256
```

| Board | Passes only if the open items are exactly | Part list |
|---|---|---|
| Final | `expected-final.tsv` (the three above). Changed values are listed, not failed | inventory with `Candidate-BOM.csv` laid over it |
| Reference | `expected-old.tsv`; recorded values and verdicts unchanged | `Full-inventory.csv` |

- Both boards are pinned by SHA-256; any other file is refused. The copper ZIPs are not yet committed.
- The only BOM difference on the final board is R10/R12/R18/R20, CRCW12063R90FKEAHP (Vishay 20043 p.9).
- The self-test makes 14 injected errors on the reference board and 5 corrected-board controls, one of
  which applies the final board's changes and must leave only the final set.
- Needs KiCad's Python (`KICAD_PY` overrides the macOS path) and `python3`.

## Limits

- Lead sizes, tolerances and limits were typed from the pages; the script does not read PDFs. PDFs are not
  in the repository; each row has the URL, PDF page and SHA-256 of the copy read.
- "Passes at" is hole size only. Pad size and annular ring for larger holes were not checked.
- Finished-hole tolerance (+0.13/-0.08) is taken from `benchcam/Fabrication.md`, not from JLC today.
- Pinout rows hold the board's net map after review against the datasheet function in `drawing`.
- Chip passives were checked against series size tables; the four Samsung parts from HTML pages read as text.
- Some copies are distributor mirrors (TMOV, SVPK, PMEG, OKI-78SR, both Phoenix parts, KLDR, the VH post
  size). AO3400A uses the AOS generic SOT23 outline.
- Not checked: paste and mask, a full courtyard sweep, 3D heights, CPL rotations, creepage, any physical part.
- The 57 test pads, fiducials and mounting holes have no part and no row.
