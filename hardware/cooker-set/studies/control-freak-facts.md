# Market check: the Control Freak, and three parts that hold up an order

2026-12-29. Public pages only. Nothing bought, asked for or measured by us. Every figure for our cooker is calculated.

## Result

1. **C5 and C6 are solved.** Buy **TDK B32676G1106K Z 1**, 10 uF 750 V: 18,689 at DigiKey today, $11.39. Same body and pitch. One condition: **the full-current trip test runs at 95 V at most, not 100.**
2. **Food probe:** no price exists for the GES21 in Pt1000. A buyable equal is testo-sensor.shop's 802410 with Pt1000 class A, from EUR 66.95.
3. **Bead:** its maker names a successor, 104NT-4-R025H42G. It reads 1.6 C low at 280 C on the old table, so it needs its own.
4. **PARITY.md has errors and missing rows** (table). The largest: Breville's probe control stops at **200 C**, not 300; and its Home model runs **programs of steps**, which ours does not.
5. **The published tests do not show +-1 C in the pan.** Owners measured errors of 10 to over 50 C with pans that do not sit flat. That is where ours could win, but our model has the same weakness.

## Job 1: the comparison, corrected

M = somebody measured it. C = claimed by the maker. S = seen only in a search result; the page refused us.

| Row | Control Freak | Ours, from our files | Verdict |
|---|---|---|---|
| Power | 1800 W (C) | 1754 W typical | near |
| Boiling | 6 quarts to 212 F in 32 min, Home (M) [1]; 1 quart in 5 min 1 s (M, S) [2]. That is about 990 and 1050 W into the water | 21 and 3.5 min at full power from the start and 85 % efficiency (assumed). **The first build first spends 3 to 7.5 min proving the pan is not empty** | **new row.** Ours could be faster later; the first build will not be on small amounts |
| Size | commercial 350 x 470 x 110; **Home 429 x 310 x 104 mm** (C) [3] | 367 x 399 x 122 | Home is smaller; PARITY compares only with the commercial one |
| Set temperature | 30 to 250 C in the book; Breville's and ChefSteps' pages say 25 to 250 (C) [4][5] | first build 30 to 100 as read | large gap |
| **Time at high heat** | over 246 C for 30 min it **pauses and asks** (C) [6] | no such row in PARITY | **new row** |
| Pan sensor | two NTCs on a spring through the glass, 20 readings a second (C) [5]; says when the rubber is broken or the tip is stuck down (C) [6] | S1 drawn: two platinum chips, 1.5 to 2.4 N, 0.3 to 1.2 s; not made | large until made |
| Holds within | +-1 C (C). A reviewer: within 1 to 2 F (M, not a full record) [7]. Water: within 2 F for an hour (M) [1]. 0.9 F low on average, but 32 F of swing in 15 min, on the probe (M, S) [8] | model: 15 under to 9 over at 230 C with the safety checks | medium. PARITY should not treat +-1 C as shown |
| Overshoot | "To avoid overshoot, use slow" (C) [6]. Pan set 300 F, over 400 F by infrared while the screen said 280 (M, owner) [9]; aluminium non-stick overshoots clearly (M) [10] | probe control at most 2.1 C over in the model | **new row** |
| Evenness | centre to 114 mm out, at 350 F: 11 F at best, 23 to 46 clad, 68 to 88 cast iron (M) [10] | no figure of the same kind | **new row.** Mostly the pan, not the cooker |
| After cold food | not found | not compared | unknown |
| Low heat | at 100 C on the probe it switches between boiling and not, water at 98.8 to 99 C (M, reader) [7] | does not hold 60 to 90 C: 2 to 41 under after an hour | ours worse now |
| Food probe | control only to **200 C / 392 F**; choice of water or oil; saved alarms (C) [6]. Spare probe $41.95 [11] | control written; probe to 250 C, not bought | **PARITY wrong:** "0 to 300 and it can control the heat" |
| Heating speed | 4 steps in the GMC850 book, 3 in the CMC850 card, 3 on Home (C) [6] | 3 to 10 | ours finer |
| Timer | 5 s to 72 h, up or down; starts at once, at temperature, **or when you say the food is in** (C) [6] | 72 h, starts at temperature | two small gaps: count up, and start by hand |
| Keep warm | 60 C, **stops after 4 h** (C) [6] | 65 C; a cook with no timer stops after 4 h untouched (`state_handlers.c`). Whether that covers keep warm too I did not check | near |
| Endings | continue, stop, keep warm, repeat; Home's book lists no repeat (C) [6] | all four | same |
| Stored settings | commercial: many, with names, copied by USB. Home: with names, plus guides for foods (C) [6] | five, by number | **new row:** no names |
| Programs of steps | **Home yes, commercial no** [6][7] | the engine is there (`profiles.h`, 5 steps, called by the state machine), **but no button starts it:** nothing in the program calls `state_machine_start_profile` | **gap PARITY misses** |
| Pan it takes | base from 14 cm (US), even heat to 26 cm; flat; "sensor will not work" on hollow or domed bases (C) [6] | 180 mm and up | **ours worse, new row** |
| Water | IPX3 | never wetted | large |
| Noise | **about 52 dB at the ear, 60 beside it,** phone app, Home (M, owner) [9]; 62.4 dB at most (M, S) [8] | 63 dBA at full by rule | PARITY says "not published": two rough figures exist |
| Weight | Home 15 lb (M) [1]; commercial about 25 lb (press) [12] | not found in our files | **new row** |
| Price | $1,499.95 commercial [4]; about $1,200 to 1,500 across shops | four boards alone $1,905 to 2,445 for five sets, two assembled | ours worse for one piece |
| Repair | UK dealer lists parts: top with sensor GBP 540, supply board GBP 390, sensor GBP 42 (out), fans GBP 42 each (out) [13]; the book sends you to a service centre | all drawings ours | ours better |
| Certified | UL, NSF | none | large |

