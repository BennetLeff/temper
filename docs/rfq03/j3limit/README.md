# J3 placement limits · U203–U205

The power reference is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. This study uses disposable controller copies. The R43 overlay below uses the historical s57/U61 assembly.

**The minimum guaranteed by the local model at ±0.250° rises from 1.000405 to 1.006508 mm.** The new placement also clears 1 mm through ±0.320°. An allowed pose fails at ±0.327°. These are sensitivity calculations. Keep manufacturing on hold, J4 disconnected and the quote unchanged.

## U203 · Find the required movements

On the [U193 board](../regfit/README.md), three [measured poses](parent.tsv) constrain the space between the straight board edge, C44, J3 and D3. For each test, move the two objects toward each other by 0.100 mm along board Y, allowing the edge to move independently. C44 and D3 rotate by the positive test angle in STEP about their own origins. J3 rotates about pin 1, positive for the C44 test and negative for the D3 test.

For the [necessary shifts](required.tsv), keep X fixed and allow each part to move 0 to 0.100 mm in positive board Y on a 1 µm grid. At ±0.250°, a target of 1.006505 mm requires at least **+6 µm for C44, +13 µm for J3 and +19 µm for D3**, all measured from U193. At ±0.300° and a 1 mm target, the corresponding minima are +1, +6 and +10 µm.

The [calculation](limits.rs) checks that the measured surface points are more than 0.100 mm apart along Y in the expected order. Moving inward can only bring those points closer within this window. Moving apart can increase the gap by at most the relative movement. Subtract the measured gap and 0.000001 mm numerical allowance from the target, round each deficit up to the next whole micrometre and accumulate the deficits from the edge. Each pair may use a different adverse pose because the placement must withstand all of them. These lower limits alone do not prove that the shifted parts fit.

## U204 · Bound the routed placement

The [trial origins](pivots.tsv) move C44, J3 and D3 by +6, +13 and +20 µm along Y. D3 and D4 also move +10 and +15 µm along X. The [fresh STEP measurements](measure.sh) check this complete placement separately from the fixed-X argument. The [U180 solver](../anglefit/README.md) covers 36 body pairs and eight rear-body distances to the straight edge over independent rotation intervals. Every pair loses 0.200 mm in the bound for independent radial XY movement of 0.100 mm per object, including edge variation.

| Independent angle | [Minimum lower bound](budget.tsv) in mm | Limiting pair |
|---|---:|---|
| 0° | 1.009999 | C43 and C44 to edge |
| ±0.250° | 1.006508 | C43 and C44 to edge |
| ±0.300° | 1.002201 | C44/J3 |
| ±0.320° | 1.000070 | C44/J3 |

The table rounds down. The [complete comparison](coverage.tsv) records the individual bounds. With C43 fixed, a [specific edge pose](poses.tsv) at +0.250° leaves 1.006513160 mm. Adding the numerical allowance gives an upper bound of 1.006514160 mm on the achievable minimum while that part and edge stay fixed. C44 reaches the same gap. Further improvement requires addressing both edge clearances or changing the assumed variation. At +0.327° on both C44 and J3, opposing translations leave only 0.999914709 mm.

## U205 · Check the housing and withdrawal

The [R43 comparison](fit.tsv) puts J3 7.211875 mm from the modeled power board on the original mounts, below the 8 mm project screen. C42 and C43 remain below 8 mm too. Moving all six supports and the controller forward by 2.5 mm gives 9.711875 mm at J3. At C40 the full-height housing leaves 1.439000 mm and the expanded withdrawal envelope drops from [1.222766 mm](../regfit/fit.tsv) to 1.211878 mm. These nominal assembly distances carry no electrical insulation verdict.

Obtain measured placement, profile and part tolerances, including tilt, solder and board flex. Check the real plug, cable and mounting loads. Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) checks the [routed geometry](../relief/geometry.sha256), uses the [U193 export](../regfit/check.sh) as its parent and compares the [new export](export.sh), witnesses and bounds against the [pinned results](results.sha256).
