> A study on the model, 2026-12-28, not reviewed by anybody else. Its scripts were not rerun after being copied here.

# Can the coil and a sensor under solid glass, fused, give the pan's temperature?

**No, not well enough to control on.** On simulated cooks, adding the coil's resistance R and inductance L to the under-glass sensor changed the error by less than 1 K, with two unrelated estimators, and also when nothing disturbed the pan. Nothing here is measured on our hardware. Labels: [M] measured by someone, linked; [C] calculated here; [G] guessed.

| Use | Verdict |
|---|---|
| (i) Replace the sprung sensor above 100 C | **No.** Holding at 150 to 250 C: half of the time within 6.5 K, 90 % within 17.5 K; in the middle cook the worst moment is 25 K off [C] |
| (ii) Better holding at 60 to 90 C | **No.** Same as the glass sensor with a fixed correction: 1.5 K and 4 K [C] |
| (iii) Extra fast-heating or empty-pan alarm | **Only after the measurement below**, as an extra layer that can only cut power |
| (iv) Second check on the sprung sensor | **Only after the measurement, and only for a sensor that stops moving during a heat-up above 150 C.** Not for slow fading, and not at 60 to 95 C |

No safety function may rest on the fused temperature: when the pans behaved differently from those it was trained on, it was more than 10 K wrong while claiming under 10 K for 24 % of the holding time at 150 to 250 C.

## Why 1 % of R is 17 to 25 K on stainless
The coil does not see temperature. It sees how well the pan's skin conducts, and R follows the **square root** of resistivity times permeability. Stainless 430 gains only about 0.1 % of resistivity per degree [G, handbook size], the root halves it, and part of R does not follow at all. What is left is about 0.04 % per degree, so 1 % of R is about 25 K. Plain steel's resistivity climbs four times faster: 1 % is about 7 K [C]. These are this study's figures at 45 kHz with saturation; the earlier 17, 13 and 4 K were rougher and more hopeful.

## 1. What the s59 board gives
- Frequency exactly; tank current (true rms); bus voltage; current phase from a comparator; wall current. The firmware already forms R and the resonant frequency each half cycle (`tank_freq.h`, `n21_signal.c`).
- **Noise is no problem:** R to 0.02 % after 1 s [C]. **Fixed errors are:** the bridge's third harmonic makes R read 3.5 % low at 45 kHz and 19 % low at 60 kHz; the comparator's offset adds 2.4 and 11.5 % [C]. This moves by 0.4 % at 45 kHz (1.8 % at 60) as the line goes from 108 to 126 V.
- One degree of phase is 1.7 % of R at 45 kHz, 4.8 % at 60.
- Slow drift, about 0.7 % of R an hour [G], is 11 to 17 K on stainless.
- **Power changes move R more than heat does:** 5 to 28 A changes R by 9 to 25 % depending on pan and permeability [C, `em/em.txt`]. R is only usable at one fixed frequency and current. That needs a short fixed test pulse, which the firmware does not have. *This study gives the coil that pulse for free*, so its real performance would be worse.

## 2. Pan physics (`em/em.txt`, 180 field solutions) [C]
| | 430 clad | cast iron | carbon steel |
|---|---|---|---|
| R per K, permeability constant | 0.04 % | 0.045 % | 0.14 % |
| L per K | 0.02 % | 0.03 % | 0.06 % |
| 1 % of R | 22 to 25 K | 21 to 24 K | 7 K |
| 0.5 mm lift, by R alone | 30 to 53 K low | 10 to 50 K low | 1 to 14 K low |
| moved 10 mm (180 to 220 mm base) | up to 31 K | up to 40 K | up to 16 K |

Moving 20 mm (200 mm base): 2 to 18 K. Winding warming is a small part of R and can be corrected. Food changes the pan itself, not the reading, but cools the middle before the ring the coil sees.

