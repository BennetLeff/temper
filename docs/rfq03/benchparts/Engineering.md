# Bench 1 component decisions · 21 December 2026

These are engineering candidates for the U858 rectangular board. The scope excludes the product outline, firmware, fixture and any release for power. See [HOLD.md](HOLD.md) for the build restrictions.

## Retain 220 µF on the negative split

| C126–C129 | Rating | Minimum model phase margin | Cases below 45° | Disposition |
|---|---:|---:|---:|---|
| 6SVPC220M | 6.3 V | 51.62° | 0/128 | Reject on passive open-shunt voltage |
| [16SVPC100M](https://industrial.panasonic.com/ww/products/pt/OS-CON/models/16SVPC100M) | 16 V | 33.69° | 22/128 | Reject on loop margin |
| [16SVPK220M](https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000C226.pdf) | 16 V | 51.62° | 0/128 | Select C542293 for qualification |

The new Panasonic part keeps the C6 case and [mounting pattern](https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000COL10.pdf). Check the reflow limit and negative marking. The SVPK specification lists 22 mΩ at 100 kHz and a leakage limit of 704 µA. Its 100 kHz ripple limits are 3.30 A through 105 °C and 1.04 A above 105 through 125 °C. The series 0.68 Ω, 1%, 0.25 W resistors constrain each branch to about 0.603 A before derating. Apply the actual spectrum and local temperature. Keep the existing damping network.

At 740 nC, Q/C gives 3.36 mV at 220 µF or 7.4 mV at 100 µF. That calculation misses the effect on the [TLVH431](https://www.ti.com/lit/ds/symlink/tlvh431.pdf) loop. [Loop.tsv](assembly/Loop.tsv) first reproduces the D33 control at 51.61766° with its 6120 Ω and 17620 Ω inputs. The Bench 1 calculation uses 6200 Ω and 17680 Ω. The 128 combinations vary bulk capacitance from 0.64× to 1.44× nominal, local capacitance, total branch resistance (0.67–1.10 Ω), transconductance, two pole factors and bank count. The two 220 µF rows agree because they share that envelope. These are model sensitivities, with no guarantee that the pole assumptions bound real devices.

### Simulated periodic response

The 220 µF candidate passed 1,152 ngspice cases at 40 ns maximum step and 15 selected repeats at 5 ns. Each 4 ms run starts at a DC operating point. The cases pair a 15.5 V span and zero HOT load with one or two banks, or a 19 V span and 30 mA HOT load with two banks. Each includes 33, 60 and 80 kHz, alternating 740 nC pulses per bank, and either zero or 704 µA leakage per bank. The refinement repeats extrema in each load group.

| Quantity | Full grid | Refined subset |
|---|---:|---:|
| Least negative voltage 391 ns to 1.248 µs after dump, target below −1.6 V | −1.89687 V | −1.89671 V |
| Split extrema from 10 µs | −2.33529 to −1.62341 V | −2.33527 to −1.62344 V |
| Maximum shunt current, target below 70 mA | 64.94 mA | 64.93 mA |
| Voltage across ideal bulk element | 1.9434–2.0063 V | 1.9434–2.0063 V |
| Highest RMS current per identical bulk branch | 59.07 mA | 59.04 mA |

The shunt current approaches the solver floor below 1 nA. A positive result there cannot establish continuous regulation. Check recovery, startup, unequal current sharing, common-mode transients and actual capacitor terminal waveforms with real parasitics before qualification.

### Single fault still open

[Screen.tsv](assembly/Screen.tsv) gives passive DC equilibria of 6.94 V and 8.64 V with the corresponding shunt open. At 19 V with resistor extremes those become 7.89 V and 9.75 V. Both are below 16 V. The active circuit may shift them substantially. In the stressed shared case only 4.93 mA of extra net injection would take the linearized network to 16 V. At that point just 3 V remains for the positive rail and U3 can drop out. Model the coupled load and fault duration or provide independent containment. Neither the normal periodic cases nor the passive calculation closes this fault.

## Keep MIC5233 at U3 and U37–U39

[Electrical.md](Electrical.md) still governs the MIC5233 review. Do not restore the TPS70950 with EN wired to IN. [onsemi NCP718ASN500T1G, pp. 2–3](https://www.onsemi.com/pdf/datasheet/ncp718-d.pdf) has compatible pin functions in TSOT-23-5. Its 24 V input and 150 °C junction figures are absolute limits. The electrical table runs to 125 °C, with EN limited to VIN + 0.3 V. The 4/8 µA figures are at no load. The 5 V ±2% specification requires the stated load and input conditions, including 6 V < VIN < 16 V. This excludes the nominal 17 V class feeds at U37–U39. Where applicable, 4.90 V leaves 243 mV above the U14 4.657 V rising screen, versus 168 mV at 4.825 V.

At U3 alone, approximately 15 V after the split, 13.747 mA load, 85 °C local ambient and 235 K/W, illustrative overhead currents give 117.8–118.7 °C for NCP718 and 120.3–124.9 °C for MIC5233. Neither pair bounds actual current here. In particular the 2 mA MIC figure comes from a much heavier load. At 15.9 V the high MIC case reaches 128.3 °C. Verify actual input extremes, loaded current, output stability, thermal path and monitor thresholds before approving either. A single U3 substitution remains possible if this work favors it.

## Two further candidate substitutions

- C12/C13/C19/C20 use [Yageo CC1206JKNPOCBN102](https://yageogroup.com/download/specsheet/CC1206JKNPOCBN102), C113872, 1 nF ±5%, C0G, 1 kV DC, 1206. Confirm repetitive snubber current, temperature and peak voltage. At an assumed 68 V/ns across 1 nF, C × dV/dt alone is 68 A. The DC rating does not establish that endurance. Preserve both 100 nF CT parts C42/C43.
- R175/R182/R187 use [Yageo AC2010FK-073K3L](https://www.lcsc.com/product-detail/C230632.html), C230632, 3.3 kΩ ±1%, 2010. The [AC series rating](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/5562/AC%20Series%2C%20Automotive.pdf) of 0.75 W at 70 °C limits nominal continuous voltage to about 49.7 V even with a 200 V element limit. At low resistance and ignoring LED drop, 24/26.4/30 V give 0.176/0.213/0.275 W. Confirm actual supply, field transients and thermal derating.

## J1 disposition and R5 inspection

Keep the frozen board pending PS2. Prefer a trial of the outward J1 housing on an unpowered sample. A 180° turn about (283.495, 7.5) mm moves the mouth from Y = 12.8 to 2.2 mm. Its rear reaches 13.4 mm, leaving 3.10 mm to RV1 in projection. Confirm actual body, conductor bend, tool clearance, guard and rails. **The terminal positions exchange.** In [J1.tsv](assembly/J1.tsv), outward position 2 lands on PCB 1 at X = 280.955 mm (line to F1) and position 1 on PCB 2 at X = 286.035 mm (neutral). Require a revised assembly drawing, harness labels and independent continuity verification before adopting this option.

[Phoenix 1711725](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-3-2-508-1711725) lists cULus Group B 15 A and Group D 10 A. Only if Group B applies, 15 A true RMS total is an upper bound, including auxiliaries and waveform distortion. At 120 V and PF 0.95 this represents 1710 W input. Even 1800 W input needs 15.79 A. No watt setting or 25 A fuse enforces this bound. Resolve fuse, clip, choke, conductor and fault-current coordination first. For 20 A service redesign the inlet and protection together.

At R5 the 270° library pads 1/2/3/4 lie closest to PCB pads 1/3/2/4 respectively, centers displaced by 0.477–0.611 mm. Verify physical force 1 leg_ret and 4 hv_ret, sense 2 ocp_kelvin_p and 3 ocp_kelvin_n. The different numbering alone cannot establish a reversal. Confirm Kelvin joints and land coverage. At +1% initial resistance and 90 °C, 22 A through the shunt gives 0.489 W and 0.311 W headroom, versus 0.792 W and only 8 mW at 28 A. Establish actual shunt RMS independently of any tank target.
