# Tests of S1

Nothing here is done yet. Order: oven test of the strips first (weeks), bench test beside it. **Real pans on a cooker only after both pass.**

**Before all of this: `../studies/pan-sensor-rig` (2026-12-29), stage 1a, cold, about $146.** It adds what this page never asked: a pan pushed sideways over the cap 100 times: no tear, dry, and the cap 0.3 mm or less off its pin. By sum it may walk 0.3 to 0.5, which costs about 1 °C.

## A. Oven test of the ring: RTV106 in three ovens

The sheet promises 260 C continuous and 315 for short times, no hours. The ring sees 260 at a 260 C pan [calculated]. A maker's published table on such rubbers (`study/age.py`): a one-part moisture-cured silicone, not this one, loses **half its stretch in 1000 h at 254 C, about 500 h at 260, 56 at 280, 7 at 300**. The ring can lose far more than half: 45 % is left of 400 when it fails.

**A pass of 100 h at 279 C means little:** 170 to 300 h at 260, by published activation energies. So the test uses three heats and the time to one fixed loss, which gives this rubber's own law.

**Pieces**, from BUILD step 1, cured 7 days, then 2 h each at 100, 150, 200:
- 54 strips 6 x 50 x 0.5.
- 12 lap joints: strip 6 wide glued 6 x 6 to titanium foil at one end and to a piece of the real glass at the other.
- 2 finished joints (BUILD steps 5 to 9, dead chips will do) in drilled test plates, cap held level with the glass by a 100 g weight: 260 C.
- 2 PEEK pins 1.2 x 4 standing under 200 g: does the hot pin creep?
- 2 chains of six crimps, lead offcuts and thin wire as in BUILD step 4, one at 260, one at 300.
- 2 rim beads in their pillows (BUILD step 12b), squeezed 0.3 between a piece of the glass and a piece of PEEK: 260 C.

| Oven | Take out 3 strips, and at every second time a lap joint, at h |
|---|---|
| 300 +-3 C | 3, 8, 20, 50, 125, 330 |
| 280 +-3 C | 8, 20, 50, 125, 330, 600 |
| **260 +-3 C, the one that decides** | 24, 100, 250, 500, 1000 (6 weeks) |

A thermocouple lies among the pieces, not on the wall. Air must change in the oven: closed in, silicone reverts to paste.