**Permeability against temperature is the largest unknown.** For 430 between 20 and 250 C no usable numbers were found: one [430 study](https://www.mdpi.com/1424-8220/25/16/5158) sees its signal rise with temperature, but starts at 400 C; a [430 hysteresis fit](https://publikationen.bibliothek.kit.edu/1000152027/149542975) leaves temperature as future work. I varied it from -0.05 to +0.25 % per K [G]. The slope of R then ranges 0.03 to 0.09 % per K within the clad pans, a factor of three.

**Published:**
- [US9867234](https://patents.google.com/patent/US9867234B2/en) is this very idea: a Pt1000 under the glass calibrates the coil's frequency at two held temperatures. It gives no accuracy and says the line belongs to one pan.
- [E.G.O.](https://patents.google.com/patent/US10595366B2/en): "Only a relative change in temperature, but not an absolute temperature, can be detected" [M/patent]. [Electrolux](https://patents.google.com/patent/US11330678B2/en): change by movement is "typically much higher".
- [A separate sensing coil](https://ieeexplore.ieee.org/abstract/document/6024430/): under 6 C from 20 to 220 C with several pots [M; search summary only, paper not opened; how the pots were calibrated is unknown].

## 3. What fusion can and cannot see
- The coil adds **fast change of the heated ring**. The glass sensor adds a **slow level of the unheated middle**.
- **Still unobservable:** the pan's own slope; the contact gap against the glass sensor's offset (in steady state only a ratio of the two unknowns shows); permeability against resistivity; the difference between ring and middle; a slow drift of R against a slow change of the pan.
- **Anchors help little.** A cold start fixes the zero. Boiling (water only) fixes one point, but 0.5 % of R wrong there is 12 K on clad, and grows to 29 K at 200 C and 38 K at 250 C. The base also sits 3 to 13 K above the water at 1000 W [C, `out/sums.txt`]. Zero-power moments remove the ring-to-middle difference, not the slope.

## 4. The estimators
Pans, contacts, warp, slides (5 to 20 mm), lifts, food, added liquid and stirring are random (`cooks.py`), in the project's two pan models (plate and ring). Two estimators:
- **Kalman filter** (`ekf.py`, 19 states), settings found by the same 80-trial random search with and without the coil, on seed 3.
- **Learned** (boosted trees, `learn.py`), 1600 cooks, seeds 11 on. It shows what is in the signals whatever the filter. This is also question A3.

Fresh cooks, seed 101, 400 cooks. |error| in K against the pan's middle: half under / 90 % under. "Worst": largest error of the middle cook / of the 90 % cook.

| Learned | 60-95 heating | 60-95 holding | worst | 150-250 heating | 150-250 holding | worst |
|---|---|---|---|---|---|---|
| glass alone | 1.9 / 5.5 | 1.4 / 4.2 | 7 / 19 | 6.4 / 19.7 | 6.1 / 18.5 | 31 / 68 |
| glass + power | 1.7 / 5.2 | 1.5 / 4.2 | 5 / 14 | 5.7 / 19.2 | 6.7 / 17.5 | 29 / 64 |
| + R | 1.7 / 5.4 | 1.4 / 4.0 | 5 / 14 | 5.8 / 19.4 | 6.4 / 17.4 | 26 / 58 |
| + R + L | 1.6 / 5.3 | 1.5 / 3.9 | 5 / 14 | 5.9 / 18.9 | 6.5 / 17.5 | 25 / 55 |
| + pan known to 10 % | 1.7 / 4.9 | 1.4 / 4.1 | 6 / 15 | 5.2 / 17.6 | 6.1 / 16.9 | 23 / 56 |
| coil + power, pan known, no glass | 3.9 / 9.4 | 4.1 / 10.6 | 10 / 17 | 9.8 / 26.1 | 9.9 / 30.3 | 37 / 66 |

("Worst" columns are for holding.)

| Kalman | 60-95 holding | 150-250 heating | 150-250 holding | worst |
|---|---|---|---|---|
| raw glass | 6.0 / 9.8 | 30 / 49 | 24.7 / 39.5 | 36 / 65 |
| glass x one fixed factor | 1.6 / 4.4 | 7.8 / 32.2 | 8.1 / 19.8 | 44 / 88 |
| glass + power | 1.6 / 4.4 | 7.7 / 22.1 | 8.3 / 19.2 | 33 / 74 |
| + R + L | 1.7 / 4.8 | 7.1 / 22.3 | 8.4 / 19.5 | 30 / 75 |

- **The gain comes from knowing the offset and the power, not from the coil.** The simplest rule, one fixed factor, is as good for holding at 60 to 95 C.
- **Quiet cooks** (no movement, warp or drift, seed 103): holding at 150-250 C, 6.4 / 18.6 without the coil, 6.4 / 16.5 with it.
- **Does it know when it is wrong?** The Kalman filter's own band covers 96 to 100 %, but it is +-31 K at 150-250 C: honest and useless. The learned one claims +-17 K and covers 88 %. Trained on one pan model and tested on the other, it covers 56 % and is silently over 10 K wrong 24 % of the time.
- **Loop closed on the estimate** (seed 104, 60 cooks each): overshoot in the 90 % cook at 150-250 C is 44 to 88 K with the fused filter, 37 to 57 K with glass + power, 80 to 113 K with the fixed factor. With the pan known to 10 %: 19 to 51 K, the one place where the coil helped. On the true temperature: about 1 K.

## 5. Uses (iii) and (iv) (`out/uses.txt`) [C]
- **(iii)** Requiring R *and* L to rise together rejects most slides and lifts. Over 10 s the largest false rise of a 45 min cook (98 % of cooks) looks like 10 K on clad, 9 on iron, 12 on steel, 26 on thin stainless. So about 1 to 2.6 K/s can be told apart. An empty pan at 1800 W climbs 2.5 (iron) to 11 K/s (thin stainless). Ordinary heating reaches 1.3 to 2.7 K/s, so it separates clad, steel and stainless, hardly iron. The sums use each pan's true slope and the fixed test pulse; an unknown pan is up to twice worse, and a pan whose permeability falls with heat could be missed.
- **(iv)** A sprung sensor frozen at 40 C while the pan is heated for 150 to 250 C was seen in all cooks, within 10 to 40 s, with the ring at 106 to 155 C. At 60 to 95 C it was seen in 13 to 38 % (steel 88 %). While holding, a *healthy* sensor and the coil disagree by up to 22 K (60-95) and 52 K (150-250) in the middle cook, so fading cannot be found this way.

## A. Correcting the coil signal
| Method | Removes | Leaves |
|---|---|---|
| R and L together | Gap: on clad, 30 to 53 K per 0.5 mm becomes about 9 K, set by signal errors of 0.5 and 0.15 % | Slope, permeability, drift, most of a sideways move |
| Several frequencies | Little more. R and L depend on frequency x permeability x resistivity as one product, so they cannot be told apart; it can help the gap and the board's own errors | Same |
| Learn the pan from anchors, recognise it later | Part of the slope. Known to 10 %: 6.1 / 16.9 K at 150-250; known to **1 %**: still 5.3 / 13.6 K | Contact, movement, ring against middle. Recognition itself is unproven: a moved pan looks like another pan |
| Learned from many pans | The average offset | **A pan it has never seen: 9.6 / 21.6 K, and it does not know** |

## B. More hardware under solid glass, ranked
| | 60-100 C | 150-250 C | Lag | With the coil | Needs | Cheapest test |
|---|---|---|---|---|---|---|
| **1. Zero heat flux** (15 mm ceramic disc, trace heater, Pt100 in its middle) | 1.6 / 5.5 K | **1.9 / 6.4 K** (flat sensor 7.0 / 19.9) | 30 s flat contact, 65 s at 0.1 mm, 160 s at 0.5 mm | no gain | 1 to 3 W isolated heater drive, second Pt100 input (the MAX31865 has one) | Hot pan on our glass, two Pt100s, bench supply, shims of 0, 0.1, 0.5 mm |
| **2. Two sensors, one on foam, one on a metal sink** | 0.2 to 0.4 / 0.5 to 1.1 K, steady | 0.6 to 1.7 / 2 to 5 K, steady | that of the glass | not run | second Pt100 input, no heater | Same rig, no heater |
| **3. Infrared, 1.5 to 2.6 um** | with the flat sensor 1.7 / 4.2 K | 4.9 / 14.4 K; **with 1:** 1.9 / 6.1 K | fast | no further gain | New sensor board, window, a glass that passes it | Halogen lamp and detector on a piece of our glass |
| **4. Vibration sensor** for boiling | one anchor, water only | none | - | see section 3 | accelerometer, one input | Phone or cheap accelerometer on the deck |
| **5. Small pickup coils** | not run | not run; published under 6 C, see section 2 | fast | sees the middle, not the ring | Own oscillator and board; more sensitive to gap than the big coil [G] | Hand-wound coil on the LCR meter under a heated pan |

- **Zero heat flux in the thermal model** (`out/zhf.txt`): sideways conduction costs 0 to 2 K up to 0.5 mm gap, 4 K at 1 mm. Heat from the coil: 0.3 W in the head costs 0.5 K, 2 W up to 8 K. A plain 30 mm copper sheet would take about 30 W, a narrow back-and-forth heater trace about 10 mW, so **no metal disc**. A 0.3 K guard error costs 1.6 to 7 K, so the two Pt100s must be matched.
- Its lag is not cured. Closed on it alone with a plain loop, the middle cook at 150-250 C overshot 34 K.
- **Infrared is the only addition that shortened the bad moments:** with 1, the middle cook's worst moment at 150-250 C fell from 21 to 9 K (90 % cook: 68 to 25 K). Its emissivity, stray light and glass figures are guesses.
- Row 2 is a hand sum without sideways conduction or lag, so it is hopeful. Rows 1 and 3 are for the plate model only.
- **None replaces the sprung sensor** (0.2 to 1.1 s [C, sensor-c1]).

## 6. Cheapest measurement on the first build
Decides (iii) and (iv). It cannot rescue (i): even a pan known to 1 % was 14 K out at the 90 % mark.
- **Pans:** clad 430, cast iron, carbon steel, and a second clad pan of another make. 0.5 kg oil, stirred.
- **Thermocouples:** two, on the inside of the base: middle, and 75 mm out over the winding.
- **Run:** one fixed power. Heat to 200 C, cool, three times, without touching. Then at a steady 150 C: move 10 mm and back, lift and replace, 0.5 mm shim, change power and return.
- **Log once a second:** line rms, bus voltage, tank current, phase, frequency, R, resonant frequency, glass and sprung Pt100. **Today's firmware cannot:** `diag power` prints some of these on request, without line rms, R or frequency. All values exist in `n21_telemetry_t`; one log line is needed.
- **Go:** R repeats within 0.3 % at the same temperature over three heats; its slope is at least 0.03 % per K on all pans; and moves of 10 mm never raise R and L together by more than 10 K's worth (0.4 % of R on clad). The model says a 200 mm pan is borderline here.
- **Stop:** the slope is under 0.02 % per K or changes sign on any pan, or repeats scatter over 1 %.

## Limits
- Largest uncertainty: permeability of real pans against temperature, then contact and warp, both guessed.
- Field model is round, so sideways moves are averages round the edge. Its own scatter is up to about 1 % of R between neighbouring gaps.
- The alarm rule in (iii) was changed once after seeing seed 101 (R alone, then R and L together), so its figures are not fully blind.
- The filter was tuned with a search, not proven best. The learned estimator agreeing is the reason to trust the "no".
- Side finding, not checked further: by the harmonic sum above, the firmware's own R and power estimate reads low near 60 kHz.
- Not readable, known only from search results: the IEEE papers, the Zaragoza and Padua theses.

## Rerun
`thermal/`: `cc -O3 -march=native -ffast-math -shared -fPIC sim.c -o sim.so -lm`. `em/`: `sweep.py` (20 min), `table.py`, `eye.py`. `meas/meas.py`. Then `./run_data.sh` (recordings, 0.5 GB, deleted to save disk), `tunefilter.py 80 data/tf_b.json b` (and `d`), `learn.py`, `kf.py`, `uses.py`, `loop.py 104 60`, `positive.py`, `ir.py`, `zhf.py`, `sums.py`. Outputs in `out/`. Seeds: 1 to 3 writing and tuning, 11 to 13 training, 101 to 104 final. `study.py` is the early version, kept for two helper functions.
