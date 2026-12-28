# Water and broken glass, version 2: the guard now also takes the mains away

2026-12-27. **Paper only: nothing built, wetted, powered or reviewed again.** An added layer. It does not replace the GFCI, the qualified reviewer or the rule to pull the plug, and it lowers no requirement.
This replaces sections 1, 3, 4, 6, 7 and 9 of `REPORT.md` and the lower pair in its section 5. Its sections 2, 8, 10 and 11 stand, except that relay cut-off is now chosen, not turned down, and the damp figure changes (section 3 here).
Marks: **[calc]** `v2.py` (output `v2.txt`), `leak.py`; **[read]** linked sheet or project file; **[guess]**.

## 1. The six findings, checked

| # | Verdict | What I found | Answer |
|---|---|---|---|
| 1 | **Right, and the worst** | Gates off leaves under 1 mA rms [calc, `leak.py`]; a GFCI needs 4 to 6. The reviewer's separate simulation agrees with the 28 to 30 mA while switching | A two-pole relay in the mains lead, section 2 |
| 2 | **Right** | Version 1 stood 1.28 V of polarisation, nominal | Lower threshold 7.19 V: stands 2.69 V, 2.05 at the worst corner |
| 3 | **Right** | The outer lead's straight line overlaps the old wire by 4 mm | New route, at least 29 mm away in plan |
| 4 | **Right** | One shared ladder, one shared output node | Two whole channels, section 4 |
| 5 | **Right** | Repeated with their bead model: 1 kohm reads 117 C at 130, 3 kohm 101 | No contact in series with a sensor any more |
| 6 | **Right, all three** | Coil path 2.3 ms cold, 5.2 at 100 C. Pod sleeve is essential insulation. The low-voltage earth is R38 plus one cable | Sections 5 and 6 |

**I dispute none.**

## 2. Taking the mains away

| Way | For | Against | |
|---|---|---|---|
| **Relay in the box's mains lead, both poles, held in by the guard** | Works with any outlet, with a dead GFCI and behind the isolation transformer. No power to the module = open | A weld (below); 2.4 W; new mains wiring and room | **Chosen** |
| Resistor from line to earth, like a GFCI's test button: 15 kohm = 8 mA, 1 W; 7.5 kohm = 16 mA, 1.9 W [calc] | Opens the outlet itself | Does nothing without a live GFCI or behind the transformer. Puts current on the protective earth on purpose; if that earth is broken, the metal parts get it. **Whether that is allowed I could not find.** A failed switch would be a standing leak | Not used. Reviewer may want it as a second layer |
| Leave the gates on until the GFCI trips | Nothing to add | Keeps 30 mA and up to about 116 mA of 40 kHz in the water while waiting, needs under about 9.8 kohm of water and a GFCI that is not blinded; heats on | **Worse. No** |
| Drop the board's own relay K1 | No new part | F3 and R147 (33 ohm) bridge it, so the board stays live | Does not work |

**Part:** Omron **G7L-2A-BUB**, 12 V DC coil: two normally open double-break poles, 25 A at 220 V AC, **3 mm contact gap**, 4000 V AC for 1 min, operate and release 30 ms at most ([data sheet](https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf), read; insulation row matched to coil-contacts from its order in the text). The sheet lists UL recognition, 30 A 277 V for resistive load; which model that row covers needs a look at the page itself. Its makers' note limits screw terminals to 20 A under Japanese rules; we draw 15. Price and stock not checked.

**Wiring:** inlet L, pole 1, T2's hole, J1.1. Inlet N, pole 2, J1.2. Two poles, because an outlet may be wired the wrong way round. **No board change.** Coil from the 15 V adapter through 18 ohm 2 W: 161 mA, 12.1 V at the coil [calc]. A 24 V clamp across the coil, not a plain diode, which would slow the release.

**Order of events:** gates off first, relay after. It then breaks only the board's small idle current. At switch-on it closes into the existing soft start, 4.8 A peak.

**If it welds:**
- One pole: the other still stops the cooker, **but if the live pole is the welded one, the board stays live to earth.** This is not noticed in use.
- The gates still go off, so what remains is version 1: under 1 mA, no cut. Two faults and water are needed.
- Both poles: 24 V is already there before the guard's test ends. Firmware can see that and refuse to start.
- Check with a meter each time the box is open: plug out, each pole open. **Second relay in series, one per channel, if the reviewer wants one weld to be harmless:** same part, another 2.4 W and the same room again.

