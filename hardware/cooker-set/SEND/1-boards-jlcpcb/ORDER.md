# Circuit boards: JLCPCB, made and assembled

**Ready to upload for a price.** Nothing here has been sent, uploaded or bought.

Four separate orders. For each: upload the gerbers, then the BOM and the CPL. Settings below come from the board files. For the power board use `1-power-SETTINGS.md`; it wins over this page.

| | 1 Power board s59 | 2 Controller | 3 Panel | 4 Knob tab |
|---|---|---|---|---|
| Size, mm | 290 x 226.5, L-shaped | 206 x 76 | 170 x 81 | 64 x 32 |
| Layers, thickness | 4, 1.6 | 6, 1.6 | 4, 1.6 | 4, 1.6 |
| Copper outside / inside | 2 oz / 2 oz | 1 oz / 0.5 oz | 1 oz / 0.5 oz | 1 oz / 0.5 oz |
| Layer build-up | JLC041622-7628 | 3313 outer layers, as `JLC06161H-3313` | 7628, as `JLC04161H-7628` | as the panel |
| Finish | ENIG | ENIG | **ENIG**: U13 has no legs and needs flat pads | ENIG, so that it can share the panel's order |
| Vias | epoxy filled and capped; see its sheet | **epoxy filled and capped**: 171 of 1367 sit in solder pads | tented | tented |
| Parts on top / bottom | see its sheet | 380 / 0 | 15 / 61 | 2 / 4 |
| Assembly type | Standard | Standard | **Standard**, both sides | **Standard**, both sides |
| Edge rails and fiducials | ask JLCPCB to add them if its form demands them | the same | **needed: let JLCPCB add 5 mm rails** | **needed, and rails alone give 74 x 42, under its 70 x 70 mm minimum: ask for a panel of 1 x 2,** 2 mm routed gap, 5 mm rails all round: 74 x 76 |
| Order | 5 made, 2 of them assembled | the same | the same | the same |

- **Confirm the two layer build-up names in the order form**; they are read from thicknesses in the board files, not from an earlier order.
- **Order controller, panel and tab first**, then the power board (`OPEN.md`, D4).
- **Short of parts on 2026-12-29** for the power board: ten lines, listed with their numbers in `1-power-SETTINGS.md`. JLCPCB must buy them in, or the order waits.
- **Controller: reserve U3 before anything else.** Stock at JLCPCB on 2026-12-29; two boards need two of each. Take either part of a pair, but **change the part number in the BOM and the turn in the CPL together:**

| | As listed | Or, just as good |
|---|---|---|
| U3 | TPS3703A4330DSER, C2861205, Rotation 0: 6 in stock | TPS3703A4330DSERQ1, C1850327, **Rotation 270**: 17 |
| U21 | MAX823SEUK+T, C239902, Rotation 180: 2120 in stock | TPS3823A-33DBVR, C702191, **Rotation 270**: none in stock |

- **Never TPS3823-33 without the A for U21,** plentiful as it is: its reset can stick (`../../controller-r8via/README.md`).
- **The controller is R2.** `controller-r8via/r1fab` is the old one: never order it. R2 goes only with a power board that has a 4-way J16 and relay K2.
- **Rails come attached.** Ask for them to be cut off, or snap and file them flush: panel and tab fit the box to 0.5 mm. The limits are from [JLCPCB's assembly page](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), which changes: go by the order form.
- **Panel R2: list and board file agree.** SW1 to SW3 are KSC201GLFS (silver contacts, at least 1 mA) and R4 to R6 are 1 kOhm: one set of six, never change one without the others. J12, JP1 and JP2 are left empty on purpose.
- **The clamp pads** (`5-clamp-pads-*.zip`) are two tiny bare boards, 0.8 and 1.6 mm thick, no copper: add them to any order.
- Turn on "confirm parts placement". Check the preview for each board against its list before paying.
- Remove the maker's order number from the boards, or have it printed where they like: both are fine.

Our own guess before any quote: $1151 to 1692, and no price yet for P05, P06 (`../../bench-cooker/parts.csv`: P01, P02, P09, P05, P06).
