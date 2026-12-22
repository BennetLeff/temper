# P1-2 · External precharge for Bench 1

**Paper and simulation only.** Nothing is built, wired or bought. No board, copper or firmware change.
`sh check.sh` checks the netlist facts and the worst cases (about 30 s here); `sh check.sh --full` runs the
whole grid (tens of minutes). Both exit non-zero on a missed limit. Needs python3 and ngspice 45.2.
Bring-up facts are in [INTERFACE.md](INTERFACE.md). The trip table below comes from `--full`.

## Verdict on the finding

**Confirmed, with two corrections.** Own deck ([sim.py](sim.py)), checked netlist facts ([netlist.py](netlist.py)),
OVP trip 280.0 V nominal, 273.5 to 286.5 V over tolerance.

- Peak reaches **322 V** (132 V line, low source resistance). Make current up to 161 A at 1 µH harness,
  277 A at 0.3 µH. At the earlier `inrush.py` points my peaks agree within 7 V (compared once, not in `check.sh`).
- A trip is **not certain**. Share of closing instants above the nominal threshold, random closing angle:

| Source (assumed R, L) | 108 V | 120 V | 132 V |
|---|---:|---:|---:|
| stiff 0.1 Ω, 20 µH | 0 % | 18 to 19 % | 33 % |
| house 0.3 Ω, 100 µH | 0 % | 10 % | 29 % |
| long 0.6 Ω, 300 µH | 0 % | 0 % | 24 to 26 % |
| Variac-like 1.5 Ω, 1 mH | 0 % | 0 % | 12 to 15 % |

(Ranges are over choke stray inductance 9 / 18 / 27 µH; tolerance corners widen 120 V to 0 to 22 %.)

- What drives it: closing angle, line voltage, source resistance and charge left on the bus. Harness
  inductance also matters (0.3 to 3 µH moves 120 V from 0 to 15 %), as does one bounce pattern (132 V:
  29 % to 10 %). Choke stray matters little.
- The 16 µs divider filter does not help: the bus holds its peak (4.7 s bleed time constant).
- A trip clears both coil latches (U7 → U8 → U9 → U13 → U51 → U73/U74 → U75/U76, verified in the netlist).
- K1 and K2 are **in series in the same conductor**, each commanded from J11. BR1.3 (neutral) is never
  switched. So there is no two-pole isolation today; this design neither adds nor removes any.

## Design (revision 2)

```
wall - GFCI (5 mA) - lockable 2-pole disconnect - J1
J14 - K1 - K2 -+-- K3 main pole --+- J13 - BR1
               +------ R1 --------+            R1 = 680 ohm HS150, bolted to a PE-bonded plate
K3 coil: FIELD+ - K1(13-14) - K2(13-14) - K4(11-14) - K3 A1 ; A2 - FIELD-
K4 coil (120 V AC): J13 node - FU2 - A1 ; A2 - neutral on the load side of the disconnect
```

K3 carries the running current, limited to 10 A RMS. K4 operates only if J13 is near line voltage, that is
only if the bus behind R1 is not shorted or heavily loaded. K3 then needs its own 65 to 89 ms to close.

### Why 680 Ω

Dissipation is for a bypass that never closes onto a shorted bus, at 132 V with R -5 %.

| | 330 Ω (rev. 1) | 470 Ω | **680 Ω** |
|---|---:|---:|---:|
| Fault dissipation | 55.6 W | 39.0 W | **27.0 W** |
| Heatsink needed | yes, 995 cm² | yes, or 85 to 95 % of a bare HS200/HS150 | **no** (bare HS150: 66 % at 40 °C, 81 % at 70 °C) |
| Peak, K3 at 72 to 100 ms | 195 V | 203 V | **212 V** |
| Peak, K3 at 55 ms (bench minimum) | not run | 207 V | **218 V** |
| Peak, K3 at 40 ms | 204 V | 214 V | **227 V** |
| Peak, K3 at 15 ms (faulty, unlimited) | 235 V | 251 V | **267 V** |
| Spike at K3 make, 72 ms or later | 13 A | 22 A | **32 A** |
| Lowest line for K4 to operate | about 100 V | 103 V | **106 V** |

