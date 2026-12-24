# Box and glass for the first cooker

2026-12-23. **Designed and checked on paper, not built. A qualified person must approve it before mains. Nothing here claims compliance.**

![Plan and side view](layout.svg)

## Decision

**Stacked: the boards go under the coil.** 399 x 462 mm and 123 mm tall with its feet. The Control Freak it is measured against is 350 x 470 x 110.
A fresh reviewer found the first stacked version short of air and insulation; this is the redrawn one.

| From the bottom | Made of | Why |
|---|---|---|
| Base | 3.2 mm G10, nylon screws; seven windows with G10 covers | live leads end 7 mm above it, so no metal there. The windows are `BENCH-S57.md`'s |
| Boards | power board at the back, controller in front of it | |
| Lining | 1.5 mm polycarbonate, one piece, 16 mm wider than the shield all round | insulates the shield from the live parts and guides the board's air |
| **Shield** | 1.5 mm aluminium, earthed | keeps the coil's field off the boards |
| Air space, 18 mm | closed all round | the coil fan fills it; the air leaves up through the jet plate |
| Jet plate, coil, glass | G10, then as below | |
| Deck round the glass | fibre-cement board, sealed, with a 3 mm rail round its edge | hot pans hang over it. No metal: it is close to the winding |
| Walls | 4.7 mm polycarbonate | |

**The shield and lining stay on the box. The top (glass, deck, coil, jet plate) lifts off by itself.** Order: unplug the sensors, lift the top on its slack leads (300 and 430 mm; 210 and 270 are needed)
and stand it beside the box, take the G10 covers off the lead opening and the J5 hole, then undo J2 and J5 with a screwdriver through them. When it is back, clip the slack under the jet plate with nylon, never on the shield.

**Why the shield is safe for the coil** (`stack_field.txt`, the coil study's own solver, 20 s): 21 mm under the ferrite it leaves 84.9 µH, against the 84.6 µH the coil was designed for; as small as its shortest side, 85.4.
With the heatsink taken as a full ring of metal at 145 mm, the worst is 82.1 µH; it really covers a seventh. The shield takes 2 W with a pan on and up to 11 W without.
The field under it is 0.16 mT at most, and 0.48 mT below its nearest edge.

- **Both coil leads go through one opening.** In separate holes the metal between them would heat.
- **Not solved:** the opening, the J5 and fan holes, the corner cut out for the heatsink, and how much the board's current sensor T1 picks up. Check T1 against a clamp meter with the coil in place.

**Spills.** The deck holds about 0.7 litre behind its rail: 0.15 in the glass recess, the rest above. Past that it runs off one notch at the front, between panel and knob, where the wall has no openings.
Side and rear grilles are louvres facing down. The coil's air outlet starts 3 mm above the jet plate, and the lead opening and coil fan hole have 10 mm collars. **This is a design, not a tested rating.**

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
| Between them | one 0.5 mm mica sheet against the glass, cut round the pan sensor (32 mm at most) |
| Seat | 3.2 mm G10 strips, four of 290 x 20 mm laid like a pinwheel, then 1.6 mm silicone. The glass bears on 10 mm all round |
| Spill lip | deck 2 mm above the glass, joint filled with 500 °F silicone |
| Pans | base 250 mm or less, widest part 300 mm or less, centred |

**Glass alone is not the insulation.** One [NeoCeram data sheet](https://interglas.dk/images/varegrupper/glas-enkeltlag/datablade/Neoceram-datablad2011-03-09.pdf) shows its resistance falling a millionfold by 250 °C. The air gap and mica matter, and a cracked glass means switch off and stop.
My estimate of the 40 kHz current through the gap into a touched pan is a few milliamps. The reviewer must judge that (R3).

## Checks

`layout.py` (KiCad's Python, about 1 s): **all PASS**; `--break` makes it fail. It reads the board files and `../coil/interface.json`. The separation limits are R43's and my own, not a standard's.

Cooling is designed for 28 A in the coil. **All of it is estimated.** The parts are in `../bench-cooker/parts.csv`.

| What | Air | Result | Limit |
|---|---|---|---|
| Coil, 143 W | Sunon GF80251B1 through a G10 jet plate, 111 holes of 3 mm (`jet_plate.svg`, print at 1:1) | 97 °C, or 124 °C if the jets are 40 % weaker | 130 °C |
| Power board | three Delta PFB0612EHE-F00 side by side, wholly under the lining: 30 CFM through the 10 mm gap underneath, 69 CFM over the board | 26 to 41 W/m²K in air near 41 °C | 20 (`../heat-1800/result.txt`) |
| Heatsink | a fourth one, along the fins | about 0.40 °C/W. The same sums give 0.19 for the old heatsink where its maker states 0.12, so they read high | 0.40 °C/W |

These are for a 35 °C kitchen; the version before used 30.

- **[Delta PFB0612EHE-F00](https://www.digikey.com/en/products/detail/delta-electronics/PFB0612EHE-F00/5799813):** 50.4 CFM, 300 Pa, 0.63 A, 54 dBA, $25.40, 1,950 in stock (read 2026-12-23). **Four of them are loud:** roughly 60 dBA together.
- **One board fan can stop** and the other two still give 21 where 20 is needed, if no air is lost back through the dead one. The outer two have their speed read; the middle one does not.
- **Heatsink:** the 6 in version of the present one, cut to 77 x 133 mm so its fins lie along the air. Its face is unchanged, its end brackets are not: they need a new drawing.
- **The jet plate is not optional,** and neither is the strong coil fan.
- **The gap under the board is exactly 10 mm.** Less chokes it, more slows the air. Guides lead the fans' air to the board's edge; a partition closes the front, one separates the heatsink's duct from the board, and one its outlet from the board's.
- **Keep the grilles 65 % open.** Nothing may stand within 50 mm of the left, right or rear walls, nor under the box: the coil fan breathes from below.

## Build order

1. Order glass, mica, G10 and sheet. Dry-fit the boards on a full-size print of the plan.
2. When the glass arrives, measure it. Then draw and order the base, lining and shield.
3. Drill the jet plate. Fit the coil with nylon screws; seal the lead and sensor holes.
4. Set the seat with a 13 mm gauge from jet plate to glass. Check the mica does not touch the centre lead.
5. Fit boards, partitions, fans, lining and shield in the base. Earth the heatsink and the shield, each on its own wire.
6. Before power: load the glass with 15 kg, pour 1 litre over it and look for water inside, try every slot with a 3 mm rod, then do the earth and insulation tests, including power board to shield.
7. `BENCH-S57.md` with the top off, then the review, then mains.

## Not verified

- **Air is the biggest guess.** Each fan is taken as a straight line between its two catalogue figures, then 70 %. Measure them at first assembly, before the box is closed.
- The glass's thickness, flatness and holes. Every temperature and airflow figure. Strength of the plastic, and its fire rating (ask for UL 94).
- L1 is 41 mm at most (TDK 2012 sheet), within the 45 allowed.
- Hot air leaves the coil on the right, about 65 °C at full power, above the board's own outlet.
- The base, lining, shield, louvres and heatsink brackets have no drawings yet. The mains inlet's depth (34 mm) is a guess.
- Prices: in `../bench-cooker/parts.csv`, most of them estimates. No shipping or tax.