Teardown, coil data, power transistors: **not found.** The parts list [13] shows only that it has a 120 V supply board, a control board, one coil and two blowers, one for the heatsink and one for the coil.

## What owners complain about

My order, from a few dozen posts and reviews, not a count. I found no survey of failures after a year; two owners at Home Depot are content after one and "several" years (S).

| | Complaint | Ours | Why |
|---|---|---|---|
| 1 | Price [3][9][14] | **worse** | OPEN.md T3 |
| 2 | Big and heavy [7][12][14] | **same** | 367 x 399 x 122: 11 % less floor area than the commercial one, 10 % more than Home. Our weight is not worked out |
| 3 | Wrong temperature and overshoot with light, clad or hollow pans [9][10] | **same at best, not proven** | same principle. PARITY Q5: a pan 0.1 to 0.5 mm off the tip is mostly not noticed and reaches 264 to 318 C. Our rim bead is a second opinion theirs does not seem to have. Our spring pushes 1.5 to 2.4 N; I found no published force for theirs |
| 4 | Pan not recognised, errors [9][14] | **worse on small pans** | we ask for 180 mm, they for 140. H2: 98 to 99 % of suitable pans |
| 5 | Fan noise, hum, clicking [9] | **same or worse** | 63 dBA at full, and full from switch-on to the first START |

Also seen: the rubber round their sensor melts after more than 10 min at top heat (S, one owner, still working after 2 years). Our ring is RTV106, meant for 260 C; its oven test is not done. **That test matters: this is how theirs ages.**

## The six questions

| | Answer |
|---|---|
| Programs of steps | Home: yes, "multi-step preset". Commercial: no, one step under a name |
| Power cap in watts or amps | not found; only the speed steps |
| Learns a pan | not found |
| Cook history | not found; elapsed time, and a list of errors for service |
| App | not found; press says the web guide does not connect to it [12] |
| Network | not found; one owner says none [9]. Commercial has USB for programs and updates. The book forbids remote control |

