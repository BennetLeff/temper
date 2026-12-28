# The hole's edge: who grinds it, and how

2026-12-28. **Nothing here is measured.** Marks: [read page] opened by me; [search] seen only in a search summary, page not opened; [calculated]; [guess]. Scripts: `options.py` -> `options.txt`, which uses `../glass-hole-strength` read only. Nobody was contacted, nothing bought.

## Recommendation

**Buy the plates from the glass shop with the hole cut small, 5/8 in (15.9 mm), and grind it out at home to 18.2 mm, wet, through 220, 400 and 600 grit, then polish it.** Break five test pieces ground the same way before touching a good plate. Ask two US grinding shops for a price meanwhile: the same blanks serve them.

- **600 grit is not enough.** At 133 MPa it breaks in 10 to 100 % of single drops [calculated]. Polishing after it is the only cheap step that changes this: 0.3 to 17 %, with the low end of its strength a guess.
- **Cost:** tools about $160 (table below). Glass has no public price; $450 to 800 for three plates and six pieces [guess].
- **Time:** one to two weeks for the glass [guess], then about three days of the owner's work [guess].
- **What decides it:** the five broken pieces, then one plate dropped on in its real seat.
- **If the pieces fail, or a shop quotes less than about $400:** send the blanks out.

| Slow test on five pieces (support ring 100, load ring 40) [calculated] | Then |
|---|---|
| lowest 126 kg (100 MPa) or more, and middle 174 kg (138 MPa) or more | grind the plates; about 1 in 10 would still break in one standard drop, at the worst corner |
| lowest 88 to 126 kg | usable only as a plate that a 150 mm drop may break; proof-load each at 77 kg, as in `../glass-hole-strength/odds.txt` |
| lowest under 88 kg | do not fit; send the blanks to a grinding shop |

A good result does not make the plate pass a standard. A broken plate still has to be safe: water, live coil, plug out.

## 1. Shops

No shop was found that says in writing all of: black cooktop glass-ceramic, one piece, customer's own plate, fine-ground hole.

