# Earlier guard action at the two vetoes · U718–U720

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep J4 disconnected. Manufacturing and powered testing remain on hold.**

**The direct connection shortened the simulated pulse by 2 ns in comparable full-swing cases. It did not prevent late admission.** These are logic observation signals, with idealized gates and DAC bridges. Neither the pulse width nor the voltage is a driver measurement.

## U718 · Expose each guard directly to both contributions

The [overlay](direct.rs) starts from the [six-edge experiment](../grantrace/README.md). It adds both guard levels to the DIS logic and the input mask without removing the asynchronous clears. A withdrawal can reach those contributions without waiting for the intermediate trip gate. The final observer is unchanged. No new source of authorization or independent fault detector is assumed.

## U719 · Measure the same loss on either input

Measure the healthy grant G on both legs, place the hypothetical loss at G − 500 ns, then present the falling guard after the listed delay. Test each guard with both contributions intact and with each individual bypass. The [two-leg results](results.tsv) cover six healthy controls and 48 withdrawals per maximum time step. Each row in the table below applies to all six configurations. The earlier reference measured guard B.

| Detection and transport delay | Earlier width, ns | Direct width, ns |
|---|---:|---:|
| 490 ns | Suppressed | Suppressed |
| 495 ns | Untested | Partial transition |
| 497 ns | 4.5 | 2.5 |
| 500 ns | 7.5 | 5.5 |
| 510 ns | 17.5 | 15.5 |
| 1,300 ns | 807.5 | 805.5 |

## U720 · Keep partial transitions separate

At 495 ns both observation bridges reach about 1.56 V before reversing, crossing 1.5 V twice without reaching 3 V. Reporting the width rounded to one decimal place would make the partial transition look suppressed. The table uses NA for these six histories. Thirty-six other histories reach the high rail and six stay below 0.01 V. The model leaves out driver thresholds, analog pulse transfer, input loading and rejection of narrow glitches. No physical clock or guard response bound follows.

Run `sh docs/rfq03/directguard/check.sh` to compare transcripts at 1 ns and 0.25 ns maximum steps. Use `sh docs/rfq03/directguard/review.sh` for the 21 offline groups since U633, with the [previous dependencies](../pairvote/README.md). Run the [native identity check](../biasmemory/native.sh) separately. The earlier 97 suites remain a distinct record.
