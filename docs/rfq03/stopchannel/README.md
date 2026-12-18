# Independent Stop channel · U466–U468

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep J4 disconnected and manufacturing and powered tests on hold.** The proposed Stop circuit exists only in simulation. It would require a new UI, harness and controller revision. The quoted hardware, firmware and power board remain unchanged.

| Input | SHA-256 |
|---|---|
| R8-VIA controller PCB | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |
| UI PCB | `6c56d55e49aab57f9a1e442295cd3f46e9f3c895fcc32295e9ea4c0e7dd9fefa` |
| Quote archive | `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c` |

## U466 · No independent Stop conductor

The [62-terminal comparison](contacts.tsv) checks the schematic and physical pads on both boards. The UI Stop switch SW2 has four pads but only two terminals. It grounds BTN_STOP_RAW. R5 pulls that signal up, R2 connects it to expander U1.11 and U6 provides protection. U1.8 is alone on its interrupt net. The [previous replay](../stopproof/results.tsv) admitted a false release, then missed all ten late Stop phases with GP1 stuck high.

Preserve the part-number distinction. The native switch value is Y31B13136FPLFG. The [quote](../parts/requirements.tsv) lists Y31B11117FPLFS and KSC321GLFS, which [TME lists as a single normally open switch](https://www.tme.eu/en/details/ksc321glfs/microswitches-tact/c-k/ksc321g-lfs/). Neither source provides a second independent pole on this PCB.

All 12 J7 contacts are assigned. J7.1 ends in C11 and R23 on the UI and is driven by the controller’s 5 V regulator U16. Pins 3, 5, 8 and 11 are returns. Reusing a supply or a return would change the electrical interface and introduce incompatible cross-mating cases. Keep all 12 existing roles. A separate keyed pair avoids relying on UI supply, expander, SPI or a shared UI return for the new observation. This costs a connector at each end and two new conductors. Both ends need mechanical and electrical review.

## U467 · Supervise the pair

Retain the original normally open GP1 path. Specify a separately wired, normally closed contact operated by the same Stop actuator. Require a contact system appropriate for very low currents. The [candidate model](line.cir) puts a 1 kΩ resistor in series with the parallel combination of that contact and a 3 kΩ resistor at the switch end. Both wires return to the controller. There, terminal A has a 1 kΩ pull-up and terminal B a 1 kΩ pull-down. Separate window detectors compare each node with fractions of the same supervised rail. Only the released window permits continued operation.

| Line condition | Nominal A / B at 3.3 V | A window relative to rail | B window relative to rail |
|---|---:|---:|---:|
| Released | 2.20 / 1.10 V | 0.60–0.73 | 0.27–0.40 |
| Pressed | 2.75 / 0.55 V | 0.77–0.90 | 0.10–0.23 |
| Open conductor | 3.30 / 0 V | ≥0.95 | ≤0.05 |
| Shorted pair | 1.65 / 1.65 V | 0.44–0.56 | 0.44–0.56 |

All other combinations veto. The [calculation](trial.rs) checks 256 endpoint combinations per class with ±1% resistors, 0–20 Ω total lead resistance, 0–10 Ω closed contact and ±2% of rail combined error at each window. Some endpoints duplicate when a parameter is disconnected. These are assumed budgets. The four classes remain separate at those extremes. A forced rail on either sense node also leaves the released window. The fifth ngspice case shows a limit. With Stop pressed, a 1⅓ kΩ shunt across the 4 kΩ end network reproduces exactly 1 kΩ, hiding the press. A welded secondary contact can do the same.

The [transient model](pulse.cir) tests equal shunt capacitance at the two nodes, nominal resistors and ideal switches. The differential time constant during a press is (1 kΩ in parallel with 2 kΩ) times each capacitance. The eight ngspice extrema agree with the exponential solution within 5 µV. At 10 nF per node a 4 µs opening reaches 0.741865 and 0.258135 of rail. Opposing errors of −0.02 and +0.02 leave both readings inside the release window. At 5 nF the same pulse leaves that window. A 12 µs pulse leaves it in both cases. These widths are stress cases from [U422](../stopcapture/README.md). A window crossing alone does not prove a comparator or latch will catch a pulse.

## U468 · Veto and rearm contract

A new controller would need a hardware latch that defaults to inhibit. Any departure from the released window, loss of supervisor health or loss of the qualified supply must asynchronously trip it. Preserve every existing trip. Two places to enforce the veto in a revised schematic are the path from U24.4 to [U20.6 active-low clear](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) and the RUN_EN branch entering [U37.2](https://www.ti.com/lit/ds/symlink/sn74lvc1g08-q1.pdf). Both would require new logic with a defined inhibited state during loss of power. RUN_EN also feeds U42 and those existing loads must be preserved. Neither path exists on R8-VIA. No conductor is to be bridged. The intentionally independent veto must remain effective with a completely frozen UI poller.

The host model produces a diagnostic token only. A physical implementation would need a separately verified fresh reset sequencer with continuous health evidence as described in [the reset study](../history/README.md). The simulation assumes that evidence as an input. It requires 15 trusted samples each of release, press and release from both paths, then a fresh manual confirmation and reset event while off within 1,000 model ticks. Direct profiles cannot arm it. One tick represents 1 ms for the challenge. The counts are experimental. Health loss, a reported UI outage or a software Stop also removes the token. A silent stale expander alone cannot be distinguished from a valid release until the independent contact changes.

The [results](results.txt) cover all 668,800 combinations of one-step transitions from 1,045 phase and age states, 62 challenge controls and ten event phases per veto condition. An already recognized Stop, open, short or invalid code removes the token in all ten phases despite frozen GP1 and SPI. Release alone never restores it. The event model assumes ideal asynchronous capture. A mechanically jammed actuator, a stuck released comparator plus a hidden GP1 demand, or a shared downstream logic failure remains outside the protection demonstrated here.

Before any adoption, verify switch force, travel, contact life, wetting current, isolation between contacts, cable capacitance, fault impedance, connector fit, EMI, window thresholds, startup and brownout behavior, minimum captured pulse, reset timing and the physical shutdown path. This study makes no safety or compliance determination.

## Replay

From the integration checkout run `sh docs/rfq03/stopchannel/check.sh /Users/bennet/Desktop/temper`. The [runner](check.sh) uses KiCad and pcbnew 10.0.4, Rust 2021 and ngspice. It pins both source sets and checks four changed terminal records, five corrupted DC readings and one altered transient. The original quoted files are read only.
