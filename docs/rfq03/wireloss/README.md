# When PERMIT loses drive · U493–U495

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep stage15b and R8-VIA disconnected.** J4.1 carries 15 V on stage15b. This study concerns a proposed change to both ends of the [separate U61 and R8-VIA interface](../u61path/README.md). No selection, hardware, firmware or order change follows. Manufacturing and powered tests remain on hold.

## U493 · Check a charged cable

The [previous static screen](../edgewire/README.md) found 0.872 V with a hard bridge, one of two 15 kΩ sections shorted, one 4.7 kΩ pull-down open and no credit for R103 or the gate loads. The [new ngspice comparison](loss.cir) starts the tied pair, C97 and the input capacitors charged. At time zero the PERMIT driver is high impedance and the feedback sink is open. The two shorted conductors share 4 nF. All returns are ideal. The reduced comparison retains R124, R123 and C97 plus 2 pF and injects an assumed 25 µA into the tied node. The 4.7 kΩ option still has 0.978 V at 100 µs under this stress.

In the trial, both supplementary shunts change to 2.2 kΩ. With one open, one shorted pull-up section, 1% adverse tolerance and the same 25 µA, even ignoring the R124 branch gives 0.516877 V settled. An extra 1 µA through R135 adds up to 0.101 V at U46. With the driver sourcing, a hard bridge and the sink active, the separate 3.6 V resistive load calculation including R103, both existing pull-down branches and the leakage allowance reaches 5.420 mA. This does not include line charging or establish a drive-voltage guarantee.

The [solver](loss.rs) reuses the two-node equations and compares both reduced circuits at 50,026 ngspice time points. The largest absolute residual was below 0.01 µV. The [3,200 cases](results.tsv) use five combined wire loads, five initial voltages from 3.0 to 3.6 V, one or two surviving resistors of each type, ±1% pull-up, pull-down and R124, 952 or 1,052 pF on the pin and ±25 µA. R123 is fixed at 1.01 MΩ. Through 4 nF, all crossed 0.8 V within 24.643 µs. At 10 and 20 nF some exceed a provisional 50 µs observation window. This window carries no shutdown or compliance claim.

## U494 · Reject a resistor-only change

The loaded instance restores R103, both 101 Ω series branches, both 101 kΩ pull-downs, R135 and illustrative 5 pF gate inputs. It adds 1 µA at U46. The [verified endpoint list](../u61path/endpoints.tsv) identifies U22 and U23 as SN74LVC1G00DBVR. In this stress their inputs take 12.398 µs to cross from 2.0 to 0.8 V, averaging 10,332 ns/V. [TI, recommended operating conditions, page 5](https://www.ti.com/lit/ds/symlink/sn74lvc1g00.pdf#page=5) specifies at most 10 ns/V around 3.3 V. The large discrepancy survives 2 ns sample quantization. The old NAND inputs cannot be credited with defined behavior during this modeled decay. A static LOW does not establish a clean transition.

## U495 · Evaluate Schmitt inputs at one supply point

Consider [SN74LVC1G132](https://www.ti.com/lit/ds/symlink/sn74lvc1g132.pdf#page=6) Schmitt NANDs for the two existing NAND functions and an [SN74LVC1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf#page=6) noninverting Schmitt buffer before [U9.2](https://www.ti.com/lit/ds/symlink/sn74lvc244a.pdf#page=12). U46 already has Schmitt inputs. This comparison assumes 3.0 V supplies, 2.4 V driven HIGH and 0.4 V driven LOW, reference values at ±16 mA from [the U37 table](https://www.ti.com/lit/ds/symlink/sn74lvc1g08-q1.pdf#page=6). It applies the threshold bounds at that supply only. Each NAND input receives a 1 µA adverse current allowance. The buffer is directly at the driven node. The same 25 µA total budget and extra 1 µA at U46 apply in the discharge case.

At these levels the driven voltages clear the rising and falling thresholds. In the loaded replay both leg inputs fall through the minimum falling threshold by 12.871 µs, the new buffer by 11.979 µs and U46 by 15.679 µs. These times end at the inputs. There is no model of the new gates' propagation, output shape, common-mode behavior or shutdown effectiveness. Five altered decks are rejected.

**Keep this as a design candidate.** The check needs thresholds throughout the real rail and temperature range, leakage on partially powered branches, driver and load margins, buffer placement, single failures, transient sources and a measured fault withdrawal budget. Simultaneous loss of both shunts, a driven short to supply and misconnection to 15 V are outside this analysis.

From the integration checkout run `sh docs/rfq03/wireloss/check.sh /Users/bennet/Desktop/temper`.