**Room [calc against `layout.py`, not in the 3D model]:** x 262 to 296.5, y 197 to 265.5, z 0 to 50.5, the free rear right corner. 7 mm from the power board, 81 from the controller, 22 from drain 3's middle, 11.5 under the lining. It needs a drip cover, a printed bracket, and four 14 AWG leads along the rear wall, 8 mm or more from low voltage and earthed parts. Contact heat: the sheet allows 50 mohm when new, which would be 11 W a pole at 15 A. Real contacts should be far lower [guess]. **Measure: under 0.1 V across each closed pole at 15 A**, or 1.5 W.

## 3. Sensing: DC kept, threshold raised

```
+12 V ─ Rp 2.8M ─┬─ N ─ 510k ─ 510k ─── wire A ═════════ far end ┐
 T ──── Rt 10M ──┤     (VR37 x 2)                         REOL 3.3M
 0 V ── 4.7 nF ──┘  0 V ─ 510k ─ 510k ── wire C ═════════ far end ┘
 T = 12 V in use, 0 V during the self-test
```

| [calc] | Version 1 | Version 2 |
|---|---|---|
| N dry / wires joined / broken | 8.50 / 5.77 / 12 | 8.51 / 5.79 / 12 |
| thresholds | 6.45, 9.91 | **7.19, 9.88** |
| room when dry, worst corner (resistors 3 %, thresholds 2 %) | 1.77, 1.06 | 1.03, 1.02 |
| polarisation it stands, 10 kohm water | 1.28 V | **2.69; 2.12 at the worst corner; 2.05 with 50 kohm** |
| trips below, wire to wire | 0.6 Mohm | **2.0 Mohm; up to 3.1 at the worst corner** |

- **Cost:** about three times as ready to alarm on damp. A cold humid start is the likely nuisance. The steam test decides.
- **Why not 7.4 V:** it stands 3.09 V but alarms under 2.7 Mohm with 0.2 V less room. 2 V already lies above what I expect of steel in water at under 3 uA [guess: water splits at 1.23 V, plus some tenths at each wire; I found no source for this cell].
- **Why not alternating drive:** it removes the question, but adds an oscillator and a detector, each with silent faults. **It becomes the choice if test 5 finds more than 1.6 V.**
- 475 V peak at 40 kHz straight on one wire leaves 0.39 V peak at N.

## 4. The module: two whole channels

Each channel sees **both** pairs and has its own comparator chip, ladder, output node, relay transistor and sensor contact.

| Ref (per channel A, B) | Part | Job |
|---|---|---|
| U1 / U2 | TLC339CN | wet and broken for N1 and N2; outputs joined at W_A / W_B |
| ladder | 17.8k, 22.6k, 60.4k, 1 % | 9.88 and 7.19 V |
| pull-up | 10 kohm from W to 12 V | W high = healthy. No LED hangs on W: the latch needs its full 12 V |
| Q_A / Q_B | logic-level TO-220 MOSFET, gate on W | **in series in the mains relay's coil:** either one opens it |
| K3 (A) | AQY412EH, normally closed, LED through a 2N7000 on W_A | **across J1.1 and J1.2** |
| K2 (B) | the same, on W_B | across J12.1 and J12.2 |
| latch | from each N a 1N3595 (1 nA) to a 2N7000 whose source is W | a trip pulls N down and holds it until the 15 V goes. Its gate follows T through 1 Mohm and 100 nF, so the self-test does not latch |

Shared: CD40106 for T, timed by 1 Mohm and 2.2 uF, about 1.4 to 2.8 s [calc, thresholds interpolated from the sheet]; L78L12; clamps on N. **A 0 V strip lies between everything on N1 and everything on N2,** so a bridge between them trips instead of blinding both.

**Finding 5.** K3 now *shorts* the coil sensor. The controller reads that as too hot (COIL_REF, about 0.14 V), and COIL_FAULT latches the drive off through U28, U23, U22 and U20 as before. Leakage or damp across the contact makes the coil read **hotter**: 10 uA, the most the sheet allows, is about 2.5 C at 130 C [calc]. Extra resistance in the sensor lead is back to what it was without a guard. I also looked at breaking the PERMIT wire in the J4 cable; it puts a contact in a critical line and saves nothing.

### Every single fault

Run in `v2.py` where marked *; the rest by reading the circuit. "Off" = mains off and drive latched off.

