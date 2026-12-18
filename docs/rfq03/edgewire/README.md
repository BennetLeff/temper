# Supervised feedback line · U475–U477

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep stage15b and R8-VIA disconnected.** J4.1 carries 15 V on stage15b. This study concerns a proposed change to both ends of the [separate U61 and R8-VIA interface](../u61path/README.md). No selection, hardware, firmware or order change follows. Manufacturing and powered tests remain on hold.

## U475 · Separate the line driver from the disable path

[The existing divider](../readback/README.md) cannot meet the combined logic and short requirements in the study. The [new circuit](link.cir) models removing the R146 connection between U40 and J4.1. Leave U40.4, TP19, U22 and U23 serving the local disable path. A new buffered observer would have to sense U40 and the qualified heartbeat without disturbing either. Its output can pull J4.1 toward the common SELV return through 2.2 kΩ or release the wire. There is no galvanic isolation in this model.

On the controller, two 15 kΩ sections in series pull the wire up to the receiver supply. R124, R123 and C97 stay in place. Add two independent 4.7 kΩ pull-downs to the power board's PERMIT net. These enter the high-impedance driver calculation. The pulse tests instead impose an ideal PERMIT voltage. The [encoder](../edgeframe/README.md) supplies the proposed timing. Neither board contains that implementation.

## U476 · Check a hard short separately

At 3.6 V with the PERMIT driver high impedance and J4.1 shorted to J4.9, ignore R103 and both existing gate loads to bound the contribution from the new pull-up alone. The [DC results](bounds.tsv) use 1% extremes against the [0.8 V LOW limit](https://www.ti.com/lit/ds/symlink/sn74lvc1g00.pdf#page=5) within the stated supply range.

| Stress | Settled tied voltage |
|---|---:|
| Both sections and both pull-downs | 0.266407 V |
| One pull-up section shorted or one pull-down open | 0.496101 V |
| Both failures together | 0.872031 V |

The last case loses the guaranteed LOW. With PERMIT driven, the modeled resistive load is at most 1.984 mA including R103 and two existing gate branches. A hard short with the feedback sink active raises it to 3.637 mA. Those figures exclude transient and device input currents. The separate 15 V calculation concerns only the hypothetical 2.2 kΩ leg. It reaches 6.887 mA and 103.306 mW. It says nothing about the controller, clamp current or sink voltage rating. Prevent cross-mating with the incompatible revision.

## U477 · Test the timing assumptions

The [Rust solver](simulate.rs) integrates the two capacitor voltages through each constant-input interval. The [ngspice trace](signals.tsv) provides 201 samples per channel within 0.101 µs of the 10 µs grid. Across 1,005 comparisons the largest residual was 9.165 µV. Five altered decks fail the independent checks.

The 3,456 cases combine six line capacitances, three bridge values (1 TΩ, 47 kΩ and 39 kΩ), three rails (3.135, 3.3 and 3.465 V) and 64 endpoint combinations. They use ±1% resistance, ±5% C97 plus 2 pF, 0 or 50 Ω on-resistance, 50 nA adverse pin current and 1 µA adverse line leakage. Rise includes a 120 mV source loss. Fall starts 50 mV above the rail and allows 100 mV at the sink. Use the [ESP32-S3 input limits](https://documentation.espressif.com/esp32-s3_datasheet_en.pdf#page=65) of 0.75 and 0.25 of supply as screening thresholds.

Through 2 nF the longest modeled rise and fall were 166.632338 and 32.076167 µs, inside the proposed 180 and 50 µs budgets. The unbridged 3 and 5 nF cases miss the rise budget. Actual line capacitance, buffering, U37 drive, startup, charged-wire transients, open-drain leakage, rail sequencing, reverse current, component ratings, EMI and connector keying need verification on an integrated design.

From the integration checkout run `sh docs/rfq03/edgewire/check.sh /Users/bennet/Desktop/temper`.
