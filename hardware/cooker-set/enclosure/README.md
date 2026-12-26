# Box and glass for the first cooker

2026-12-23. **Designed and checked on paper, not built. A qualified person must approve it before mains. Nothing here claims compliance.**

![The box](pictures/closed.png)
![Plan and side view](layout.svg)

More pictures of the 3D model are in `pictures/`: rear, open, inside, and the underside of the top.

## Decision

**Stacked, and turned a quarter turn round the power board: 367 mm wide, 399 mm deep, 122 mm tall with its feet.** The Control Freak it is measured against is 350 x 470 x 110: ours is 17 wider, 71 less deep, 12 taller, and covers 11 % less counter.
The owner asked for a smaller box on 2026-12-23. No board or electrical value changed for it, and no requirement was lowered.

| Drawing | Width x depth | Counter |
|---|---|---|
| Side by side | 570 x 725 | 4130 cm2 |
| Stacked, third version | 407 x 474 with its overhang | 1930 cm2 |
| **This one** | **367 x 399** | **1460 cm2** |

**What sets the size now,** by the independent reviewer's count; an earlier note here blamed the controller and was wrong.
- **Width:** the heatsink must stay 144 mm from the coil's axis, and the glass seat fills the other side.
- **Depth:** on top the panel and the glass seat, underneath the fans and the 290 mm board; both come to about 390.
- **Height:** the power board's capacitors, then 21 mm from shield to ferrite, coil and glass.

Without changing a board or a requirement, less than 10 mm is left in any direction.

| From the bottom | Made of | Why |
|---|---|---|
| Base | 3.2 mm G10, nylon screws; seven windows with G10 covers | live leads end 7 mm above it, so no metal there. The windows are `BENCH-S57.md`'s |
| Boards | fans at the front under the panel, power board behind them, controller on its right, heatsink on its left | |
| Lining | 1.5 mm polycarbonate, one piece, cut out only for the heatsink; a printed rim along that edge keeps water off the transistors' leads | insulates the shield from the live parts and guides the board's air |
| **Shield** | 1.5 mm aluminium, earthed | keeps the coil's field off the boards |
| Air space, 18 mm | closed all round, but for the coil duct at the front | the right fan fills it; the air leaves up through the jet plate |
| Jet plate, coil, glass | G10, then as below | |
| Deck round the glass | 6.35 mm G11 or FR5 laminate, milled, edges sealed (`step/deck.step`), with a printed rail round its edge, 7 mm high with six openings down to the deck; the rail hangs over its edge | hot pans hang over it. No metal: it is close to the winding. **15 kg on the glass bends it 0.4 mm, 50 kg 1.3 mm at 7 MPa** (`deck_load.py`), far below its strength |
| Walls | 4.7 mm printed nylon PA12 (MJF), four pieces lapped and glued, louvres in one piece with them | flame-retardant grade if the shop has it; the fire rating of plain PA12 is for the reviewer |

**The coil's two terminals come up on brass posts** that end 12.5 mm above the lining. They are round, 8 mm, so the tray lifts off over them, with two flats filed at the top. A round G10 block, 36 x 6.35 mm with a close hole, holds each post. It stands on a silicone pad on the lining, inside a round opening of the cover; the pad grips the post and covers the screw slots, and lets the post slide out when the tray lifts. A printed ring, the fence, stands round each block as high as the post. **Fix the blocks last:** they float until the tray is seated, then two nylon screws in slots hold each. Fixed first, a block 0.1 mm out would bend the terminal harder than its rated 1.2 N·m. The blocks are there because J2 and J5 are soldered terminals and must not take a sideways pull. No screw can fall on the live board.
To open it, mains unplugged and 10 minutes waited: undo the nine screws of the deck, raise the top 100 mm onto its four props, which stand on the walls, unplug the three sensor plugs, the panel's cable and the earth leads of the two strips in the coil's outlets, hold each post with a spanner and undo its screw, take the top away. The panel and knob tab hang from the top and go with it.
The lining and shield then lift straight up as one tray, once the shield's earth wire is unplugged and the twelve nylon nuts on its supports are off (six of them closed cap nuts). The three drain pipes come up with it.
**The tray stands on twelve nylon supports,** all 62 mm above the base: seven stacks go up through the power board's own mounting holes, five posts beside it, and a ledge on the right-hand wall. No point is more than about 106 mm from one, but for that edge.
**The leads are live at up to about 850 V peak and pass over the earthed shield's opening.** They are cut to 310 mm (J2) and 290 mm (J5), 40 mm more than the raised top needs, so it never hangs on the posts, sleeved for 1.5 kV or more, clipped to the jet plate and by two nylon clips to the G10 sheet, and tied together, so slack never lies on the bare shield. A 1.6 mm G10 sheet closes the opening round the fences and lies between both leads and the metal. Seal its edge and both fences' feet with silicone: spilled water reaches this level. **Both leads hang lower than the lugs between post and coil,** so that water on a lead drips off it and does not run to the post.

