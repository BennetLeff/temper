# S1 test rig: steps

Nothing here has been built or tried. Picture: `print/rig.png`. Parts: `BUY.csv`. "BUILD n" is step n of `hardware/cooker-set/pan-sensor/BUILD.md`.

## Safety: read before every hot day
1. **Hot means outdoors or in an open garage,** dry, on concrete or stone, 1 m from anything that burns. Never in the kitchen or a bedroom. No children, no pets; hot silicone gives off formaldehyde, which harms people and kills birds.
2. **Somebody stays beside it and awake while it is on.** Going away means plug out. No night runs. The 1000 h test is not done with this rig (see Stage 3).
3. Iron at 250 C looks cold. Leather gloves, goggles, long sleeves. Put a sign on it. **Never carry a hot pan or block:** switch off, wait until all three thermocouples read under 50.
4. **No oil, no water, no food in or near a hot pan.** Only the thin burnt film of test 7. Extinguisher (ABC) within reach. Never water on it.
5. **The limit controller with its own thermocouple is the protection, not the program.** A stuck switch would take the block past 400 C [calculated]. Try it at the start of every hot day: limit to 60, heat on, see the heater lose its power at 60. If not: stop.
6. If the buzzer sounds, something smokes, or a reading jumps: plug out first, then look.
7. Ceramic wool: mask and sleeves, cut outdoors, damp, wipe up wet.
8. Keep PTFE and PFA (white film, clear wire sleeves) out of anything over 250: their fumes are poisonous.
9. Pans, block and tin are never used for food again.

## Stage 0: free, one evening
- **Ask the glass shop first** (`SEND/6-glass`, `studies/glass-hole-edge` section 5). If nobody will supply drilled black glass-ceramic, stop here: S1 has nothing to sit in.
- **Test 0, your pans.** Steel rule across the cold base, feeler blades under it in the middle. 0.5 or less passes. Write `pan_gap_mm` for every pan. A pan with a foot ring over 1.0 high never touches the cap.

## Stage 1a: cold, no heater (about $146)
1. **Plates.** Cut the 3/16 bar into four pieces 4 x 4 in. Drill the middle of three with the step drill to 18 mm, oil, slow; break both edges 0.5 with sandpaper.
2. **Cast** RTV106 sheet, BUILD 1. Punch rings, BUILD 2. Cut strips 6 x 50. **Everything cures 7 days before the oven.**
3. **Caps,** BUILD 3, no chips. **Ring on cap, ring in plate,** BUILD 6 to 8, in two plates. The printed jigs fit these plates; the plate is 0.8 thicker than the glass, which changes nothing here.
4. **Test 1, comes back.** `push_guide` (from `pan-sensor/stl`, printed plug down with support under its flange) under the plate, plug in the 18 mm hole, taped down on four sides: it stays there until test 3 is done. The plate stands on two bricks, 60 free under it. Dowel 34 long, dome filed on its end, from below through the guide. Hold the cap 1.0 up, mark the dowel through the slot's upper end, drill it across there for a 2 mm nail: the nail in the slot sets the height. Ball-pen spring under it, on a second nail through the pair of holes that gives the force. **The dowel's tip must not shake by more than 0.1:** thin tape round it if it does. Cap 1.0 up. Set the force on a kitchen scale. Press level 20 times. Write `back_mm` (worst), `back_s`, `force_g`.
5. **Test 2, leak.** `leak_cup` on the plate, 25 mm of water with a drop of ink, white paper under, 24 h. Write `leak_drops`.
6. **Test 3, the pan pushed sideways. Nobody has looked at this yet.** Hardboard round the plate at the same height. Heaviest iron pan (about 2 kg with something in it): push it on from the hardboard, across the cap and off, 100 times, from four sides, ten of them with the pan's edge first.
   **Where does the cap go? The guide is the reference: it is fixed to the plate and does not move with the cap.** White paper tape on the cap's underside, on before the ring goes in the plate. To ink the dowel, pull its nails, take it out downward, touch its tip with a marker, put it back; the guide stays.
   - **Before:** black, press the cap once by hand, straight down.
   - **Under load:** red, then one push across from each of the four sides. The dowel draws the cap's way on the tape.
   - **After release:** following all 100 pushes, blue, press once by hand.
   Only now take the guide off. Photograph the tape square on, with the 9 mm cap in the picture for scale. `push_load_mm`: black dot to the farthest red; `push_off_mm`: black to blue, 0.3 at most. No limit has been set for `push_load_mm`; it must be there, and whoever goes on looks at it.
   Then loupe for tears. **Then test 1 and test 2 again on the same ring:** `push_back_mm` (worst of 20 presses), `push_back_s`, `push_drops`. Write also `push_count` and `push_torn` (0 or 1).