The 470 Ω column is `sh check.sh --full --rpre 470` ([summary](results/summary-470.tsv)); it fails the two HS150
thermal limits, as expected. The 330 Ω column is from the revision 1 run.

680 Ω is chosen because it removes a build step that can silently fail: a heatsink of the right area with
compound. The bare resistor is within its rating for the fault, so nothing has to be right for it to survive.
The price is less margin if K3 closes early (still 55 V under the lowest OVP threshold at 55 ms, against a
65 ms data-sheet minimum), a larger microsecond spike, and 2 % line margin for K4 at 108 V in its worst coil
model. 470 Ω buys a few volts and keeps the thermal problem.

Bare ratings, watts (sheet: derate linearly to zero at 200 °C; no rating is published for a small heatsink,
so none is used):

| Ambient | 25 °C | 40 °C | 50 °C | 70 °C |
|---|---:|---:|---:|---:|
| HS100 | 30 | 27.4 | 25.7 | 22.3 |
| **HS150** | 45 | **41.1** | 38.6 | 33.4 |
| HS200 | 50 | 45.7 | 42.9 | 37.1 |

- **PE bonding stays.** The case is touchable metal around a mains element.
- **The thermal cutoff is removed.** The resistor alone covers the worst single fault. The cutoff's case is
  live and had to be sleeved and clamped to an earthed body: a likelier earth fault than the double fault it
  would have covered. Element-to-case faults are covered by the GFCI and PE.
- The bare resistor can reach about 145 °C in the fault (estimated from its bare rating). Keep 50 mm from
  plastics and wire runs, inside a non-flammable enclosure. The plate lowers this.

### Topologies compared

| Option | Verdict |
|---|---|
| **Series R1 after K2, bypass K3** | Chosen. R1 is dead whenever K1 or K2 is open |
| R across K2 (K2 as bypass) | Rejected: with K1 welded, an open K2 no longer isolates |
| Small precharge contactor + R across K1-K2 | Rejected: one welded precharge contact leaves the bus on mains with both contactors open |
| Small precharge contactor in series with R, beside a series main contactor | Isolation fine, one more contactor than chosen, no gain |
| NTC in series, no bypass | Rejected: cold 10 Ω gives 185 V, hot 0.2 Ω gives 301 V (132 V); carries 10 A continuously; F1 does not protect it |

## Simulation results (R1 = 680 Ω, `--full`)

8,424 precharged runs: 108/120/132 V, 36 angles, 4 sources, 3 stray values, K3 at 15/40/55/72/100 ms, plus
R ±5 %, C ±10 %, bounce, 3 µH harness, 100 µH resistor inductance, K4 coil at 9 kΩ.

| K3 makes after K2 | Bus peak | Spike at K3 make | Lowest bus at K3 make / line peak | Use |
|---|---:|---:|---:|---|
| 15 ms | 267 V | 88 A | 0.42 | shows a faulty bypass; 7 V under OVP |
| 40 ms | 227 V | 45 A | 0.70 | below the bench minimum |
| 55 ms | 218 V | 39 A | 0.73 | **bench pass minimum** |
| 72 ms | 211 V | 32 A | 0.78 | data sheet |
| 100 ms | 203 V | 20 A | 0.86 | data sheet |

| Quantity | Result |
|---|---|
| K1/K2 make current | about 0.27 A |
| Spike at K3 make | C2 (1 µF) dumps the step into the bus for microseconds; BR1 surge 350 A, contactor making 300 A |
| Resistor energy per start | at most 0.30 J; repeated starts do not matter |
| Inrush I²t | 0.03 A²s precharged, 0.58 A²s without (F1 melts at 200.5, BR1 510; peak 277 A) |
| K3 closed, line returns with charge left on the bus | no trip with 50 % or more left; possible at 30 % (279 V at 132 V) |
| BUS_PRESENT (about 29 V) | passed within 7 ms in every run |
| K4 pickup, worst coil and R +5 % | 97.7 V at J13 with 108 V line (needs 96); sure from 106 V |
| K4 with 330 Ω or less on the bus | cannot operate (40 V at J13 or less) |
| Start timers | none in the board; the host model's 50 ms release limit is too short for mirror A |