| Shop | One piece? | Customer's plate? | Glass-ceramic, holes | Open |
|---|---|---|---|---|
| [Instavoxel](https://www.instavoxel.com/cnc-machining/zerodur/), Quincy MA | "No Minimum Order Quantity" ([home page](https://www.instavoxel.com/)) | "customer-supplied materials" | Zerodur; precision holes, edge chamfering | who does the work and where; grit; price |
| [Insaco](https://www.insaco.com/faq/), Quakertown PA | "welcomes small lot or even single piece orders" | not stated; "we don't produce any materials" and buys them in | [Zerodur, diamond grinding](https://www.insaco.com/glass-ceramics/) | plate size, customer's plate, price |
| [Swift Glass](https://www.swiftglass.com/glass-drilling), Elmira NY | "small, single unit projects" | not stated | diamond drilling to 0.75 in, +-0.01 in; works [NEXTREMA](https://swiftglass.com/?p=3640) and ROBAX; [edges](https://swiftglass.com/edge-grinding-polishing) chamfered or polished | whether inside a hole; black cooktop glass |
| [Abrisa](https://abrisatechnologies.com/glass-fabrication/machining/), California | not stated | not stated | hole edges "seamed on the inside dimensions to improve inside edge quality" | glass-ceramic, minimum |
| [S.I. Howard Glass](https://www.howardglass.com/capabilities/cnc-machining/), Worcester MA | not stated | not stated | CNC, holes, bevels, parts to 48 x 18 in; lists ROBAX | minimum |
| [UQG Optics](https://www.uqgoptics.com/grinding-cutting/), apparently UK | "one-off" | "customer-supplied components" | precision grinding, drilling | glass-ceramic, shipping |
| [REG Metals](https://www.regmetals.com/product-page/black-ceramic-glass), Artesia CA | "prototype" | no | sells black "cooktop ceramic glass", drilled, polished | a dealer; maker and strength not named |
| [Capska](https://capska.com/en/glass-cut-to-measure/14403-neoceram-black-for-hob.html), France | yes, from EUR 30 | no | black hob glass, 4 and 5 mm; no hole on that page | shipping to the US |

All [read page]. None shows a price for this work; $400 to 1000 for two plates [guess]. **Ask Insaco and Instavoxel first.**
The Vollrath top already chosen (279 x 274, [$50.49](https://www.webstaurantstore.com/vollrath-59500p5-1-mirage-pro-ceramic-glass/92259500P51.html) [read page]) is a second source of blanks for a shop that drills a customer's plate.

## 2. Doing it at home

### How much must come off
- A water-jet edge in 4 to 10 mm float glass, 80 grit garnet: wall flaws "only several um deep", but one break began at a flaw of 0.4 mm on the entry side ([Veer](https://www.glassonweb.com/article/strength-waterjet-cut-float-glass) [read page]). No paper giving a measured depth for a water-jet hole in glass-ceramic was found.
- Strengths of 43 to 64 MPa correspond to flaws of 0.05 to 0.28 mm [calculated, toughness 0.9 assumed].
- SCHOTT on ground Zerodur: cracks are no deeper than the largest grain, and each step should take off three to four times the deepest crack of the step before (TIE-33 [read page]). About 0.06 mm for D64 and 0.12 for D151 (Hartmann 2012 [read page]).

So about 1.15 mm on the radius. That is why the hole starts at 15.9 and not 17.5.

| Step | Takes, on the radius | Hole after | Against the crack before |
|---|---|---|---|
| Water jet, 5/8 in | | 15.9 | 0.4 mm |
| 1. Plated diamond pin, 120 grit | 0.50 | 16.9 | 1.2 x |
| 2. Loose silicon carbide 220 on a brass lap | 0.38 | 17.66 | 3.0 x |
| 3. The same, 400; now cut the chamfers | 0.20 | 18.06 | 2.9 x |
| 4. The same, 600, wall and chamfers | 0.07 | 18.20 | 3.0 x |
| 5. Polish, cerium oxide on wood or felt, wall and chamfers | 0.04 | 18.28 | 3.3 x |

[calculated] Step 1 does not reach 3 x the worst flaw; step 2 finishes that job. About 0.7 g of glass goes.
Loose 600 grit on a lap is how SCHOTT's 108 MPa class is defined; D15 gave 131, optical polish 294 (TIE-33 [read page]).

### Tools
| Item | Price |
|---|---|
| [Expanding brass lap, 5/8 in](https://penntoolco.com/acro-laps-complete-barrel-lap-5-8-diameter-7-1-4-length): opens 15 % or more, so one size covers 15.9 to 18.3 | $24.69 [read page] |
| [Two spare barrels](https://penntoolco.com/acro-laps-brass-barrel-for-barrel-lap-5-8-diameter-3-length), one barrel for each grit | 2 x $10.19 [read page] |
| Silicon carbide, 1 lb: [220](https://www.hisglassworks.com/1-pound-220-grit-graded-silicon-carbide.html), [400](https://www.hisglassworks.com/1-pound-400-grit-graded-silicon-carbide.html), [600](https://www.hisglassworks.com/1-pound-600-grit-graded-silicon-carbide.html) | $5.50, $8.13, $8.50 [read page] |
| Cerium oxide, 1 lb, Kingsley North | $17 [search] |
| Diamond pin 1/2 x 1/2 in, 120 grit, 1/4 in shank, rated for glass: McMaster 4490A27 | no price seen; $35 [guess] |
| Brass 90 degree cone for the chamfers, dowel, felt, wax, mask, face shield | $40 [guess] |

### Steps
1. **Hold it.** Print a tray that takes the plate by its outer edges, with a rubber sheet under it and a dam round the hole for water. Bed the plate flat on scrap glass or MDF with a matching hole, so the underside is supported to the rim. Drill press, slowest speed, about 500 to 600 rpm [guess].
2. **Pin, wet.** Move the plate round the pin against a printed ring, or the pin round the hole; light pressure, never one spot. Go in from both faces so that nothing breaks out. Stop at 16.9.
3. **Laps.** Grit and water as a cream. Keep the lap turning and stroking through both faces, turn the plate a quarter every minute, open the lap a little at a time. The lap makes the hole round, but follows its centre: check the centre from the plate's edges after step 1, where it can still be moved.
4. **Wash plate, tray, hands and lap between grits.** One 220 grain left over spoils the 600 step. A barrel is never used for a second grit.
5. **Chamfers, 0.5 mm, both faces,** after 400; then 600 and polish on them too. The underside counts most: it is in tension when a pan lands [calculated in `../glass-hole-strength`].
6. **Time** per hole: pin 20 min, 220 40 min, 400 30 min, 600 20 min, polish 60 min [all guess]. Learn it on the sixth piece.

### Seeing whether it worked
- Hole by calipers in four directions: 18.0 to 18.5, round within 0.1.
- Marker pen over the wall before each grit; go on until it has gone, then as long again.
- 10 x loupe with light from the side: after 600 an even grey with no bright spots; after polishing, black and glossy. **Any white dot or pit left: back to 400.**
- Dye or ink, wiped off, shows open cracks and chips. It does not show closed cracks. Only the broken pieces prove strength.

### Risk
- **Plate:** a slip, a dry spot or breakout can lose it; allow one in three [guess]. Hence three plates.
- **Dust:** always wet, wipe up wet, never sweep dry or blow; P100 mask. Glass-ceramic is mostly crystalline, so treat its dust as harmful.
- **Water and mains:** drill press on a GFCI outlet, water in small amounts, motor above the splash.
- **Breaking test:** face shield, gloves, pieces inside a box; load from a jack against two bathroom scales side by side.

## 3. Changing the design

Stress at the hole, 1.8 kg flat from 150 mm; as drawn 133 MPa. From `../glass-hole-strength` and `options.txt` [calculated].

| Change | MPa | Verdict |
|---|---|---|
| Hole 10 / 12 / 14 mm | 137 / 136 / 135 | no help: the hole doubles the stress whatever its size |
| 5 mm glass | 115 | helps; 600 grit still breaks 2.7 to 100 % |
| 6 mm glass | 104 | helps more; pan 2 mm further from the coil |
| Ring of the same glass, 44 across, 4 thick, hard cement | 91 | best on paper; no proven cement at 260 C |
| The same ring on silicone | 135 | nothing |
| Alumina ring 60 across, 5 thick, hard cement | 26 (90 beside the ring) | joint sees alumina growing against glass that does not; likely to let go |
| Rest under the hole, 50 / 120 / 300 N/mm | 121 / 112 / 107 | the jet plate gives 50, about 150 with ribs |
| Rest at 1000 N/mm, a hard stop | 65 | a stiff frame is needed, and SPEC.md forbids it |
| Soft base on the pan | 121 | not ours to choose |
| Separate insert in a 60 or 80 mm opening | 123 / 110 at the big hole | same edge problem, longer edge, plus a joint |
| Metal or ceramic bushing with a 1 mm gap | 133 | carries nothing |
| Bushing held hard in the hole | up to 100 titanium, 111 alumina, 228 steel, **extra**, at +230 K | never |

- **Is black NeoCeram sold at 5 or 6 mm?** NEG says plates run from 0.7 to 8 mm, without naming colours ([NEG](https://www.neg.co.jp/en/products/neoceram/index.html) [read page]). An old French sheet gives 3, 4, 5 and 6, also without colour ([Vitreflam](https://www.vitreflam.com/files/neoceram.pdf) [read page]). Capska sells a black hob glass at 5, which its text calls SCHOTT. No US seller of black at 5 or 6 was found.
- **Acid** took D64-ground Zerodur from 64 to 220 MPa (TIE-33 [read page]), but it is hydrofluoric: not at home. Heat tempering needs a glass that expands, and this one does not. Salt-bath strengthening of this glass: not looked into.

## 4. Is 1.8 kg from 150 mm the right yardstick?

**Yes, if "as good as a sold cooktop" is meant; and it is harder than one drop.**

- **IEC 60335-2-6, clause 21.102** (Indian edition IS 302-2-6:2009 [read page]): heat to steady state, switch off, drop the vessel **flat ten times** from 150 mm on the cooking zone; copper or aluminium base 120 +-10 across, edge radius at least 10, 1.80 kg with at least 1.3 kg of sand. Then salt water, no crack, and an insulation test. The text read makes no exception for a hole. A 0.70 J hammer applies to other areas only, not to a one-piece surface.
- **SCHOTT** describes for CERAN the same ten pot drops, three hammer blows of 0.5 Nm, and a 500 g ball from 51.4 cm ([SCHOTT CERAN](https://www.schott-ceran.com/en/benefits) [read page]).
- **UL 858:** its text was not read. A tester for it is a 1.8 kg copper-bottomed weight dropped repeatedly ([ED&D](https://productsafet.com/product/model-ita-858-copper-impact-tester/) [read page]). A SCHOTT article gives ten drops of a 4 lb pan from 6 in and a 1.18 lb ball from 20.25 in [search]. Whether UL 858 covers a countertop cooker, or another UL standard does, was not settled.
- **Plain 4 mm glass has little to spare:** a SCHOTT patent says 4 mm is usual and that known glass at 3.2 no longer meets the impact rules ([EP3196175](https://patents.google.com/patent/EP3196175A1/en) [read page]). A hole raises our stress from 74 to 133 MPa [calculated].
- **Ten drops:** 600 grit breaks in 16 to 100 %, polished in 0.4 to 25 % [calculated].

**Makers with a hole.** The Control Freak has a through-glass sensor and "UL/IEC Commercial Certification" ([spec sheet](https://www.webstaurantstore.com/documents/specsheets/specsheet_for_polyscience_cmc850bssusa_induction_cooking_system.pdf) [read page]), so a drilled plate can evidently be certified. Two cooktop patents show a sensor through the glass: [US 11519610](https://patents.google.com/patent/US11519610), a boss reaching into the opening with a seal touching the glass there, and [US 11976981](https://patents.google.com/patent/US11976981) [read page]. **None gives thickness, hole size or edge finish.** For Vollrath, Cooktek and Thermador I found nothing about a hole in the glass.

For one home cooker the drop test is a choice, not a duty. If the pieces fall short, the honest label is "a dropped pan may break it", with the safe-when-broken design doing the work.

## 5. Answer to the glass shop

> Thank you. Our zip code is [ZIP]. We will finish the inside of the hole ourselves, so a plain cut hole is fine, but please cut it undersize. Could you quote this in your black NeoCeram, 4 mm (5/32 in), cooktop grade?
>
> 1. Three plates, 279.4 x 274.3 mm (11.00 x 10.80 in), each with one plain 5/8 in (15.9 mm) through hole in the middle: diameter 15.6 to 16.2 mm, centre within 0.5 mm of the plate's centre. Outer edges seamed or ground, corners lightly broken.
> 2. Six test pieces, 120 x 120 mm, from the same sheet, with the same hole in the middle, cut the same way with the same settings. Outer edges seamed.
>
> For the hole: water jet or diamond core drill, whichever chips less; please tell us which, and the garnet size if water jet. If water jet, please start the cut inside the waste, not on the hole's edge, and use your finest garnet and a slow cut. No chamfer, seaming or polishing in the hole. Chips at the hole up to 0.5 mm are fine; please no cracks running outward, and no filler or repair.
>
> Please also tell us:
> - the maker and exact grade of the glass, and that it is the near-zero-expansion cooktop type (N-0 or equal), not white N-11;
> - the real measured thickness and its tolerance: we need 3.8 to 4.3 mm;
> - whether both faces are smooth or the underside is dimpled;
> - whether you have the same black glass in 5 mm, and its price;
> - price for the plates and the test pieces separately, shipping, and lead time.
>
> Please do not cut anything until we have confirmed the quote.

## Open
1. No measured crack depth for a water-jet hole in this glass; no published strength for a hole polished by hand.
2. No price from any shop.
3. Strength of hot glass, and drops on the pan's edge (up to 191 MPa), are not covered by the pass rule.
4. The brass lap and the times are untried on this glass.