| Fault | Result | How and when it shows |
|---|---|---|
| Rp open or shorted * | off | at once |
| wire, plug or 510k open * | off | at once |
| far-end 3.3M open or shorted * | off | at once |
| N to 0 V or 12 V, clamp or latch diode shorted * | off | at once |
| N1 bridged to N2 * | off, through the 0 V strip | at once. **Relies on that layout** |
| any ladder resistor shorted; top or bottom one open * | off | at once |
| ladder's middle one open * | one channel blind, **other guards both pairs** | at switch-on, by firmware |
| comparator supply or ground pin open * | same | at switch-on, by firmware |
| W stuck high * | same | at switch-on, by firmware |
| W stuck low, output transistor open * | off | at once |
| one comparator section dead * | other channel guards | **not by itself;** bench test 3 |
| Q_A or Q_B shorted | the other still opens the mains; sensor contacts work | **not by itself;** meter, box open |
| K3 or K2 stuck open, or its lead off | mains relay and the other contact work | at switch-on, by firmware |
| K3 or K2 stuck closed | off | at once |
| Rt open *, one 510k shorted * | still guards both pairs | **not by itself;** ohmmeter, box open |
| latch diode or its transistor open | trips, does not hold; the controller's latch holds the drive | **not by itself** |
| latch transistor shorted | self-test latches: off | next switch-on |
| self-test stuck off * / stuck on | still guards / off | firmware at switch-on / at once |
| module fuse, 12 V, 15 V, adapter gone * | off | at once |
| 12 V regulator shorted through | ratio thresholds move along; 15 V is within the chips' 16 | not by itself |
| mains relay coil or lead open | off | at once |
| one relay pole welded | section 2 | **not by itself** |
| controller latch or gate driver fails | **mains still off** | version 1 had nothing here |

No listed electronic fault in the guard removes protection from either pair. **A pole weld is the one fault that takes the mains cut away.** Grease or varnish on the wires is not a component fault and is not found either.

## 5. Placement and insulation

**Lower pair, new path, x, y, gap 5:**
(19.8, 184) (100.5, 184) (100.5, 211) (22, 211) (22, 219) (120.5, 219) (120.5, 139) (150, 139) (150, 147.5) (130, 147.5) (130, 219) (214, 219) (214, 249.5) (264, 249.5) (264, 280) (217, 280). 744 mm.
- A short finger reaches the eye's drip point and turns back; drain 3 is reached from the right, behind the posts.
- [calc] outer coil lead 29 mm, centre lead 72, also if the two are swapped; post fences 8.5 and 62; nuts 1.2; drain flanges 1.8; its own next run 2.6.
- **Upper pair unchanged:** 10.7 mm from the outer lead where that passes the plate in a sealed hole, 7.2 from the mains thermostat K06. That is less than the 16.7 mm kept from low-voltage and earthed parts. I count the wires as coil class, as beside the ferrite (4.8 mm). **The reviewer must accept that.**
- The leads are checked as straight lines. They are cut long, so the clips to the jet plate are what keeps this true.
- The coil sensor's lead passes 7.8 mm beside the lower pair in plan and about 15 above; the eye's sensor leads come down on top of it. Those must be clipped up to the jet plate too.

**The pods' sleeve is essential insulation.** Upstream of the 510k resistors the wire is live when wet, up to 475 V peak at 40 kHz. So: a sleeve rated for it, two layers, resistor bodies fully inside, ends sealed, 16.7 mm to low voltage and earthed parts, and a 500 V insulation test. A plain heat-shrink tube is not enough.

**Low-voltage earth.** The controller reaches earth only through the J4 cable, R38 (0 ohm, 0603, on the power board) and J6's wire. If that opens, live water could bring up to 1.86 mA peak at 40 kHz to parts a hand can reach.
- Meter from the controller's 0 V to the inlet's earth pin at every assembly: under 0.5 ohm.
- **Proposed, no board change:** a second lead from the module's 0 V to the shield's earth stud through two 3 A diodes back to back. No loop current in normal use; if R38 opens, it holds the low-voltage side within about 1 V of earth. For the reviewer.
- **Small board change, better at the next revision, not needed now:** a wide copper link or screw terminal instead of R38.

## 6. Times, corrected [calc]