**One change worth making: programs of steps.** Half is written; it needs a way to enter and start them. Software only; every pan check must stay in charge under it, and that needs its own test. Then named memories. Not worth it: an app; a smaller minimum pan now, since the coil and the pan guards are set for 180 mm.

## Job 2a: C5 and C6

**Job on the board:** both straight across the rectified mains. Not a smoothing pair: the bus falls to nearly zero 120 times a second. They feed the bridge.

| | Needed | 9 uF TDK, fitted | **10 uF TDK, chosen** | 12 uF KEMET, fallback |
|---|---|---|---|---|
| Ripple each, 28 A at 30 / 45 / 60 deg lag | 9.6 / 11.9 / 13.8 A | 19.5 A at 70 C, 10 kHz | not read again; our notes: 28 A only up to 80.8 C around it (9 uF: 80.1) | 18.1 A at 70 C, 10 kHz |
| Lasting voltage | 288 V | 570 at 105 C | 570 | 850 |
| Instant, no clamp | 512 V | 0.90 of that | 0.90 | 0.60 |
| Pulse, relay K1 welded, stiff mains | - | 41 % | **39 %** | **149 %: fails** |
| Trip test, highest bus | - | 100 V | **95 V** | 75 V and a new 0.75 uH coil |
| Current reading (`wall_wave`) | pass | pass | pass | pass |
| Soft start | - | 4.8 A | 4.8 A | 4.8 A |

- The 10 uF also lowers the bus peak in a fault slightly, since the same energy goes into more capacitance.
- "Z 1": DigiKey's own forum says the ending may be a [factory code](https://forum.digikey.com/t/epcos-tdk-film-capacitor-n1-suffix/35918). So it is very likely the catalogue part. **On arrival: four pins, 20.3 x 37.5 mm, "750" printed on it.**
- The 850 A pulse figure assumes the same 85 V/us as the 9 uF.
- KEMET's 12 uF is the only other fit I could prove from a maker's sheet: 15 left, and only for boards JLCPCB assembles. Use it only if TDK fails, and only after the reviewer accepts its small pulse rating.
- Turned down: TDK B32776 10 uF (pin pairs not shown to match, twice the resistance); TDK 8 uF and WIMA 10 uF (20 mm bodies cannot have pins 20.3 apart); KEMET 30 uF (allowed swing 160 V, ours is 187 to 198); Faratronic and Vishay (no sheet read).

**One question on the part already fitted.** Our ledger reads TDK's 150 V limit on the alternating voltage as either side of the mean; we have 119 to 126. KEMET states the like limit peak to peak. If TDK means that too, we have 187 to 198 V against 150, with 9 or 10 uF alike. TDK's site refused me, so **somebody should open the sheet and read that line before the order.**

## Job 2b: probe

- The GES21's standard Pt1000 article with BNC (481765) is **class B**, not A as asked. No shop shows a price. EUR 73 net is for the thermocouple version.
- **Chosen: testo-sensor.shop 802410,** options Pt1000 class A, PFA cable. Tip to 300 C, cable to 260, PTFE handle, IP65, over 100 MOhm at 100 V. Loose wire ends: it needs a BNC plug.
- Weak points: 4 mm tip against 3, so slower; handle's limit, food-contact paper and shipping to the US not stated.
- **Neither maker proves tip-to-wire insulation at mains voltage.** 100 MOhm at 100 V is a quality figure, not protection. The cooker's own isolation must do that work.

## Job 2c: bead

