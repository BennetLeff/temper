# Test rig for the sprung sensor S1

2026-12-29. **Designed and priced; nothing built, bought or measured.** The judging script is proved on made-up data only; the Pico program on a computer stand-in only, never on a board.

## First: is the rig worth it?
**Yes. I found no flaw that makes it a waste, but three things come before money:**
1. **No shop has yet agreed to supply drilled black glass-ceramic.** Without it S1 has no place. Asking is free: do it first. (`PARITY.md` says it was not asked; `studies/glass-hole-edge` holds a draft that reads like a reply to a shop. I could not tell which is newer.)
2. **The silicone is used at its limit.** [RTV106](https://www.momentive.com/content/dam/momentive/en-us/products/tds/snapsil/snapsil-rtv100-series.pdf) is rated 260 C continuous, 315 for short times, no hours given. By the one published ageing law we have, for another maker's rubber, it is used up after about 1,580 h at 260: 1.6 times the 1000 we ask. A test can go either way.
3. **Nobody had looked at a pan pushed sideways.** The cap may walk about 0.3 to 0.5 mm off its pin; the drawing allows 0.3. A cocked cap reads about 1 C lower [calculated]: accuracy, not safety. The rig tests it cold, for a few dollars.

**A pass does not give 1 C.** Even a good S1 is 1.1 to 1.7 C apart between pans on paper; our limit is 2. Burnt dirt 0.2 mm thick costs another 2.2.

## Order of questions, cheapest killer first
| | Question | Pass | Fail | Cost |
|---|---|---|---|---|
| 0 | Will a shop drill the glass? Do your pans reach the cap? | yes; hollow 0.5 mm or less | no | $0 |
| 1 | Cap comes back after 20 presses | 1.0 +-0.1 mm in 1 s, 100 to 300 g | else | stage 1a, **$146** |
| 2 | Leak, 25 mm of water, 24 h | dry | one drop | |
| 3 | 100 pushes sideways | no tear, dry, 0.3 mm off the pin or less | else | |
| 4 | Silicone at 300 C | lasts 24 h (45 % stretch left, under 4 times stiffer) | used up before 14 h | stage 1b, **$542** |
| 5 | Four pans, 150, 200, 250 C | 2 C apart or less | over 3 | |
| 6 | Speed, thin thermocouple | 1 s or less (S1 itself: 2 wanted, 3 allowed) | over 2 | |
| 6b | Burnt sugar round the cap (added 2026-12-30) | after a damp wipe and one press back in 1 s, three times, no tear, dry | stays down | sugar, a syringe |
| 7 | One whole S1 in real glass, 50 then 1000 heat cycles, 10,000 presses | `TESTS.md` B; moves 0.5 C or less | else | stage 2, **$651** |
| 8 | Silicone 1000 h at 260 | 45 % stretch left, under 4 times stiffer, no crack | else | stage 3 |

**Totals: stage 1 $688; stages 1 and 2 $1,339; everything $2,088 with an own laboratory oven ($749, seen in search), $9,452 at a university's published hourly rate.** Of stage 1, $318 is read on the page today, $151 seen in search, $218 guessed (`total.txt`).

**Your time (my guess):** about 20 h of hand work and 40 h of sitting beside something hot, spread over 3 to 4 weeks; the silicone cures 7 days first.

## Decisions
- **Heat from above, inside the pan:** an aluminium block with three 24 V heaters. As in the cooker, and no hot pan is carried. Turned down: pans heated on the kitchen hob and moved (dangerous, never steady); a mains hot plate (open mains work). The hob is used for boiling water only.
- **An aluminium plate stands in for the glass.** In our own heat model the reading differs from glass by 0.15 C at most, once steady. It cannot answer glue on glass or strength.
- **Two hair-thin thermocouples in place of S1's chips.** No crimps, chips or special wire yet. Their fixed errors cancel between pans. They are faster than the chips, so the speed limit is set tighter. Turned down: building S1 first.
- **A bought limit controller with its own thermocouple cuts the heat.** My program only regulates: with a stuck switch the block would pass 400 C.
- **The same block is the small 300 C oven:** no kiln to buy.
- **The hottest ring against the middle: this rig cannot answer it.** It heats evenly, and another hob's coil is not ours. That needs the first cooker.

## 1000 h at 260
**What a hotter, shorter test can prove: that the ring is bad, never that it is good.** 24 h at 300 are worth anywhere from 72 to 1,632 h at 260, by published laws. Failing before 14 h kills it. If RTV106 ages like the published rubber it lasts about 23 h: "undecided", and then `judge.py` says AGAIN: long ovens before buying S1.

| Where | For | Against |
|---|---|---|
| Laboratory or coating shop | nobody's home; printed record | $8,113 at [13 + 8.10 an hour](https://www.ccmr.cornell.edu/sites/default/files/2026-07/FY27%20External%20Industry%20or%20for-profit%20fees.pdf); a fixed price may be far lower: ask |
| Own 300 C oven, $599 to 749, in a workshop where nobody sleeps | also does 280 and 300 | six weeks alone; needs its own cut-out, checked |
| Small kiln or this rig at home | cheapest | a fire and fume risk day and night; our rule says no |

**I recommend asking two laboratories for a fixed price once stage 1 has passed,** and the own oven if they want over about $800.

## Needs the owner
- Send the glass question.
- Buy stage 1a, or not.
- **An exception to a safety rule, not decided by me:** test 7b burns 1 ml of syrup round the cap (rule 4 says no food or water near a hot pan). Until there is a yes it is not done.
- **Loosening a protection, not decided by me:** ageing at home alone. It could be made safer (12 V supply too weak to pass about 300 C even stuck on, `model/rig_sums.txt`), but `TESTS.md` forbids it and I kept that.

## Unproven
- Prices marked "search" or "guess"; the limit controller's page could not be read: ask that it runs from 24 V DC.
- All heat figures come from our own model; my run of it for complete S1 agrees with `warm.txt` (1.03 and 2.28 against 1.03 and 2.30 low).
- The program and `record.py` on real parts.

## Files
`TEST-STEPS.md` (safety, build, steps) · `BUY.csv`, `total.py` · `sheets/` to fill in · `judge.py`, proved by `selftest.py` (35 cases, all right) · `pico/main.py`, `pico/record.py`, `pico/test_host.py` · `print/rig.png` · `model/rig_heat.py`, `model/rig_sums.py`. The jigs to print are the existing `pan-sensor/stl/jig_*`.