**Measure**, cold, after an hour, against 3 kept strips
1. *Stiffness:* mark 20.0 mm, hang 50 g, then 200 g; read the marks with calipers. New: about 2 mm longer at 50 g.
2. *Stretch to tearing:* pull by hand along a ruler. New: 400 %.
3. Bend round a 3 mm rod: loupe for cracks. Thickness, weight, colour, powder on a white cloth.
4. *Joints:* hang 300 g for a minute (the ring's own pull is at most 3.0 N aged [calculated]). Then peel: tears in the rubber = good, comes off clean = bad.
5. *Finished joints:* push the cap 1.0 up and let go; 25 mm of water for an hour.
6. *Crimps:* resistance of the chain, four wires, cold. At the end pull each wire with 50 g.
7. *Rim beads:* a strip of 0.1 paper between bead and glass.

| | Fails | Why |
|---|---|---|
| Stretch to tearing | under 45 % | the ring needs 22 %, twice that |
| Stiffness | over 4 times new | then the ring holds the cap down [calculated] |
| Any crack through, any joint off at 300 g, any drip | one is enough | |
| Finished cap | does not come back, or stays up | |
| Pin | over 0.3 shorter | the spring takes 0.3 up easily; more shows it does not stop |
| Rim bead | paper no longer held | its pillow has forgotten its squeeze |
| Crimps | any one up by 1 ohm, or loose at 50 g | the reading forgives 1 ohm (0.1 C); a rising one will not stop there |

**What the early ovens say.** For each oven note the hours to half the stretch, and to the failing 45 %. Draw ln(hours) against 1/(C + 273).

| In the 300 C oven the strips fail | Then |
|---|---|
| before 14 h | **stop.** Even the steepest published law (268 kJ/mol) does not reach 1000 h at 260 |
| after 330 h or more | a good sign: 1000 h at 260 even by the flattest (70 kJ/mol) |
| between | the line through 280 and 300 forecasts 260. In made-up tests it came out up to 2.5 times too long when a second reaction ran at 300. So go on only if it says 2500 h |

About two weeks give this answer. **It can stop the work; it cannot approve the ring.** Does the straight line hold? When the 260 C strips have lost half, that point must lie on the line within a factor 1.3. Even this sees a second reaction in only 3 of 10 made-up tests. Only the 1000 h count.

**Stop early** also if the 100 h pieces of the 260 C oven fail, or if stiffness doubles between two readings. Then: lower the limit of use (at 240 C that paper's rubber lives 10 times longer), or change the ring every so many hours, or another rubber.

**At home:** casting, joints, all the pulling and water. A first 8 h at 260 in a used toaster oven **outdoors, never again for food**, someone beside it, to see gross failure. **Not at home:** the three ovens. No kitchen oven: it swings 10 to 20 C, nobody can watch it for six weeks, and hot silicone gives off formaldehyde and siloxane vapour, fresh RTV106 also acetic acid. Use a laboratory or a coating or heat-treating shop with a vented oven, its own over-heat cut-out and a printed record. Keep PFA wire and PTFE film out: over 300 C their fumes are poisonous.

## B. Bench test without a cooker

Sensor in `bench_plate` under a drilled 120 x 120 plate of the real glass, on M5 steel screws with silicone pads, 13.0 between plate and glass, over a metal tray. **A heated block, not a pan taken off a stove:** aluminium, about 80 x 80 x 20, under face ground flat on 400 grit, two cartridge heaters or a small hot plate on top, its own controller and an over-heat cut-out, wool round it. In a hole from the side, 3 above the middle of the face, a **second P0K1 chip** in heat paste. A thermocouple is no judge here: +-2 C at 250. Read both on **one** MAX31865 board, in turn. **Two blocks, both needed:** the second has a rough iron face like a pan's. Copper wires in place of constantan pass on the smooth one (1.3 low) and are found only on the rough one (4.0).

**First, ice, on the finished sensor.** Fill `leak_cup` over the cap with ice and water, stir, wait 5 minutes. Take off the ice difference that this chip had when loose (BUILD step 4b).

- **More than 0.5 C off the reference: reject. Do not take it off.** Before, any difference found here was subtracted, so an even error of 4 C passed.
- Nothing else is ever taken off a finished sensor, above all **no difference in boiling water:** a crack makes the sensor read low in proportion to its heat, so it shows in boiling water as well (30 um: 0.8 low instead of 0.3), and a correction from ice and boiling water together would hide it whole. That is why the chips are matched loose.
- This board does not see the 0.4 C that the thin wires cost in the cooker: that comes from filters on the cooker's own input J3. It is measured once more in ice **with the sensor on J3, in the cooker**. Wanted: 0.4 +-0.2 low, and that goes into the software: whoever builds the cooker's software takes it off `self_heating_k` in `firmware/components/sensors/rtd_convert.c`. Until then the cooker reads 0.4 low. Over 0.8: look for a bad crimp or splice.

**Then the blocks. Read only when steady:** both within 0.1 C over 5 minutes, 15 minutes after setting down. A good sensor on cold glass still reads 2.8 low after 20 s, 2.0 after 40 s, 0.9 after 15 min [calculated]; an early reading would throw good ones away.

**Absolute limits, block at 250, room at 25, with only the loose chips' differences taken off:**

| Low by | Smooth block | Rough iron |
|---|---|---|
| Good sensor [calculated] | 0.8 to 1.0 | 2.2 to 2.3 |
| **Accept, both columns** | **0.4 to 1.4** | **1.6 to 2.7** |
| **Outside** | clean cap and block, set it down again, once. **Outside again: reject** | the same |
| **Reject at once** | over 1.8, or under 0 | over 3.2, or under 1.2 |
| 10 um of air in the cement [calculated] | 1.7 | 2.8 |
| 30 um; 50 um | 2.5; 2.9 | 3.5; 3.8 |
| Copper wires by mistake | 1.3: **passes** | 4.0 |
| **Aerogel left out** | **1.0: passes** | **2.6: passes** |

**So the block cannot find a missing blanket.** It is found by looking: BUILD step 13, and again on the finished sensor, lamp and phone from below through each of the three drains. Grey: there. White plastic and red silicone only: not there, reject. `check.py` tries that line of sight on the solids.

The two chips may still differ by 0.3 after matching [guess], so a crack of 10 um can slip through; one of 30 cannot. In use the correction is 1.27 K at 250 for every sensor, not each one's own.

| | Do | Wanted | Fails |
|---|---|---|---|
| Limits | the table above, both blocks, a fan's draught and none | accept | reject |
| Speed | sensor at room heat; block at 150 C set down on it. Time to 63 % of the way | 2 s | over 3 s: look for a tilt or a crack in the cement; 5 s: throw away |
| Pans | three real pans on the block, iron, clad, enamel, chip in each base, steady | within 1.2 of each other | over 3 |
| **Rim bead touches** | Cold: a strip of 0.1 paper between it and the glass. Hot, block at 250, steady: against a spare bead **glued** to the same glass with silicone, on the other side of the hole at the same radius | paper is held; sprung bead about 30 C under the glued one | paper slides, or **over 38 under the glued one.** With 0.1 mm of air it reads 15 C lower than touching, so 45 under [calculated, one rough sum]. Fix the limit first: set a practice sensor's bead 0.1 short on purpose, read it, and take the middle between it and a good one |
| Second chip | Pt1000 against Pt100, steady, 0, 100 and 250 C, 2.8 C taken off for its two thin wires | within 1 | over 2 |
| Force | 8 mm dowel on the cap, whole stand on a kitchen scale; press until level with the glass | 170 to 250 g | under 100, over 300 |
| Return | 3.0 down, let go, 20 times, cold and with the glass at 200 C | back to 1.0 +-0.1 in 1 s | stays down |
| Burnt sugar | as the rig's test 7b (`../studies/pan-sensor-rig/TEST-STEPS.md`), once, after all the others | after a damp wipe and one press back to 1.0 +-0.1 in 1 s; then dry in the leak test | stays down, ring torn, one drop |
| Tilt | block's edge on a 3 mm shim | speed under 3 s | |
| Leak | 25 mm of water, 24 h; then 30 presses under water | dry | one drop |
| Drains | 20 ml of water poured into the head past a cut practice ring | runs from all three holes in 10 s, none on the splices | stands, or wets the plugs |
| Insulation | cap to every wire, dry and after the leak test | over 20 Mohm | under 1. **A meter does not prove mains safety: distance does; the final voltage test is a test house's** |
| Presses | 60 a minute by a small gearmotor with a 2 mm crank, 10 000 = 3 h | all of the above again, same values +-20 % | wires sawn at the window's edge |
| Heat cycles | hot block on 5 min, off 10 min with a fan; 50 by hand, then on a timer to 1000 | steady reading moves under 0.5 | cement cracks: speed gets worse first |
| Drop | 1 kg flat iron from 150 mm on a **practice** plate, face shield, behind a board | sensor works, glass's break is the glass study's matter | |
