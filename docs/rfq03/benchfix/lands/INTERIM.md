# Bench 1 land check: interim findings (PCB e1096a63...)

Written as found. Final verdicts are in README.md and lands.tsv.

## Final state (board 523c889b, replaces anything below that says otherwise)

520 MATCH, 1 MISFIT, 1 MARGINAL, 1 UNVERIFIED in 523 rows. Open:
1. **RV1 forming**: offset leads, in-line holes. Hand-form at assembly.
2. **PS2 fifth position**: unlabelled on the drawing. Mean Well.
3. **PS2 pin tolerance**: ±1 against a 1.6 hole. Accepted as open; sample fit or Mean Well.

L1, Q2/Q3/Q5/Q6, J1, J6, J12, U70 and PS1 pass on this board. The notes below are the earlier record.

## MISFIT 1: L1 (TDK B82726S2203A020), known error, confirmed from the drawing
TDK drawing p.3 (B82726S22*3A020, https://www.tdk-electronics.tdk.com/inf/30/db/ind_2008/b82726s22x3.pdf):
pin pitch 10 +/-0.5 x **19.5 +/-0.5** mm (25 +/-0.5 is the base plate width). Board has 10 x **25.0** mm. Part cannot be fitted.
Windings are 1-4 and 2-3; board nets follow that. Lead 2.0 +/-0.1 in 2.5 mm holes: only 0.4 mm of play
against a +/-0.5 mm pitch tolerance (second point for whoever redraws it).

## MISFIT 2: RV1 (Littelfuse TMOV20RP175E), leads are not in line
TMOV/iTMOV datasheet rev 03/06/15, p.6 "Device Dimensions" (https://static.chipdip.ru/lib/998/DOC034998369.pdf, a
distributor mirror of the Littelfuse document): straight-lead parts (no option suffix) have the two leads offset
**e1 = 1.5 to 4.0 mm** across the disc thickness, in addition to e = 7.5 +/-1.0 mm. Board has two holes in one line
(e1 = 0), 1.2 mm drill, lead 0.76-0.86 mm. Cannot be inserted without hand forming the leads.
LFPCN 5743E (2021) changes only Amax/Dmax, not lead spacing. In-line options exist (L2B7/L3T7) under different
order codes; choosing one is a BOM change, which I have not checked for stock.
ratings/Inlet.md already mentions the stagger and suggests checking a formed sample; the board was not changed.
Ratings/Inlet.md also accepts L1's 10 x 25 mm grid, which is wrong (see MISFIT 1).

## Note (not new): J1 wire entry faces RV1
Confirmed from the Phoenix 1711725 drawing p.5 that the entry face (5.3 mm from the pins) points into the board, at RV1.
Already recorded in ratings/Inlet.md and benchparts/Engineering.md as unproven interference; left there.

## Closing note
No further MISFIT or WRONG PINOUT was found (L1's hole row is also MISFIT, a result of MISFIT 1; MARGINAL rows are below). The copper candidate
`../copper/Temper-Bench1-Copper-Study-HOLD.zip` (board SHA-256 6fb1e696...) clears MISFIT 1 by this check.
**It does not change RV1: MISFIT 2 is still open on that board.**

## For the final board: hole sizes that clear MARGINAL (added after review)

Smallest nominal finished hole that passes with the largest lead, printed pin tolerance and a hole at nominal -0.08 mm.
J12 and U70 were not on the list given to the copper change.

| Refs | Board hole | Needs at least | Why |
|---|---|---|---|
| Q2 Q3 Q5 Q6 | 1.5 | 1.76 (1.8 passes) | 1.40 x 0.89 lead, diagonal 1.66 |
| J1 | 1.3 | 1.36 (1.4 passes) | 0.9 square pin, diagonal 1.27 |
| J6 | 1.4 | **1.45** | 1.1 x 0.8 pin, diagonal 1.36; 1.4 stays MARGINAL |
| J12 | 0.95 | **1.0** | 0.64 square post, diagonal 0.905 |
| U70 | 1.0 | **1.15** | 0.813 pin, pitch tolerance +/-0.25 |
| PS1 | 1.5 | **1.85** | 1.04 pin, general tolerance +/-0.5 in two axes |
| PS2 | 1.6 | **2.55** | 1.04 pin, general tolerance +/-1 in two axes |

Check pad size and ring for the larger holes.