**Stop if any of these fails.** `python3 judge.py FOLDER` says so.

## Stage 1b: hot (about $542)
### Build
7. **Stem** from PEEK by `drawings/stem.pdf`, outside only: no bores, no windows.
8. **Guide block:** 76 x 40 from the 3/4 bar. 8.2 hole 15 deep from below, 4.3 through the 4 mm left. Four M5 countersunk screws from the plate, heads just under its face; nuts set the cap 1.0 up. Strip under it with a nut each side presses the spring: 170 to 250 g.
9. **Heater block:** 76 x 76 from the 3/4 bar. Three 6.0 holes 25 deep from one side for the heaters, a snug fit with paste. Two 2 mm holes from the other side to the middle for the thick thermocouples. In the middle of its lower face a pocket 4 across, 1.5 deep, and a slot to the edge for the thin wire.
10. **Wiring, 24 V only, the brick stays closed.** Brick + to relay contact (open at rest) to switch VIN; switch VOUT to the three heaters side by side; back to brick -. The relay's coil is fed through the limit controller's alarm contact, set so that it is **closed only below the limit:** no power, broken thermocouple or too hot all open it. Switch ON to GP15, buzzer GP14, all minus together. MAX31856: SCK GP18, SDI GP19, SDO GP16, CS 17 cap, 20 pan, 21 block. Copy `pico/main.py` to the Pico.
11. **Dry run:** heaters unplugged, `record.py --set 0`; numbers near room heat; pull one thermocouple: its column goes empty. Then the limit test of Safety 5. Limit for the pan tests: 275.
12. **Compare the two thin thermocouples before gluing them.** Both beads twisted together with a thread, in ice water; then boiling water; then side by side in the block's pocket under wool at 250. 20 minutes each. `--test match --sample both --set 0` (100, 250). This difference is taken off later.
13. **Glue one under a new cap** (paste, thin; mica 1 x 2.5 on it), ring and plate as before, wires sideways out through the wool. Meter: over 1 Mohm between thermocouple and cap; if not, more paste under the bead. **Glue the other inside each pan,** in the middle, rough the spot first. It moves from pan to pan: the same one every time.

### Run
Each run: `python3 record.py --port ... --test T --sample NAME --set C`. Wait until steady, at least 20 minutes, end with Ctrl-C.

14. **Test 4, pans.** Plate on two bricks, wool under it, pan, block, wool on top. For each of four pans (`iron`, `clad`, `enamel`, `steel`): 150, 200, 250. Then heater off, cold, lift, wipe cap and pan, set down, 250 again. `--test pan`. About 3 h a pan.
15. **Test 5, speed.** Block at 150 on the bricks by itself, its thermocouple `ref` in the pocket. Log runs 10 s; then lower the block by two wooden handles onto the cap, plate at room heat. Three times. `--test step --sample block --set 150`.
    **Test 5b, another pan** (added 2026-12-30, not judged by `judge.py`): the program will take a sudden fall of the reading for another pan (over half its height above 25 C within 3 s). Log 10 times a second, block and cap steady at 80, then at 150: lift the block by its two wooden handles as in test 5, 10 s of nothing, block back; then lift it and set a cold, dry, thin steel pan on the cap. Three times each. Heater off, gloves on. Wanted: how fast and how far the reading falls each time. How hot the pan's ring gets needs our own coil: first cooker, two thermocouples.
16. **Test 6, silicone at 300 C, the killer.** Small oven: strips on a wire mesh on the block, a second plate over them on 20 mm steel spacers, wool 50 mm round it in a steel tin with a 5 mm vent. One thermocouple among the strips. Limit 320. 8 strips: take 2 out at 8 h, 3 at 14, 3 at 24; 3 kept new. Days of 6 to 8 hours are fine: count only the hours above 295. `--test oven`. For each strip: marks 20.0 apart, hang 50 g, note how much longer (`long50_mm`); pull along a ruler to tearing (`stretch_pct`); bend round 3 mm (`crack`, 0 or 1). Into `strips.csv`, each strip on its own line under its own name (`strip`). **Every strip must pass by itself:** no average saves a bad one, a crack counts even when the strip fell apart before it could be measured, and a time left out is MISSING.
17. **Test 7, dirt.** Oil and sugar burnt on the cap's top, dry, about 0.2 thick; clad pan, 250. `--test dirt --sample clad`. Expect 2 to 3 C lower. For the instructions: wipe the cap.

