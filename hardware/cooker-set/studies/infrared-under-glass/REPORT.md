> A study on the model, 2026-12-28, not reviewed. `src/` is not kept here.

> A study on models and published sources, 2026-12-28, not reviewed by anybody else. Nothing here was measured on our hardware. Labels: [M] measured by someone, linked; [C] calculated here; [G] guessed.

# Can infrared through solid glass give the pan's temperature?

**It does not replace the sprung sensor. It is the best candidate for a backup without a hole, and only if a bench test passes.** In the model, while holding 150 to 250 C, it is within 1.7 K half of the time and within 5 K for 90 %. With poorer parts and pans the 90 % figure is 7 to 8 K, and with a lens that has lost 10 % of its light, 11 K. The aim is ±1 C. Cold food dropped in still makes it 10 to 30 K wrong for a while. It must not lift any safety limit.

Two results change the earlier picture:
1. **The 3 to 5 um band was missed, and it is real.** Miele sells it and Melexis makes a chip for it. It is no better than 1.5 to 2.6 um when hot, because there the glass itself glows strongly. Its advantage is a cheap thermopile and a signal from about 70 C.
2. **Most of the gain comes from a second, ordinary infrared sensor that looks only at the glass** (Melexis MLX90614, about $7 to 30). It does not suffer from the flat sensor's poor contact.

