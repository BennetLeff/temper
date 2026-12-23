# Box and glass for the first cooker

2026-12-23. **Designed and checked on paper, not built. A qualified person must approve it before mains. Nothing here claims compliance.**

![Plan and side view](layout.svg)

## Decision

**Build the bench cooker as a closed box. Do not use R43 yet.** Base 595 x 680 mm, glass 103 mm above it, everything live behind walls that need a tool to open.
It needs plywood, sheet plastic and a drill, and it fits today's boards. The firmware still limits it to boiling and simmering (100 °C target): no oil, no frying, no aluminium pans.

| Part of the box | Made of | Why |
|---|---|---|
| Base | 18 mm birch, 6.4 mm cement board on top, a screwed plate underneath | cement board does not burn; the plate closes the seven test windows of `BENCH-S57.md` |
| Tall bay (rear) | 4.7 mm polycarbonate on wooden posts | power and capacitor boards, soft start, heatsink, two fans |
| Controls bay (front left) | the same, separate from the tall bay | low voltage only; the lid is cut for the display, buttons and knob |
| Hob (front right) | 12 mm birch lined with cement board | the coil allows no metal within 158 mm of its centre |

R43 would need: a place for the capacitor board and the soft start (it has neither), the controller and display overlap fixed, its 218-line parts list and sheet metal quoted (never sent), and drilled glass with the custom sensor.
It would also have to be checked against the new power board.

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
| Seat | 3.2 mm G10 strips, four of 290 x 36.4 mm laid like a pinwheel, then 1.6 mm silicone. The glass bears on 10 mm all round and never touches wood |
| Spill lip | hardwood trim, 2 mm above the glass, joint filled with 500 °F silicone, 15 mm overhang past the wall |
| Pans | base 250 mm or less, widest part 300 mm or less, centred |

**Glass alone is not the insulation.** One [NeoCeram data sheet](https://interglas.dk/images/varegrupper/glas-enkeltlag/datablade/Neoceram-datablad2011-03-09.pdf) shows its resistance falling a millionfold by 250 °C. The air gap and mica matter, and a cracked glass means switch off and stop.
My estimate of the 40 kHz current through the gap into a touched pan is a few milliamps. The reviewer must judge that (R3).

## Checks

`layout.py` (KiCad's Python, about 1 s): **all PASS**; `--break` makes it fail. It reads the board files and `../coil/interface.json`. The separation limits are R43's and my own, not a standard's.

- **The coil needs a jet plate.** The bench plan, a fan blowing under the coil, falls about ten times short at 105 W. A G10 plate under the former with 111 holes of 3 mm (`jet_plate.svg`, print at 1:1) aims the air at the winding: 86 °C estimated, 111 °C if the jets are 40 % weaker. The limit is 130 °C. The same 80 mm fan does it.
- **The power board needs a roof** 75 mm above the base to keep the fan's air on it: about 31 W/m²K on top, against 20 wanted.
- **Settle this before cutting the base: underneath the power board is not solved:** 7 to 11 W/m²K estimated against 17 wanted. Hold at 17.5 A until the capacitors have been measured.

## Build order

1. Order glass, mica, G10 and sheet. Dry-fit the boards on a full-size print of the plan.
2. When the glass arrives, measure it. Cut the base, its windows and the hob walls.
3. Drill the jet plate. Fit the coil with nylon screws; seal the lead and sensor holes.
4. Set the seat with a 13 mm gauge from jet plate to glass. Check the mica does not touch the centre lead.
5. Fit boards, partitions, roof and fans. The coil and sensor leads leave the hob on opposite sides.
6. Before power: load the glass with 15 kg, pour 1 litre over it and look for water inside, try every slot with a 3 mm rod, then do the earth and insulation tests.
7. `BENCH-S57.md`, then the review, then mains.

## Not verified

- **Coil cooling is probably optimistic.** It assumes a straight fan curve; a second look gives 7 to 8 CFM through the jets and 26 to 32 °C of air rise at 105 W. Measure the air at first assembly, before the box is closed.
- The glass's thickness, flatness and holes. Every temperature and airflow figure. Strength of the plastic, and its fire rating (ask for UL 94).
- Heights of the capacitor board and the soft start as built. L1 is 41 mm at most (TDK 2012 sheet), within the 45 allowed.
- Hot air leaves the hob at the front and right, about 65 °C at full power. The front slots may need moving.
- Prices: in `../bench-cooker/parts.csv`, about $536 for the box, of which $175 was read on live pages. No shipping or tax.