### Limits I changed after seeing results

- Peak current limit 25 A → 60 A. 25 A had no basis; the 680 Ω spike is 39 A. 60 A is under a quarter of
  the BR1 and contactor ratings and below an unprecharged crest closing.
- "Bus above 85 % of line peak at K3 make" is now reported, not required. The peak-voltage limit is what matters.
- "Below OVP even at 15 ms" is now reported, not required. It is met (267 V) with only 7 V to spare. The
  55 ms bench minimum replaces it.

### Proof that the check fails

Scratch copies of this folder with one line of `sweep.py` changed, both modes, each exit 1:

| Change | Default subset | `--full` |
|---|---|---|
| `RPRE = 0.1` | 7 limits failed, peak 326 V | 8 failed, peak 329 V, 105 A |
| `K3_DELAYS = (1e-3,)` | 2 failed, peak 313 V, 150 A | 2 failed, peak 317 V, 151 A |

## Faults, and what protects

F1 (15 A) **cannot** protect R1: a shorted bus draws 0.2 A.

| Fault | Result | What protects or shows it |
|---|---|---|
| Bypass never closes, bus shorted or loaded | R1 at most 27 W, continuous | R1's own bare rating |
| Bus shorted at start | K4 stays out (J13 under 4 V at 10 Ω or less), K3 never closes onto it | K4; then R1 rating |
| R1 element shorted to its case | at least 0.18 A to PE wherever it happens | **GFCI (5 mA) and PE bond**; F1 only near the K2 end |
| Wrong R1 fitted | too small: heats in a fault; too large: K4 may not operate | 646 to 714 Ω check |
| K3 welded or stuck closed | next start as today: may trip OVP, no I²t damage | mirror A open at idle (J11.9). The board does **not** block a start |
| K3 stuck open, coil wire off | bus charges through R1 only, sags under load | lamp H1 off; operator must check |
| K3 closes early | less margin; under 40 V margin below about 35 ms | 55 ms bench check |
| K4 contact welded | precharge still works; short and open-R detection lost, silently | unpowered 11-14 check each session |
| K4 fails open, FU2 blown, R1 open | K3 never closes; open R1 gives no bus at all | lamp H1 off |
| R1 bypassed by a wiring error | as today | unpowered resistance check |
| K1 or K2 welded | unchanged; R1 is dead if the other is open | mirrors |
| K4 welded **and** bus shorted | K3 closes onto the short; F1 clearing I²t 2248 exceeds BR1 510 | two faults; not covered |
| Bus shorts while running | unchanged from today (F1 not coordinated with BR1, see `sourcing`) | not addressed here |

## Parts (proposed; stock and price not checked)