18. **Test 7b, burnt sugar. NOT before the owner has said yes: it needs an exception to safety rule 4** (1 ml of syrup, put on **cold**, boiled dry before 120 C, outdoors like every hot test). Molten sugar sticks to skin and burns deep: gloves, goggles, nobody's hand under the pan. Without the yes stage 1 stays open at question L. Last of the hot tests: it may cost the ring. Will the cap come back after a spill has burnt round it? The second plate and cap from step 3; guide block, PEEK stem and spring moved over to it (170 to 250 g, as in step 8). No thermocouple in this cap.
    - Two spoons of sugar in one of hot water. With a syringe **1 ml** into the ring round the cap and on the glass 10 mm round it, all cold.
    - Clad pan, kitchen foil smooth round its base, block in it, as in test 4: the cap is held level. Limit 220. Slowly to 110, wait until it stops hissing, then **180 C for 20 minutes.** Heat off, leave it until everything reads under 40.
    - Lift the pan. **Do not touch the cap.** Height after one minute: `sugar_free_mm` (0 is level; peel off foil that stuck to the cap). For information only.
    - Now as in a kitchen: damp cloth, one minute. Press the cap once with a finger, let go. Height `sugar_back_mm`, time `sugar_back_s`. If it stays down: warm wet cloth on it for 5 minutes, wipe, press again, and write that second result.
    - Three times on the same ring: `sugar_count` 3, every height on a line of its own. Then loupe, `sugar_torn` (0 or 1), and `leak_cup` 24 h, `sugar_drops`.

    **Pass: back to 0.9 to 1.1 in 1 s after wiping and pressing, all three times, no tear, dry.** The sentence for the person, "Press the sensor cap after wiping. It must spring back", then does its work. Fail: the cap is held down by something a person cannot wipe off, and S1 needs another ring.

`python3 judge.py FOLDER` gives PASS, FAIL, AGAIN or MISSING for each. **Go on only at STAGE 1: PASSED.** A failed test of a later stage stops it too; one not done yet does not. A run in which the heater stopped by itself does not count.

## Stage 2: one whole S1 in real glass (about $651)
19. Drill the Vollrath plate at home: 18 mm diamond saw, water, tape both sides, wood under it, slow, no pressure; three holes 90 apart. **This plate is for heat and water only. It says nothing about strength and never goes into the cooker.** Face shield.
20. Build S1 by BUILD, test it by `TESTS.md` B, on this rig's block, with a second Pt100 in it.
21. **Test 8, heat cycles:** on 5 min, off 10. Read at 0, 25, 50, later 1000: `--test cycle --sample clad --set 250 --note 50`.
22. **Test 9, wear:** gearmotor, 10 000 presses, then height and 24 h of water: `wear_*`.

## Stage 3: 1000 h at 260, the only test that approves the ring
Not at home by our own rule (`TESTS.md` A). `TESTS.md` A says what goes in and when it comes out; the 260 rows go into the same `strips.csv`, three strips at each of the five times. The joints, pins, rim beads and crimps of that oven go into `hand.csv` (`joint_*`, `pin_short_mm`, `bead_loose`, `crimp_*`); without them K stays MISSING.

## The hottest ring against the middle
This rig heats evenly, so it cannot show it, and no hob but ours can give our number. If you like: two thermocouples pasted inside a pan on the kitchen hob, one in the middle, one over the flame or coil, empty, attended, stop at 250: `--test ring` (middle on `ref`, ring on `block`). The software reckons with 39 C at 230 and 48 at 250. The real test is the first cooker.

## If the numbers look odd
| Seen | Look for |
|---|---|
| cap reads hotter than the pan | the pan's thermocouple has come off |
| all pans low by over 3 | paste cracked under the bead, or no wool round the pin |
| the second setting differs by over 0.5 | the pin is not in the middle; cap tilted |
| rough iron alone over 3 low | thick wire, dirt, too little force |