| Step | Time |
|---|---|
| glass to winding | 31 ms: always first |
| wires wet to N under 7.19 V | 3 ms; 6 if polarised by 1.5 V |
| K3 closes, coil input trips | 1 ms at most, then under 1 us |
| K2 closes, rim input trips | 1 ms at most, then 2.3 ms |
| **gates off** | **4 to 7 ms; 7 to 10 if only the rim path works** |
| **mains off** | **about 35 to 40 ms**: relay 30 ms at most, plus the clamp's effect |
| for comparison, version 1's coil path | 2.3 to 5.2 ms after its contact, not "about 2" |

The water can be live for those 35 to 40 ms, at under 1 mA after the first 4 to 10. After the cut the capacitors hold up to about 0.1 J for about a second.

## 7. Firmware

Hardware does the whole trip alone. In addition:
1. **At boot** both inputs must be seen short during the test (coil too hot, rim near 0 V) and then normal, within 6 s. Otherwise `WATER GUARD NOT WORKING`, no START.
2. 24 V present before the test ends: relay welded, no START.
3. Both inputs short at once, or 24 V gone with them: `WATER INSIDE / UNPLUG AT WALL`.
4. Keep that over a power cycle until a service command. No automatic retry.
5. The power board now gets its mains 1.4 to 2.8 s **after** the controller starts. **Not checked:** whether boot, the 24 V checks and the start-up test accept that.

## 8. Bench test, low voltage first

Steps 1, 2 and 5 to 14 of version 1 stand, with these changes; where they say K1, read K3, which is now closed without power, and dry N by a 10 Mohm meter is 7.37 V. The table's step 1 replaces version 1's step 3. A 10 Mohm meter on N pulls it down and sits only 0.2 V above the threshold: **use an amplifier or the oscilloscope's 10x probe with 100 Mohm.**

| # | Do | Pass |
|---|---|---|
| 1 | Each pair replaced by 3.3 Mohm, then 10 Mohm across it, 1 Mohm, 47 kohm, 0 | on; then off, off, off |
| 2 | Same with 2.0 V from an isolated cell in series with 10 kohm, against the current | off |
| 3 | Channel A alone, then B alone (pull the other's W up): wet each pair | off, all four times |
| 4 | Open and short every part of section 4's table, one at a time | as the table says |
| 5 | **Lower and upper wire left wet for 72 h, latch disabled;** log the voltage between them | never over 1.6 V; otherwise alternating drive |
| 6 | Relay with a lamp on 12 V as its load; wet the wires | open within 50 ms; stays open after drying |
| 7 | Adapter unplugged; then the module's fuse pulled | both poles open |
| 8 | 1 kohm in the coil sensor's lead; 10 uA across K3 | reads as without a guard; reads 1 to 4 C hotter at 130 |
| 9 | Closed poles at 15 A from a low-voltage supply | under 0.1 V each |

On mains only with the qualified reviewer: relay release under load, and version 1's 5 kohm GFCI test.

## 9. What must change in our files

- `bench-cooker/wiring.csv`, `parts.csv`, `check_cooker.py`: mains relay, K3 across J1, K2 across J12, J13 splice, module, bond diodes.
- `enclosure/layout.py`, `box.py`, `cut.py`, `wet.py`: relay with bracket and drip cover, wires, pods, module, two 2 mm plate holes.
- Firmware as in section 7. OPEN.md: H21 (adapter +2.4 W and the module), R14, and section 10 here.
- **No board change.** PARITY.md "Water": stays "large" until the pour test.

## 10. Still not caught, and to be decided

**Not caught:** a dry crack; the first 31 ms and more; a puddle of up to about 140 ml in the middle of a level plate; greasy wires; a welded live pole; water that reaches the power board or relay by a way that misses both pairs; very clean condensate in small spots.

**Owner:** one relay or two; whether more damp alarms are acceptable, given that each one means opening the box.

**Qualified reviewer:**
1. Relay as the cut-off: part, 3 mm gap, both poles, one weld.
2. Two 510k as protective impedance. 40 kHz figures with one resistor shorted (0.93 mA) or all four wires (1.86) pass 0.7 mA peak. I know the rule only from a test report.
3. Bare coil-class wires 4.8 mm from ferrite, 7.2 from K06, 10.7 from the lead.
4. Pod sleeves; the second earth path through diodes.
5. Whether a line-to-earth resistor is allowed and wanted.

## 11. Not verified

Any behaviour with real water; polarisation of these wires; fit in the 3D model; relay price, stock and UL row; contact resistance in use; firmware's reaction to late mains; the standards at first hand. **The new circuit has had no independent review. It should have one before it is drawn in.**