**Why the shield is safe for the coil** (`stack_field.txt`, the coil study's own solver, 20 s): 21 mm under the ferrite it leaves 84.9 µH, against the 84.6 µH the coil was designed for; as small as its shortest side, 85.4.
With the heatsink taken as a full ring of metal at 145 mm, the worst is 82.1 µH; it really covers a seventh. The shield takes 2 W with a pan on and up to 11 W without.
The field under it is 0.16 mT at most, and 0.48 mT below its nearest edge. **Under the opening it is up to 1.8 mT** (solved as if there were no shield), about 45 mV in each cm² of loop on the power board.

- **Both posts pass through one opening,** 110 x 115 mm. In separate holes the metal between them would heat.
- **Not solved:** the opening, which is now under the winding, the two cut corners, and how much the board's current sensor T1 picks up. Check T1 against a clamp meter with the coil in place.

**Spills** (redrawn three times on 2026-12-26, twice after a review by someone else; where the water goes is worked out in `spill.py`, result in `spill.txt`; `wet.py` measures the makers' files against it). **Nothing here has been wet, and there is no rating. What may be claimed:**

- On paper, with sound glass, half a litre in 15 s at 1 degree of tilt does not pass the rail.
- **If water gets under the glass, the cooker is not safe until it is unplugged.** It stands round the live coil and runs out at the back and left. An earthed strip lies under each way out so that a GFCI can switch off. Whether it does is not known.

**After any spill that may have got inside: pull the plug at the wall socket, not at the cooker; if the counter is wet, switch the breaker off first.** Water that comes out under the glass may be live. If nobody knows whether water got in, it counts as in: unplug, wait 10 minutes, open, look. The rules for cleaning are in build step 6.

**Straight into a wall socket only through a GFCI** (a socket or in-line type, class A, which trips at 4 to 6 mA; K11 in the parts list). Press its test button before each use. **Behind the bench's isolation transformer it protects nobody:** no current returns through earth there, whatever leaks.

| Way in | What stops it |
|---|---|
| Over the edge | The rail is 7 mm all round, and open down to the deck in six places over plain wall: two on the left, three on the right, one at the rear. None is at the front, over a grille, the mains inlet, a jack or a joint. Of half a litre poured on the glass in 15 s at 1 degree of tilt, whichever way it leans, with a 220 mm pan or without, none goes over the rail; 1.5 mm to spare. It holds if poured in 4 s, or at 1.4 degrees. **Not at 2 degrees, nor with a cloth over the overflows:** see the table of limits |
| The mains inlet | Besides that: a gutter in the rail's top, and on its outside a sloping channel with a 2.5 mm lip. It passes 5.5 mm over the inlet's flange and ends 5.6 beyond it, so it drips clear of flange and plug. The rail ends 3.6 above the flange, so the flange can be sealed to the wall without gluing the top on. A cord's plug that is taller than the flange is not covered |
| The joint between top and walls | The rail hangs over the deck's edge and 2.2 mm of the wall, with a gap of 0.75; 5 mm beside the overflows, where the wall slopes back so that water drips off, but not over the 15 V jack, where it would lead water along to it. Over the coil's outlets at the left and rear there is no room: there it covers the deck's edge only. The rail's four pieces meet in half-laps, away from grilles and overflows |
| The three buttons | One 0.5 mm silicone sheet, 100 x 22 mm, glued flush into the deck over all three. Each button rests on its switch with 1.25 mm between it and the sheet; 0.25 is left with every tolerance at its worst, so none is held down |
| The nine deck screws | A dab of silicone over each head; it peels off |
| The display, the knob | A glued window; no hole, the magnet works through 2 mm of deck |
| Past the glass, if its joint fails or it cracks | **On the jet plate:** bars, sill and air duct close its edge all round (`pictures/cut_rear.png`). **With the fans at full speed hardly any of it falls through the jet holes:** the air under the plate holds 5.5 mm of water up, more as holes get covered. It stands round the live coil, 101 ml with the box level and 205 at 1 degree, and leaves by the coil's two air outlets, whose floors are 1.7 mm up and slope outwards. There it must cross an earthed stainless strip, then runs down the outside of the wall. With the fans slow or off it falls into the tray. **In the tray:** the earthed shield has three drains, printed pipes 24 x 8 mm inside with a 6 mm nozzle, 3 mm below the base and 5 above the table (`pictures/cut_drain.png`). Each carries 19 ml/s when full; the pour is 33. At 1 degree any way the water stays 3.7 mm under the sill of the coil's air inlet, 2.0 with any one drain blocked. If water stands 2 mm high at the drains' rims before it runs, 1.8 and 0.7 are left; at 3 mm, 0.9 and nothing. It holds to 2.0 degrees, or 1.4 with one blocked, or poured in 5 s |
| The two live posts in the tray | A fence round each, 11 mm above the shield. The water there stands 6.1 at 1 degree and 9.7 at 2, each with a drain blocked. No jet hole lies over a fence. **The figure for wet surfaces is open:** 39 mm along block, lining and fence when dry; wet, it insulates less, and the reviewer must judge it (`../OPEN.md` R15) |
| Along the tray's fasteners | The six inside the skirt have closed cap nuts on silicone washers |
| Spray on the walls | Louvres that fall to the outside: a drop steeper than 73 degrees from upright hits a slat. IPX3 sprays up to 60. What the fans pull in is not worked out |

**Limits of the rail,** one thing changed at a time from half a litre in 15 s at 1 degree with a 220 mm pan; ml over the rail, `spill.py`. The reviewer's own program is beside it.

| Case | Above the inlet | Over the front | Elsewhere | Reviewer: inlet / front / elsewhere |
|---|---|---|---|---|
| 1.0 l in 15 s | 0, with 0.5 mm to spare | 0 | 0 | 0, 0.5 mm to spare |
| 1.5 l in 15 s | 0.2 | 0 | 0.3 | 0.2 / 0 / 0.3 |
| 2 l in 10 s | 33 | 30 | 55 | 31 / 29 / 55 |
| 0.5 l in 2 s | 1.0 | 0.1 | 0.9 | 0.8 / 0.1 / 0.8 |
| 1.5 degrees | 0.4 | 0 | 0.4 | 0.4 / 0 / 0.4 |
| 2 degrees | 39 | 0 | 35 | 38 / 0 / 35 |
| a cloth over the left overflows | 0.5 | 6.6 | 6.8 | 0.4 / 6.2 / 5.9 |
| a cloth over the rear one | 0, with 1.0 mm to spare | 0 | 0 | 0, 1.0 mm to spare |
| both covered | 6.4 | 6.6 | 14 | 6.1 / 6.3 / 14.1 |

**A stream that lands within about 70 mm of the rail can shoot over it** (the reviewer's sum; ours says 49). No sum here has that in it. So: keep cloths off the rail, stand the cooker level, and pour in the middle.

**What was wrong before,** first version: this page said that nothing ran over the front at 1 degree and about 1 ml over the left and rear. `spill.py` had a right rail of 3 mm; the files for the printer had 7. With the real rail about 23 ml went over above the mains inlet and 1.7 over the front.
It also said the two drains kept the water 2.6 mm under the sill. That took them to be endless; with the flow through a 7 mm tube worked out, half a litre in 15 s ran over the sill. And water on the jet plate could run off its rear edge, 3 mm short of the wall, onto the board below.

**Weak points that are left**

- Water can stand 2 to 3 mm high at an edge before it runs. If it does so at every overflow, up to 0.5 ml at 2 mm goes over above the inlet, which the gutter carries; at 3 mm 11.5 ml does, faster than the gutter carries it. Only the pour test can tell. **Lead the cord down from the inlet in a loop, so that drips fall off below it.**
- **Water that leaves by the coil's rear and left outlets is the usual way out once the glass has failed,** and it runs down the wall over the grilles below, where air blows out, onto the counter. It has touched the coil.
- **A GFCI is the only thing that could switch off then, and it is unproven here.** The current is rectified and at 20 to 60 kHz, and it may not trip on that. The cooker's own leakage does not trip it by our sum: two 2.2 nF capacitors to earth on the power board give 0.10 mA, 0.2 if the neutral is open, and the 15 V adapter up to about 0.25 (typical for its class; its sheet was not read); it trips at 4 to 6. High-frequency current from coil to shield is not in the sum. `../OPEN.md` R14.
- **All three drains end 5 mm above the counter.** A cloth or a mat under the cooker shuts all of them at once. Hard, bare counter only.
- Two drain pipes pass 2.2 mm beside the power board's low-voltage edge (3.3 V and its ground) and near the controller. The nearest mains, bus or coil copper is about 69 mm away, so their wall is no mains insulation. But one that leaks wets the electronics: hence the coating and the leak test in step 2.
- A drain hole can clog. Once a week, unplugged and cold, push a 5 mm plastic rod 20 mm up each of the three from below, no further: the coil is above.

**Cracked glass: pull the plug at the wall socket, not at the cooker, and do not carry on; if the counter is wet, switch the breaker off first.** Nothing in the cooker notices a crack or water inside.
Still weak: the 15 V jack in the right wall and the probe's jack in the front wall are open sockets, low voltage, below the edge. Keep a rubber plug in the probe's jack when it is not used. The mains inlet at the rear is not sprayproof with the cord in: put a low bead of silicone round its flange, on the wall only, 2 mm high at most, so that it does not reach the rail.

## Glass to order

**Vollrath 59500P5-1, two of them, $50.49 each at [WebstaurantStore](https://www.webstaurantstore.com/vollrath-59500p5-1-mirage-pro-ceramic-glass/92259500P51.html)** (read live 2026-12-23). It is the maker's own top for a 120 V, 1800 W induction range.

- **Size:** 11 x 10.8 in (279 x 274 mm) at [Parts Town](https://www.partstown.com/vollrath/vol59500p5-1), which had none in stock. **Thickness is not published.** The listed 748 g works out at 3.9 mm. Holes and printing are not mentioned.
- **Measure it before cutting the seat.** Reject it if it is under 3.8 mm or over 4.3 mm, drilled, or chipped at an edge. The seller may not take it back.
- **If it fails:** [Nisbets AW292](https://www.easyequipment.com/nisbets-essentials-ceramic-glass-aw292.html), 280 x 280 x 4 mm, made for an induction hob, £59.50, in stock in the UK; ask about export.
  Or [Capska](https://capska.com/en/glass-cut-to-measure/14403-neoceram-black-for-hob.html) in France, which cuts black NeoCeram for induction hobs in 4 mm, from €30; it does not say where it ships.
- **Last resort:** McMaster 84815K59, 305 x 305 x 5 mm glass-ceramic. It fits the seat, but its page says nothing of cooktops and gave no price.
- **Do not use** tempered or borosilicate glass, or stove-door ceramic: that [seller](https://www.fastreplacementglass.com/pyroceram-ceramic-glass-s6-pattern-cut.html) excludes cooktops. SCHOTT gives its [cooktop glass-ceramic](https://www.schott.com/en-gb/products/ceran/technical-details) a 700 °C shock limit and UL 858; a [glass maker's sheet](https://www.fireglass.com/resources/product-downloads/fact-sheets/doc/neoceram-fact-sheet.pdf) puts tempered glass at 220 °C.

| Rule | Value |
|---|---|
| Holes | none; the pan sensor presses up from below |
| Gap, winding top to glass | 4.6 mm, set by the seat. The centre lead crosses 3.6 mm above the winding, so never less |
| Between them | one 0.5 mm mica sheet against the glass, with a 34 mm hole round the pan sensor |
| Seat | 3.2 mm G10 strips, four of 290 x 20 mm laid like a pinwheel, then 1.6 mm silicone. The glass bears on 10 mm all round |
| Spill lip | deck 0.75 mm above a 4.0 mm glass (0.45 to 0.95 for 4.3 to 3.8), the rail 7 mm above that; joint filled with 500 °F silicone |
| Pans | base 250 mm or less, widest part 300 mm or less, centred |

**Glass alone is not the insulation.** One [NeoCeram data sheet](https://interglas.dk/images/varegrupper/glas-enkeltlag/datablade/Neoceram-datablad2011-03-09.pdf) shows its resistance falling a millionfold by 250 °C. The air gap and mica matter, and a cracked glass means switch off and stop.
My estimate of the 40 kHz current through the gap into a touched pan is a few milliamps. The reviewer must judge that (R3).

## Checks

`layout.py` (KiCad's Python, about 1 s): **all PASS**; `--break` makes it fail. It reads the board files and `../coil/interface.json`. The separation limits are R43's and my own, not a standard's.

Cooling is designed for 28 A in the coil. **All of it is estimated.** The parts are in `../bench-cooker/parts.csv`.

| What | Air | Result | Limit |
|---|---|---|---|
| Coil, 143 W | right fan, 8 CFM over the shield and through a G10 jet plate, 112 holes of 2.6 mm, none over the two live posts (`jet_plate.svg`, print at 1:1) | 95 °C; 120 °C if the jets are 40 % weaker; 123 °C if the parts are off by their tolerances as well, 127 allowed; 126 where no jet blows at the winding over a post. **These are means over the winding:** by a rough sum the inner section runs 9 °C hotter than that, 14 with weak jets, which makes about 135 and is over the limit (`../OPEN.md` H24) | 130 °C |
| Power board | the same fan: 16 CFM under the board, 15 over it, and 5 through a fast lane 26 mm wide under the transistors' copper. It leaves past relay K1 | hottest copper 90 °C (`board.txt`, s59 itself). With the transistors' leads: 8 °C to spare, on the older stage 55 board (`../heat-1800/lane.txt`) | 105 °C; 0 °C to spare |
| Heatsink | left fan, 43 CFM along the fins | 0.33 °C/W under the hottest device, 0.34 with a 45 % grille, 0.35 with a tenth less air (`sink.txt`) | 0.44 °C/W |

These are for a 35 °C kitchen (40 °C at the heatsink), with fans taken at 70 % of their catalogue line.

- **The heatsink limit is 0.44, not the 0.40 used before.** 0.40 was the figure for a 75 °C face. 0.44 is an 80 °C face, where the transistors reach 122 °C against an aim of 125 (`../one-board/cooling.txt`). With its grille only 45 % open it reaches 0.34.
- **An earlier sum claimed 0.40 with a smaller fan and no plate. It was wrong:** it left out how poorly heat spreads up a 5.6 mm base. That would have been about 0.49. `sink.py` is the reviewer's own model, with the change from smooth to turbulent air blended in: before, a 2 % drop in air made it jump.
- **Heatsink parts:** the 6 in version of the present one, cut to 77 x 133 mm, plus a 6 mm aluminium plate. The devices bolt to the plate, because tapped holes would break into fins, which stand 7.9 mm apart. `cut/sink_plate.dxf`. A 2 mm plate goes between it and the transistors (`cut/back_plate.dxf`), and the bar screws are M4 x 30 into two 3 mm dimples in the heatsink. It needs no brackets now: see below.
- **Heatsink mount:** four M4 x 30 screws come up through 8 mm holes in the base, with 2 mm of washers under each head, into its lowest fin, which lies flat 18 to 20 mm above the base; the next fin starts at 25.85, so a longer screw does not fit. A nut under the fin and one on it set height and tilt; wide washers let it float up to 2 mm sideways. Set the 4.5 mm gauge, clamp the transistors, then tighten. Drill the fin 4.5 mm at 17 and 116 mm from its front end, 19.6 and 52.6 mm behind the plate's face; the screws are earthed with it, 12 mm or more from the live boards.
- **Cutoffs** (yellow in the drawing): a thermostat on the heatsink above Q5, the one-shot cutoff above BR1, and a thermostat on the jet plate in the rear left corner, screwed down with nylon. The two lever connectors of its wires are clipped under the jet plate beside it, openings down, out of the way of spills. Part 8 checks their places and temperatures.
- **Its sensor reads about 5 °C low,** so the firmware stops at 77 °C read: 82 °C at the hottest device, its transistor at 125 °C. It was 80 °C before 2026-12-23.
- **Two fans since 2026-12-24, not five.** Both are [San Ace 9GA0812P1G61](https://products.sanyodenki.com/en/sanace/dc/dc-fan/9GA0812P1G61/), 80 x 38 mm: 100.6 CFM, 480 Pa, 1.2 A, 60 dBA at full speed. The sums are in `air.py`. The five-fan design blew hard over the whole board; only the transistors' copper needs that.
- **Speed.** Full at 28 A, about 68 % at 20 A, 35 % when idle (but full from switch-on to the first START, and after any trip, because the hardware latch then counts as a fault), full when the heatsink reads 65 °C, the coil nears its stop, or anything is unknown (`firmware/components/control/box_fans.h`). By the usual rule that is about 63 dBA for the pair at 28 A, 55 at 20 A, 48 at half speed and 40 at 35 %. **It was 85 %, then 95 %, on the older board's figures;** s59 has relay K1 and needs all of it, and the board has no sensor to ask for more air. **Estimates, in free air, not measured.** The firmware turns the wanted speed into duty by the maker's line, 2000 rpm at 0 % and 10500 at 100 %; before 2026-12-24 it sent the share itself, and "35 %" would have been 47 %.
- **The wall current counts too:** a pan that takes the full 15 A at a small coil current gets full speed too.
- **If a fan stops, heating ends.** The controller reads both. The limit follows the ordered speed, but climbs from 35 % to full in 8 s, so that a sound fan has time to speed up at START (a guess: time the real one). Under 80 % of it is no good reading, because at 80 % the board is close to its limit. Nor is over 12600 rpm: that is a loose lead. 5.5 s without a good reading, for any reason (fan, wire, fan chip or the program that reads it), counts as a stop; heating starts only on one from the last 2.5 s.
- **The lane is what the board depends on.** The dam's lip is one side, `lane_rail` the other, both 0.6 mm under the board. A leak there costs the copper about 1 °C for each 2 W/m²K lost. **The baffle shares the air out:** low slots let 9 cm² under the board, high ones and the fits 8 cm² over it, and only the lane's mouth is open. `box.py` measures both openings in the 3D model. A shelf on the cradle closes the gap at the board's right edge. All are printed, so they can be changed after measuring.
- **Relay K1 was the hottest place on s59, so its copper was widened** (2026-12-24, all four layers, before any order). The old copper came to 101 °C or more. `board.py` solves the air in the gap under the board as well: the left grille starts at x 210, so that air leaves past K1 at about 5 m/s, on paper. **That is the weak point:** the sum has friction but no inertia, and the lane's air really shoots straight on. At half that speed K1 is at 111 °C, over our 105 and under the board's 130. **The maker gives no contact figure at 15 A that this uses: 5 mΩ is a guess.** At 8 mΩ K1 is at 98 °C, at 10 it is 105. The first powered runs measure it: `../../../firmware/components/power/MAINS-S57.md` part 2. A scoop behind the heatsink that was to blow under K1 was drawn and dropped the same day: its review found that it leaked, and the copper does more.
- **The grilles should be 65 % open.** At 45 % s59's copper is at 91 °C and the older board's model has about 6 °C to spare. Measure the printed louvre before making all of them.
- **The jet plate is not optional.** Its air comes through `coil_duct`, from the fan's top 18 mm over the shield, and since 2026-12-26 also from the space below through a cut-out in the lining's front edge, into the skirt. The opening may come out 2.2 mm lower and narrower before the coil, with weak jets, passes 130 °C. The drains lose 1.2 CFM. **The old design was closer to its limit than this page said:** nobody had counted the air lost through its two open drain tubes. With it, weak jets gave 133 °C, not 129. The coil's air leaves by slots at the rear and the left.
- **The gap under the board is exactly 10 mm.** Guides lead the fans' air to the board's edge; a partition closes the front, one separates the heatsink's duct from the board, and one its outlet from the board's.
- Nothing may stand within 50 mm of the front, left or rear walls. Nothing breathes from below any more.

## Build order

1. Order the glass first and measure it: the deck's opening and the seat depend on it. Then the rest.
2. Glue the four walls into a ring on the base, square to 0.5 mm. Set the brass inserts with a soldering iron. Epoxy the nylon nuts for the post blocks under the lining, and the skirt to the shield with silicone. **Fences:** first lay the tray on its supports with both posts standing, slip a post block on each as a gauge, and mark round it. Then glue each `post_fence` to the lining with neutral-cure silicone (the kind that smells of vinegar can craze polycarbonate), a full bead inside and out, 2.9 mm clear of the block all round. No gap: a wet finger round it, then a lamp. **Drain pipes:** coat each inside with thin epoxy; when it is hard, hold a thumb on the nozzle, fill it with water and wait ten minutes. A damp outside: coat again. Then bed the flange in silicone on the lining, in the shield's hole, no higher than the shield, and fill the ring round it. Glue the seat strips under the deck, then tap their holes through the jet plate as the guide. The display is held by its solder joints to the panel and four silicone dabs under the deck; clean its window first, because it cannot come off again without a soldering iron.
3. **Top half.** **Set the coil's gap before gluing.** The spacer bars are 1 mm short on purpose. Lay the glass in its seat with no silicone, hang the jet plate on its screws with 1.0 mm of shims on the bars, and measure from jet plate to glass with the 1.6 mm of silicone allowed for: 13.0 to 13.2. Add or take shims, the same everywhere; both too high and too low can be put right. Then glue bars to jet plate, shims to bars, and shims to seat strips. **These bars are also the dam that keeps leaked water on the plate:** run the glue without a break, close the corners where two bars meet, and glue `rear_sill` and `air_duct` down along their whole length. Stick the 5 mm foam on the plate's rear edge and on the air duct's end: it must press on the walls when the top goes on. **Earthed strips:** bed `earth_strip_rear` in the sill's recess and `earth_strip_left` in the air duct's, on a thin film of silicone, flush with the floor and out over the foam; keep silicone off their tops. One M3 stainless screw each from above, a toothed washer and a push-on tab below. The rear lead is 200 mm, along the plate's underside, outside the skirt, to the shield's earth stud; the left one is 280 mm, straight down to the earth stud on the base. One lead to each strip, never two: a second would close a loop round the coil's field. **Meter from each strip to the inlet's earth pin at every assembly: under 0.1 ohm.** Shine a lamp along the edge: no light may come through but at the two outlets. `bar_left_*` and `seat_left` have no screws and are held by glue alone. Fit the coil with nylon screws. The coil sensor's sleeved lead lies in the former's slot (bed it in 200 °C silicone, tie it at the slot's mouth), leaves it into the ring-shaped gap and goes down through the 5 mm hole there, then along the jet plate's underside. Set the `sensor_dish` in the coil's eye, notch toward the front, foam disc in it, pan sensor and rim bead on the foam side by side, wires straight down the notch. The dish stands on the rim of the jet plate's middle hole, which is the later sprung sensor's: seal it there with silicone, the three open notch ends too. Seal every lead hole with silicone. Dab the mica to the glass. **Buttons:** drop them in from below before the panel goes on, then glue the silicone sheet into its pocket with silicone round its edge only, none under the buttons. Each button must be loose under the sheet by 0.25 mm or more, click, and come back. Glue the rails to the deck's top and edge, not to the walls: they lift off with the top. Fill their half-laps with silicone, wipe it flush, and keep the six openings clear down to the deck.
4. Cut every transistor lead to 3 mm below the power board before it goes in. Check the coil's gap once more, 13.0 to 13.2. **Check the mica does not touch the centre lead:** only 0.5 mm is planned there.
5. **Bottom half, in this order.** Cradle and lane rail; the dam (it passes under the heatsink's plate, so it cannot go in later); the power board on its standoffs; the heatsink on its four loose feet; clamp the transistors by `../bench-cooker/README.md`, tightening the feet from the open ends of the fins, the inner rear one through the window in the dam's rear wall, with a short, thin 7 mm spanner: capacitor C3 stands 48 mm behind the nut. Try it on the first print. Then close the window with polyimide tape (without it nothing gets hot; a little of the heatsink's air leaks through); only then hood, left fan, baffle (two nylon screws from below), duct and right fan, which close those ends. The controller. **Its 16-way cable J4** goes from the power board through the notch in the top of the cradle's wall between the two boards, then down to the controller, about 170 mm; the cable is 350. Close the notch round it with foam. Earth the heatsink. Then the tray: skirt sealed on the shield, coil duct bonded to the lining before it. The skirt's foam is 3 mm thick, squeezed to 2. Push the silicone pads over the posts, then the blocks, and tighten the blocks' screws last; the spanner for the post's flats must be thin, 7 mm, held about 13 degrees up over the fence. Clip the leads so that they hang lower than the lugs. Inside the skirt the supports get a silicone washer and a closed nylon cap nut each: four M3, two M4. Earth the shield on its own wire.
6. **Water tests, with the electrics out.** None of this has been done yet, and nothing is on mains in any of them. Boards, panel, sensors and the good coil stay out.
   **What stands in for them.** The tray rests on stacks that go through the power board, so a board must be there: plywood or acrylic, 1.6 mm +-0.1, 290 x 226.5, drilled from `../power-s59/board` printed 1:1, on the same standoffs. A 1.6 mm sheet for the controller. The two real brass posts, or dowels of 8.0 mm, screwed to the dummy board at J2 and J5. The practice coil (`../coil/BUILD.md`) with both its leads on the posts, clipped as in step 5, or the bare former with two leads of the same thickness. Three dummy sensor wires with their plugs, on the real way out through the skirt's notch, and a dummy J4 cable through the cradle's. The inlet screwed in and its flange sealed, with the real cord plugged in and lying in its loop; **its other end taped to the table, in no socket.** The two fans run on the bench supply; a fan that gets wet is thrown away.
   **Dry kitchen paper:** on the base, above all under both posts; on the dummy boards; on the lining round each post, inside the fences; on the three sensor plugs; behind each front fan; under the jet plate's rear edge; round the inlet inside, and on the cord's plug outside.
   **Cups:** one under each of the three drains and one under each of the two coil outlets, marked, the box raised on blocks for it. Write down what each caught, and how high the water stood when each drain began to run: **2 mm over the shield or less.** At 3 mm and one drain blocked nothing is left under the air inlet's sill.
   Use tap water with food colour. Each pour is half a litre in 15 s. **Pass: no paper wet.** Any wet paper: stop, find the way in, start again.
   - **a. Tray, top off.** Pour into it level, then with 6 mm under each side and each corner in turn, about 1 degree. Repeat with each drain plugged, then at 2 degrees (12 mm) with one plugged. The water must stay under the coil's air inlet and below the fences' tops, and every open drain must run. Fans off, then full.
   - **b. Box closed, glass sound.** Pour onto the glass in the same nine positions, with a 220 mm pan and without, fans off and then full. Nothing may come over the rail above the inlet or the front; water may leave only at the six openings. The cord's plug stays dry.
   - **c. Box closed, glass failed.** This is the one that the test before 2026-12-26 could not see, because it took the top off. In place of the glass set a 4 mm acrylic pane with a 5 mm hole every 50 mm, 16 mm in from its edge, so that they lie just inside the seat. Pour in the same nine positions, fans off and then full. Water may leave only by the drains and by the coil's two outlets. **With the fans full expect most of it at the outlets, not the drains.** All of it must wet the earthed strips on its way: look, and meter from the wet floor just outside each strip to earth. Look under the plate's rear edge first.
   - **d. Only when a to c pass:** b and c once more with 5 g of salt in each half litre.

   **Dry is not clear to power.** Salt stays when the water goes; it conducts when damp, and it corrodes. After the salt test take the box apart, rinse every part twice with clean water and once with distilled, and dry it. Look at each joint, insert, foam and washer: white marks, rinse again; foam and paper are thrown away. Anything electrical that got wet is replaced, not dried, fans and inlet included. Only then do the boards and the coil go in, and the insulation tests below must pass before any power.
   **The same rule holds for a real spill that got inside, or that may have:** pull the plug at the wall socket (breaker first if the counter is wet), wait 10 minutes, open it, look under the glass, on the plate and in the tray. Dry everywhere: close it and repeat the insulation tests. Anything wet: replace the electrical parts that were, clean the rest, repeat the insulation tests. Waiting a day proves nothing.
   **The insulation test is not complete:** its voltage and what counts as a pass are for the reviewer to set (`../OPEN.md` H15). Until they are, nothing is powered from the mains.
   Then load the glass with 15 kg, try every slot with a 3 mm rod, lock each fan in turn, then do the earth and insulation tests, with everything in place and dry, including power board to shield.
7. `BENCH-S57.md` with the top off, then the review, then mains.

## Not verified

- **Air is the biggest guess.** Each fan is taken as a straight line between its two catalogue figures, then 70 %. Measure them at first assembly, before the box is closed.
- The glass's thickness, flatness and holes. Every temperature and airflow figure. Strength of the plastic, and its fire rating (ask for UL 94).
- L1 is 41 mm at most (TDK 2012 sheet), within the 45 allowed.
- Hot air leaves at the rear, the coil's at about 70 °C at full power, and on the left. The fans draw at the front, so the noise is there too.
- **Cutting files are in `cut/`** (DXF, 1:1, seen from above): base, lining, shield, its cover, jet plate, and the rest. `cut.py` draws them from `layout.py`'s numbers and reads them back. **Do not order from them yet:** the total price is not agreed. An independent review on 2026-12-24 found the set would not have gone together (mirrored clamp bar, screws into the skirt, wrong lengths, no pan sensor holder); those are fixed.
- **Water:** `wet.py` reads the STEP and DXF files that go to the makers, and `box.py --check` measures every one of them against the drawing. Neither sees glue, foam or what a print really comes out as. The flow over the rail and through the drains is by textbook formulas, for a level sheet of water. Splashes, foam from a boil-over, sticky food in the drains, how well the glue and foam seal, and how long, are not in it.
- **The 3D files are in `step/` and `print/`:** `box.py` builds every part, places it with the boards and bought parts, and checks that no two overlap, that the top and then the tray lift straight off, that each print fits the printer, and that the louvres are at least 65 % open, as the cooling sums assume, seen square to their slats.
  It cannot see wires, plugs on the boards, glue, or how a print warps. J3 and F3 have no 3D model.
- The mains inlet needs 46 mm: 24 by its drawing, the rest allowed for plugs and wire bends.
- Prices: in `../bench-cooker/parts.csv`, most of them estimates. No shipping or tax.
