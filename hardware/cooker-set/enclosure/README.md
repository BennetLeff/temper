# Box and glass for the first cooker

2026-12-23. **Designed and checked on paper, not built. A qualified person must approve it before mains. Nothing here claims compliance.**

![Plan and side view](layout.svg)

## Decision

**Stacked: the boards go under the coil.** 399 x 501 mm and 121 mm tall with its feet. The Control Freak it is measured against is 350 x 470 x 110. The first version laid everything side by side on 570 x 725 mm.

| From the bottom | Made of | Why |
|---|---|---|
| Base | 2.5 mm aluminium, earthed, under a 1.5 mm G10 liner; seven windows with a cover plate | earthed metal around the live board; the windows are `BENCH-S57.md`'s |
| Boards | power board at the back, controller in front of it | |
| **Shield** | 1.5 mm aluminium, earthed, lined underneath with 1.5 mm polycarbonate | keeps the coil's field off the boards, and is the roof that guides the board's air |
| Air space, 18 mm | closed all round | the coil fan fills it; the air leaves up through the jet plate |
| Jet plate, coil, glass | G10, then as before | |
| Deck round the glass | fibre-cement board, sealed | hot pans hang over it. No metal: it is close to the winding |
| Walls | 4.7 mm polycarbonate | |

The top (glass, deck, coil, jet plate, shield) lifts off as one piece once J2, J5 and the sensor plugs are undone. **Low-voltage tests are done with it off.**

**Why the shield is safe for the coil** (`stack_field.txt`, the coil study's own solver, 20 s): 21 mm under the ferrite it leaves 84.9 µH, against the 84.6 µH the coil was designed for.
With the heatsink taken as a full ring of metal at 145 mm, the worst is 82.1 µH; it really covers a seventh. The shield takes 2 W with a pan on and 9 W without. The field at the board is 0.09 mT at most.

- **Both coil leads go through one opening.** In separate holes the metal between them would heat.
- **Not solved:** the opening itself, the fan's hole, and how much the board's current sensor T1 picks up. Check T1 against a clamp meter with the coil in place.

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
| Spill lip | deck edge 2 mm above the glass, joint filled with 500 °F silicone |
| Pans | base 250 mm or less, widest part 300 mm or less, centred |

**Glass alone is not the insulation.** One [NeoCeram data sheet](https://interglas.dk/images/varegrupper/glas-enkeltlag/datablade/Neoceram-datablad2011-03-09.pdf) shows its resistance falling a millionfold by 250 °C. The air gap and mica matter, and a cracked glass means switch off and stop.
My estimate of the 40 kHz current through the gap into a touched pan is a few milliamps. The reviewer must judge that (R3).

## Checks

`layout.py` (KiCad's Python, about 1 s): **all PASS**; `--break` makes it fail. It reads the board files and `../coil/interface.json`. The separation limits are R43's and my own, not a standard's.

Cooling is designed for 28 A in the coil. **All of it is estimated.** The parts are in `../bench-cooker/parts.csv`.

| What | Air | Result | Limit |
|---|---|---|---|
| Coil, 143 W | Sunon GF80251B1 through a G10 jet plate, 111 holes of 3 mm (`jet_plate.svg`, print at 1:1) | 90 °C, or 118 °C if the jets are 40 % weaker | 130 °C |
| Power board | Delta FFB0912EHE-F00: 23 CFM through a 10 mm gap underneath, 52 CFM under the shield, 50 mm above the board | 20 to 34 W/m²K in air near 36 °C | 19 is the least that passes at 40 °C air, with nothing to spare; 20 leaves 2.5 °C (`../heat-1800/result.txt`) |
| Heatsink | Arctic P9 Max through a short printed hood | about 0.27 °C/W | 0.40 °C/W |

- **The jet plate is not optional,** and neither is the strong coil fan: the quieter Arctic P8 Max would leave 138 °C with weak jets.
- **The board has the least margin:** 20 against 19 at the cautious end. Its fan is 92 mm across and the board 190 mm, 30 mm apart, so the air may not spread evenly: measure it at both ends before the box is closed.
- **[Delta FFB0912EHE-F00](https://www.delta-fan.com/products/FFB0912EHE-F00.html):** 110 CFM, 166 Pa, 1.00 A, with a speed wire. A 120 mm fan no longer fits. Stock not confirmed.
- **The gap under the board is exactly 10 mm.** Less chokes it, more slows the air. A partition closes the front, and one more keeps the heatsink fan's air apart from the board's outlet at the rear.
- **Keep the grilles 65 % open.** Nothing may stand within 50 mm of the left, right or rear walls, nor under the box: the coil fan breathes from below.

## Build order

1. Order glass, mica, G10 and sheet. Dry-fit the boards on a full-size print of the plan.
2. When the glass arrives, measure it. Then draw and order the base and the shield.
3. Drill the jet plate. Fit the coil with nylon screws; seal the lead and sensor holes.
4. Set the seat with a 13 mm gauge from jet plate to glass. Check the mica does not touch the centre lead.
5. Fit boards, partitions and fans in the base. Earth the base and the shield, each on its own wire.
6. Before power: load the glass with 15 kg, pour 1 litre over it and look for water inside, try every slot with a 3 mm rod, then do the earth and insulation tests.
7. `BENCH-S57.md` with the top off, then the review, then mains.

## Not verified

- **Air is the biggest guess.** Each fan is taken as a straight line between its two catalogue figures, then 70 %. Measure all three at first assembly, before the box is closed.
- The glass's thickness, flatness and holes. Every temperature and airflow figure. Strength of the plastic, and its fire rating (ask for UL 94).
- L1 is 41 mm at most (TDK 2012 sheet), within the 45 allowed.
- Hot air leaves the coil on the right, about 65 °C at full power, above the board's own outlet.
- The base and shield have no cutting drawings yet.
- Prices: in `../bench-cooker/parts.csv`, about $536 for the box, of which $175 was read on live pages. No shipping or tax.