## The 2025 paper does not show what its abstract says
[Sensors 2025, 25(1):235](https://pmc.ncbi.nlm.nih.gov/articles/PMC11723203/), full text and figures read:
- **The 1.1 to 1.3 C is not pan temperature error.** The authors put the *known* pot and glass temperatures and the *known* emissivity into their formula, and compared the result with "the reference thermopile sensor". A constant is fitted per system. Where the glass gives most of the light, that hides large pan errors.
- The shiny pot (0.29) was shown only from 40 to 100 C, the 0.59 pot from 53 to 110, the dark one (0.86) from 60 to 200 (Fig. 22). Nothing at 240.
- The one real-time test (shiny pot, cold water added) is about **6 K** off at the turn (Fig. 23b, read by eye), not ±3.
- Its "validated" glass curve reads 100 %. Bare glass reflects about 8 %, so it was normalised or clipped. I did not use it.
- No pan of unknown emissivity was tried.

The [Zaragoza paper](https://doi.org/10.3390/s140305278) (read through Europe PMC's open copy): 5 C at most from 60 to 250 C on one disc of known emissivity 0.6 [M]. For unknown pans the text says about 20 C, but its Fig. 15 shows about 43 K too high at 225 C if 0.2 is assumed.

## 1. Glass
| 4 mm glass-ceramic | 1.6 to 2.6 um | 3.7 um | above 4.5 um | Source |
|---|---|---|---|---|
| Usual black, vanadium tint (SCHOTT comparison melts) | 76 % at 1.6 | **51 to 52 %** | - | [US11267748](https://patents.google.com/patent/US11267748B2/en) tables [M] |
| Some 40 other tints in the same tables | 57 to 83 % at 1.6 | 44 to 56 % | - | same [M] |
| NEXTREMA tinted | 72 to 83 % | 49 % | 0 | [SCHOTT chart](https://www.schott.com/en-us/products/nextrema/technical-details), read by eye [M] |
| CERAN HighTrans | 75 to 79 % | **49.5 %** | 0 | 3 mm curve in [US5446008](https://patents.google.com/patent/US5446008A/en) Fig. 7 [M], turned into 4 mm [C] |
| Black NeoCeram, Vollrath 59500P5-1 | - | probably 45 to 55 % [G] | - | **no curve found** |

- Three SCHOTT sources agree (one maker, so not independent), and the tint hardly matters at 3.7 um. The window is 3.4 to 4.2 um; 2.75 to 3.2 is blocked by water in the glass.
- **Buyable in the US:** [One Day Glass](https://www.onedayglass.com/products/woodstove-glass/) lists black NeoCeram, 5/32 in, for cooktops, cut to size (from the earlier study); price not read. CERAN HighTrans as a single cut piece was not found.

## 2. Whose light is it? (`signals.py`) [C]
Pan's share of the light, 4 mm glass, emissivity 0.15 / 0.3 / 0.6 / 0.95:

| | pan 60 C | 100 C | 200 C |
|---|---|---|---|
| **3.4 to 4.2 um**, heating (glass far behind) | 10 / 19 / 35 / 50 % | 16 / 28 / 46 / 61 % | 26 / 42 / 61 / 74 % |
| 3.4 to 4.2 um, holding (glass nearly as hot) | 7 / 13 / 25 / 39 % | 8 / 16 / 29 / 42 % | 9 / 18 / 32 / 45 % |
| 3 to 5 um, holding | 2 / 4 / 8 / 12 % | 3 / 5 / 10 / 15 % | 4 / 7 / 13 / 20 % |
| 1.5 to 2.6 um, holding | 15 / 29 / 53 / 78 % | 31 / 49 / 71 / 84 % | 40 / 58 / 77 / 87 % |

- 30 and 250 C are in `out/signals.txt`. A wide 3 to 5 um filter is poor: it mostly sees glass.
- **A sensor on the glass is needed and nearly enough.** At 200 C, 1 K of error in the glass temperature costs 1.9 K of pan (heating) or 4.8 K (holding) at emissivity 0.3, and 0.5 or 1.3 K at 0.95. A pressed-on sensor reads 3 to 28 K below the glass's underside in the 150 to 250 C cooks (11 K in the middle), so a pyrometer in the 5 to 14 um band, where the glass is opaque, does this better.
- Cold end: a thermopile's noise at 30 C is 1 to 7 K in 1 s, at 100 C 0.2 to 1 K. The chip's calibration starts at 70 C [M]. **Below about 70 C the glass sensors carry it.** Cooks set at 30 to 60 C were not run.

## 3. Unknown emissivity
Assume 0.5 for every pan, glass known exactly, 200 C [C]: 48 K low to 35 K high while heating, 26 K low to 23 K high while holding (true 0.15 to 0.95).

| Remedy, 200 C, 3.4 to 4.2 um | heating, half / 90 % | holding |
|---|---|---|
| none | 20 / 34 K | 12 / 21 K |
| reflected light from an LED, caught share known to 10 % | 2 / 14 | 1.4 / 8 |
| the same, 30 % (brushed, engraved or curved base) | 7 / 42 | 4 / 26 |
| learned at a rolling boil | 4 to 8 / 10 to 26 | 2.5 to 5 / 7 to 16 |
| learned against a contact sensor good to 6 K, when steady | 7 / 18 | 4 / 11 |
| two bands; the two emissivities differ by 10 % | 8 / 19 | 6 / 34 |

- An LED is weakest where it matters: on a shiny pan a small error in the reflection is a large error in emissivity.
- **Better: compare all the time.** Each guess of emissivity gives a pan temperature; that pan should warm the glass at the rate seen. The wrong guesses drop out (`bank.py`). With this and the glass pyrometer, *knowing* the emissivity exactly gained nothing in the cooks below. **What remains is the hot glass, not the emissivity.**

**What sold cooktops do**
- **Miele TempControl:** solid glass, [two temperature sensors and one reflectivity sensor](https://reviewed.com/ovens/features/new-miele-bosch-cooktops-use-sensors-to-keep-food-from-burning) [M, press]. Its [manual](https://media.miele.com/downloads/c5/b7/02_96106EC61D0B1EEC9698EFC80AC8C5B7.pdf) allows **140 to 230 C only, "not suitable for deep fat frying and boiling"**, and says not to move the pan after preheating starts. No accuracy given. Its [patent](https://patents.google.com/patent/US8581159B2/en) uses 3 to 3.6 and 3.7 to 4.2 um, a glass sensor, a lamp, **and a heater that keeps the glass spot as hot as the pan.** Then emissivity hardly matters. That is our heated head plus infrared.
- **Melexis:** its own [flyer](https://media.melexis.com/-/media/files/documents/product-flyers/mlx90617-product-flyer-melexis.pdf) plot reads about 7 K high while water boils, and starts at about 65 C [M, read by eye].
- **Panasonic:** a [patent](https://patents.google.com/patent/US8247748B2/en) sidesteps emissivity: the diode only answers above about 250 C, as an overheat stop.

## 4. The project's cooks again (`run.py`)
Same cooks and scoring as the coil study. New: glass temperature through its depth, light from the measured glass curve, glass thickness and heat capacity unknown to the estimator (±5 and ±8 %). Plate pans only: the ring model has no glass to look through. Trained on seeds 211 and 212 (800 cooks each), tested on seeds 301 and 302 (300 cooks each). The row IR + pyro + LED was added after a first look at those tests, so the main rows were **repeated on an unused seed, 306** (below). |error| in K, half under / 90 % under. Worst: largest error of the middle cook / of the 90 % cook. "Pyro" is the glass pyrometer.

| 150 to 250 C | heating | holding | worst, holding | claims ± / true inside | silent >10 K |
|---|---|---|---|---|---|
| flat + power (the study's row, repeated) | 8.6 / 20.9 | 7.0 / 18.6 | 33 / 70 | 15 / 83 % | 3.2 % |
| pyro + power, *no light from the pan* | 4.0 / 13.2 | 3.0 / 7.6 | 27 / 58 | 7 / 85 % | 3.8 % |
| IR alone + power | 4.0 / 11.4 | 3.5 / 7.8 | 12 / 28 | 16 / 90 % | 1.3 % |
| IR + flat | 4.7 / 12.1 | 3.4 / 7.6 | 12 / 35 | 6 / 80 % | 3.2 % |
| IR + pyro | 3.2 / 9.8 | 2.6 / 6.1 | 11 / 29 | 5 / 79 % | 0.5 % |
| **IR + pyro + LED** | **2.4 / 6.9** | **1.7 / 5.0** | **11 / 28** | 4 / 83 % | 0.4 % |
| heated head + power | 3.0 / 19.2 | 1.9 / 7.2 | 17 / 66 | 4 / 83 % | 2.5 % |
| heated head + IR | 2.5 / 11.9 | 1.9 / 6.2 | 11 / 27 | 4 / 78 % | 1.7 % |
| **heated head + IR + LED** | 2.0 / 7.6 | 1.7 / 5.5 | 9 / 31 | 3 / 79 % | 1.2 % |
| 1.5 to 2.6 um + flat | 6.0 / 15.7 | 4.7 / 10.7 | 13 / 29 | 9 / 80 % | 4.4 % |
| 1.5 to 2.6 um + pyro + flat | 3.2 / 11.0 | 2.7 / 7.4 | 13 / 31 | 10 / 85 % | 1.2 % |

| 60 to 95 C | heating | holding | worst, holding |
|---|---|---|---|
| flat + power | 2.2 / 6.8 | 1.9 / 6.1 | 9 / 17 |
| pyro + power | 1.4 / 5.4 | 1.2 / 3.4 | 7 / 15 |
| IR + pyro + LED | 1.4 / 4.5 | 0.9 / 2.8 | 4 / 8 |
| heated head + IR + LED | 1.6 / 5.4 | 1.3 / 3.6 | 4 / 9 |

**Guesses varied,** IR + pyro + LED, 150 to 250 C:

| | heating | holding | worst, holding |
|---|---|---|---|
| good parts (0.3 K, 0.5 %, LED 5 %) | 1.3 / 4.7 | 1.2 / 3.7 | 10 / 30 |
| poor parts and changeable pans (3 K, 5 %, emissivity ±20 % per lift, LED 30 %) | 3.7 / 10.0 | 2.6 / 7.0 | 11 / 31 |
| the same, estimator not told | 3.7 / 11.3 | 2.7 / 8.2 | 15 / 31 |
| pans 2.5 times less flat than in training (seed 303) | 2.8 / 11.0 | 2.1 / 6.9 | 8 / 26 |
| **unused seed 306, nothing changed** | 2.3 / 7.5 | 1.7 / 5.3 | 11 / 27 |
| seed 306, lens has lost 5 % since fitting | 3.5 / 10.7 | 2.9 / 8.1 | 12 / 28 |
| **seed 306, lens has lost 10 %** | 6.7 / 15.4 | 5.4 / 11.2 | 18 / 31 |

On seed 306 the glass pyrometer without any light from the pan gives 3.3 / 14.3 and 2.6 / 7.5. **So a lens 5 to 10 % dirty takes away what looking at the pan gained while holding.**

- **Does it know when it is wrong? Not well enough.** For IR + pyro + LED the band meant to hold 95 % holds 83 to 85 %, 63 to 81 % when parts or pans differ from training, and **30 % while holding with a lens 10 % dirty (it then claims ±2.6 K).** Without the LED, on shiny warped pans, it was silently over 10 K wrong 14 % of the holding time.
- **Worst moments are cold food or liquid** (`worst.py`). The pan's middle falls below the hot glass, whose light then hides it. The simple physics estimator reads far too *cold*, down to -20 C, while the ring is at 200 C or more. That asks for more heat, the dangerous direction.

**Loop closed on the estimate** (`loop.py`, seeds 304 and 305, 60 cooks per row). Overshoot over the whole cook in K: middle cook / 90 % cook / worst.

| | 60 to 95 C | 150 to 250 C | over by >10 K |
|---|---|---|---|
| true temperature | 0.5 / 0.8 / 2 | 0.3 / 0.5 / 57 | 2 % |
| flat + power | 2.2 / 9.5 / 18 | 13 / 44 / 82 | 53 % |
| pyro + power | 0.8 / 6.1 / 13 | 2.2 / 44 / 77 | 30 % |
| IR + pyro, physics alone, no LED | 2.1 / 5.3 / 8 | 1.4 / 9.4 / 79 | 10 % |
| **IR + pyro + LED, physics alone** | 1.5 / 4.2 / 8 | **0.3 / 6.2 / 71** | 3 % |
| IR + pyro + flat + LED, learned | 0.8 / 5.5 / 9 | 1.9 / 18 / 72 | 15 % |
| IR + pyro + flat, learned | 1.0 / 5.3 / 10 | 1.6 / 32 / 78 | 23 % |
| heated head + power | 1.6 / 4.7 / 11 | 3.2 / 46 / 86 | 23 % |
| **heated head + IR + LED, learned** | 1.2 / 3.7 / 12 | 0.9 / 9.5 / 40 | 10 % |

The last column is for 150 to 250 C. One cook goes 57 K over even on the true temperature, so that is the loop, not a sensor. The heated rows use other cooks (seed 305), so compare them with the rest only roughly. **Infrared cuts the overshoot of the 90 % cook from 44 K to between 6 and 32 K, depending on the estimator.** The order of the rows differs from the table above: the simple physics estimator, not the learned one, overshoots least. Rows were not repeated on a second seed.

## 5. Hardware
| Part | What | Price seen |
|---|---|---|
| [Melexis MLX90617KSF-ACC](https://media.melexis.com/-/media/files/documents/product-abstracts/mlx90617-product-abstract-melexis.pdf) | pan: thermopile with a filter for this window, TO-39, 35 degrees, 0 to 125 C ambient, pan 70 to 250 C, SMBus or PWM, 5 V | **none; no distributor found.** Application note and module design "on request" |
| [Melexis MLX90614KSF-ACC](https://www.digikey.ie/en/products/detail/melexis-technologies-nv/MLX90614KSF-ACC-000-TU/3641023) | glass: 5.5 to 14 um, to 125 C ambient. [±2 C at 120 to 180, ±3 at 180 to 240](https://media.melexis.com/-/media/files/documents/datasheets/mlx90614-datasheet-melexis.pdf) [M] | about $23; other versions $7 to 30 (search results) |
| Hamamatsu L15894-0390MA | 3.9 um LED for reflection | [about GBP 97](https://uk.rs-online.com/web/p/photodiodes/0893871) (search result) |
| [Hamamatsu P13243](https://www.hamamatsu.com/content/dam/hamamatsu-photonics/sites/documents/99_SALES_LIBRARY/ssd/p13243_series_kird1130e.pdf) | InAsSb diode to 5 um; 30 to 50 times less noise [C], needs its own amplifier | not found |

- **View** [C, `hardware.py`]: 15 mm below the glass it sees 14 mm of pan; 25 mm below, 20 mm and needs a 28 mm clear hole. The mica already has 34 mm.
- **Field:** 4.4 mT peak at 28 A in the coil's eye [C, coil study]. The metal can alone takes at least 0.2 W at full power, some 20 to 40 K of self-heating [C, G]. Both Melexis chips are upset by uneven warming. **It needs a ferrite ring and a non-magnetic metal shield,** as in [Mitsubishi's patent](https://patents.google.com/patent/US11622423B2/en), a heat path down, and readings between power bursts. Pickup is 1.2 mV per mm2 of loop, so digital parts only.
- **Box:** the foam and dish go; a small board in a shield hangs from the jet plate. Four wires more, insulated like the other sensor leads. Free controller pins were not checked. The glass stays whole, so no leak path.
- **Dirt is a serious weakness.** 10 % less light through the lens costs 8 to 16 K while heating and 14 to 45 K while holding at 200 C, for emissivity 0.95 to 0.3, and far more on the shiniest pan (`dirt.py`) [C]. The glass pyrometer in the estimator hides part of that (table above). So the sensor needs a sealed tube against the glass and a way to notice a dirty lens. Panasonic tests its sensor [with its own lamp](https://patents.google.com/patent/US8389912B2/en).

## 6. Cheapest honest test at home
**A. Now, about $25 to 60 plus the glass [G].** Black glass piece on two bricks, one MLX90614 under it, one Pt100 pressed on as in our design, a thermocouple pressed on the pan's middle under a small steel block. Heat the **dry, uncoated** pan on the kitchen stove to 230 C, set it on the glass, let it cool to 60. **No oil: nobody should carry a pan of hot oil.** For a cold load, set a cold steel disc in the pan. Four pans: shiny clad, brushed clad, iron, carbon steel. No mains electronics of ours.
- *Go:* a rule fitted on two pans gives the other two within 8 K for 90 % of the time, leaving out the first two minutes, and beats the Pt100. Then it is worth fitting for its own sake.
- *Stop:* it is no better than the Pt100.

**B. Then add one MLX90617 at 15 and 25 mm.** It means asking Melexis for a sample, which is the owner's step. Same pans, each set down three times, and once after wiping.
- *Go:* fitted on two pans, the others are within 8 K for 90 % from 100 to 230 C, and within 15 K at 15 s after the cold disc.
- *Stop:* over 15 K at the 90 % mark, or one shiny pan differs by more than 10 K from one setting-down to the next.
- Between 8 and 15 K: no use for holding a temperature. At most an extra alarm.

**C.** Only then the shield, tested beside the running coil: less than 2 K change between power on and off.

A shortcut with public parts, an MLX90614 with bare silicon lens behind a chip of the same glass, passes only 2.4 % of the light [C, `hometest.py`]. It could show the effect above 150 C on a dark pan, not decide anything.

## Limits
- Emissivity spread, its changes, stray heat in the can and the LED's error are guesses. Real pan bases have logos and rings; the model's are uniform.
- The estimators know the model's kind of physics. Real pans will be worse. Learned ones need logged cooks on real pans.
- The flat sensor's poor contact, which makes the glass pyrometer look so good, is itself the study's guess.
- Scattering in the glass is counted as absorption, which overstates its glow a little at 1.5 to 2.6 um.
- Patent curves were read from drawings, about ±2 %. Miele's and Melexis's real accuracy is unknown.
- The bank's five settings were searched on seed 5 only.
- Many rows were compared on the same test cooks. Differences under about 1 K between rows mean nothing.
- Dirt on the glass pyrometer was not modelled. Cooks set at 30 to 60 C were not run.

## Rerun
`digitise.py`, `radio.py` (self-checks), `signals.py`, `hardware.py`, `hometest.py`, `dirt.py`. Build `base/thermal/sim2.c` as `sim.so` (`cc -O3 -march=native -ffast-math -shared -fPIC`). Then `./record.sh` (0.3 GB, deleted afterwards), `tune.py`, `chain.sh`, `warped.sh`, `fresh.sh`, `worst.py`, `test_live.py`, `loop.py 60`. About an hour, at most 3 processes. Outputs in `out/`. `base/` is copied unchanged from the coil study except `sim2.c`. `src/` holds downloaded pages and figures.