| Ref | Part | Ratings used | Data sheet page |
|---|---|---|---|
| R1 | Arcol HS150 680R J | 45 W bare (150 W on 995 cm²), 2500 V element, 4500 V RMS proof | [HS series](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/9026/HS%20Aluminium%20Housed%20Resistors.pdf) pp. 1-2 |
| Plate | any metal mounting plate bonded to PE | not needed for the rating | |
| K3 | Schneider LC1D18BL (same as K1/K2) | 32 A, 24 V DC 2.4 W coil, 65 to 89 ms close, 20 to 30 ms open, 1NO + 1NC mirror | [product sheet 03-Apr-2025](https://docs.rs-online.com/1410/A700000013720615.pdf) pp. 1-3 |
| K4 | Finder 40.52.8.120.0000 + socket 95.05 | coil 96 to 132 V AC, 8.4 mA; drop-out 24 V; 6 kV 8 mm reinforced | [40 series](https://cdn.findernet.com/app/uploads/S40EN.pdf) pp. 6, 9, 14 |
| FU2 | Littelfuse 0215.500 in a touch-safe 5 x 20 holder | 500 mA time lag, 250 V, 1500 A breaking | [215 series](https://www.farnell.com/datasheets/170229.pdf) p. 1 |
| Q0 | Eaton DG221URB, lockable 2-pole disconnect | 30 A, 240 V, non-fusible, UL 98; handle locks OFF | [general duty brochure](https://assets.usesi.com/product-media/brochures/USESI_190400_brochure.pdf) p. 2 |
| GF1 | Leviton GSCM1-3C GFCI cord set, manual reset | 15 A, 120 V, 5 mA, UL 943 Class A | [product page](https://leviton.com/products/GSCM1-3C) (page, not a data sheet) |
| H1 | 24 V DC LED pilot lamp, at most 25 mA | "bypass closed" | not selected |

Could not open: Schneider's own site (403), arcolresistors.com (no response), Finder socket sheet S95EN (403).
The resistor sheet has no overload curve; none is needed. FU2 holder, terminals, enclosure and H1 are not
selected.

## Wiring

Netlist contact numbers are logical. Assumed device marking: K1.1/K2.1 = 1/L1, .2 = 2/T1, .3 = A1, .4 = A2,
.5 = 21, .6 = 22. **Check against the devices.** Copper wire, 600 V insulation throughout; keep mains and 24 V
runs apart.

| Wire | From | To | Size, insulation |
|---|---|---|---|
| S1 | GFCI cord | Q0 line terminals; PE to Q0 case, plate and R1 case | 2.5 mm² (14 AWG) |
| S2 | Q0 load L | J1.1 | 2.5 mm², 105 °C |
| S3 | Q0 load N | neutral terminal block, then J1.2 | 2.5 mm², 105 °C |
| W1 (replaces K2.2 → J13.1) | K2 2/T1 | K3 1/L1 | 2.5 mm², 105 °C |
| W2 | K3 2/T1 | J13.1 stud | 2.5 mm², 105 °C |
| W3 | K3 1/L1 | R1 | 1.5 mm² (16 AWG), 200 °C silicone |
| W4 | R1 | K3 2/T1 | 1.5 mm², 200 °C silicone |
| W5 | K3 2/T1 (J13 node) | FU2 → K4 A1 | 1.0 mm², 105 °C |
| W6 | K4 A2 | the neutral terminal block (not under J1's clamp) | 1.0 mm², 105 °C |
| C1 | FIELD + (J12.4 node, after the field interrupter) | K1 13 | 1.0 mm² |
| C2 | K1 14 | K2 13 | 1.0 mm² |
| C3 | K2 14 | K4 11 | 1.0 mm² |
| C4 | K4 14 | K3 A1 | 1.0 mm² |
| C5 | K3 A2 | FIELD - (J12.5 node) | 1.0 mm² |
| C6 (moves the J12.3 wire) | K1 22 | K3 21 | 1.0 mm² |
| C7 | K3 22 | J12.3 | 1.0 mm² |
| C8, C9, C10 | FIELD + → K3 13; K3 14 → H1; H1 → FIELD - | | 1.0 mm² |
| PE | plate, R1 case | protective earth | 2.5 mm², green/yellow |

With the [command box](../box/README.md): C1 starts at its P10.6, C7 ends at P9.5, C8 starts at P10.1 and K3 14 also goes to P10.2.
K1 and K2 coils and mirrors go to P9.

The field supply now also feeds K3 and H1: about 8.3 W at 24 V and up to 11.2 W at 25.2 V with low coil
resistance, against the 12 W screen in `benchio/box.md`. That leaves 0.8 W, so use a floating supply of at
least 24 W, 1 A instead of the 15 W unit screened there. A larger supply can hold up longer after its input
is cut: measure the coil release again with the supply actually used.

## Assumptions and gaps

- Source R and L, 1 µH harness, choke stray 18 µH typical, bounce shape, K4 operate time and the diode,
  contact and capacitor parasitics are assumed. None is measured.
- K4 is modelled as a resistor, 14.3 kΩ (120 V / 8.4 mA), with 9 kΩ (its DC resistance) as the worst case.
- GFCI nuisance trips from high-frequency earth leakage under PWM are not analysed.
- No hardware has been tested. A line dropout under load with K3 still closed can still ring the bus into an
  OVP trip.
- Contactor, resistor and relay duty, enclosure and protective bonding need qualified review.
- `firmware/components/power/COMMISSIONING.md` H8 assumes the bus is simply present. With this harness the
  operator, not firmware, guarantees that (lamp H1, 0.5 s).