[ATC Semitec](https://atcsemitec.co.uk/gt-2-glass-thermistors.html) says NT-4 replaces GT-2. Same 100 k, B 4267, up to 300 C; bead 1.25 mm. Read with the old table: right to 0.1 C up to 100 C, 0.7 low at 200, 1.1 at 240, 1.6 at 280 (`ntc.txt`).
**Low is the unsafe side,** so choose: buy ten 104GT-2 now while Mouser has them (no change at all: **my choice**), or NT-4 with its own table in the program and the trip sums done again. Never mix the two.

## What needs the owner or the reviewer

1. Buy C5 and C6 as 10 uF, and lower the trip test to 95 V in TRIP-TEST.md. This is a tightening.
2. Read TDK's line on alternating voltage.
3. **Loosens a protection, not decided here:** the KEMET fallback (pulse rating); NT-4 beads on the old table.

## Not proven, not done

- TDK's sheet was not read by me. After its site returned 403, a batch download of capacitor sheets, some from other sites, **was refused by the permission system, and I did not go round it.** TDK ratings come from our ledger (2026-10-15).
- The ripple sum is my own and leaves out the four 0.1 uF parts; 10 % uneven sharing is assumed. No case temperature was worked out in the box.
- Refused or silent, not worked round: Mouser, TDK, TTI, Octopart, TrustedParts, manualslib, Manuals+, thebarbecuelab, Home Depot reviews, jaimecarrillo.com, Amazon questions, RS Ireland, Filastruder, Partsbuilt, Micro-Semiconductor (human check).
- Three forum or blog sites (eGullet, Hungry Onion, Absurdly Optimized) ask robots like me to stay away. I had loaded a page from each before reading that; none is used here.
- Which model was tested for [2] and [8] is not certain. Phone-app noise figures are rough.

## Files

`parts.csv` stock with dates. `jlc_stock.py`, `c5c6.py`, `ntc.py`, `boil.py`: run with python3, answers in the .txt of the same name. `trip_shot_*`, `inrush_*`, `wall/`: copies of our own checks with 10 and 12 uF, and how they were made.

## Sources

[1] [Yahoo test of 11](https://www.yahoo.com/lifestyle/tested-11-portable-induction-cooktops-191400053.html) ·
[2] [Futurism](https://futurism.com/breville-control-freak-review) (search result; the page now shows something else) ·
[3] [Sizzle and Sear, Home against original](https://www.sizzleandsear.com/article/breville-control-freak-home-by-chefsteps-precision-for-home-cooks/) ·
[4] [Breville CMC850](https://www.breville.com/en-us/product/cmc850) ·
[5] [ChefSteps, Home](https://www.chefsteps.com/landing/control-freak-home) ·
[6] books, read whole: [GMC850](https://assets.sageappliances.com/CMC850/GMC850BSS_UKM_IB_A22_LR.pdf), [BMC800 Home](https://assets.breville.com/BMC800/BMC800_USCM_IB_K24_LR.pdf), [CMC850 safety](https://assets.breville.com/CMC850/CMC850BSS_USC_IB_B24_LR.pdf), [CMC850 quick start](https://assets.breville.com/CMC850/CMC850BSS_USC_QS_SA_A22_LR.pdf). The full US CMC850 book was not found; the GMC850 is its 240 V sister ·
[7] [Sizzle and Sear review and readers](https://www.sizzleandsear.com/equipment-reviews/review-breville-polyscience-control-freak-induction-cooker/) ·
[8] [The Barbecue Lab](https://thebarbecuelab.com/best-induction-burner/) (search result; page refused) ·
[9] [ChefSteps owners](https://community.chefsteps.com/discussion/13655/new-the-control-freak-home-its-here) ·
[10] [Sizzle and Sear pan test](https://www.sizzleandsear.com/article/best-cookware-for-even-heating-in-depth-testing-analysis/) ·
[11] [Breville probe](https://www.breville.com/en-us/product/sp0011313) ·
[12] [Engadget](https://www.engadget.com/breville-polyscience-control-freak-cooktop-review-153039948.html) ·
[13] [Sous Vide Tools parts](https://www.sousvidetools.com/spare-part-s/the-control-freaktm-induction-hob-spare-parts-accessories) ·
[14] [ShopSavvy summary](https://shopsavvy.com/reviews-tldr/breville-control-freak-induction-cooktop)
