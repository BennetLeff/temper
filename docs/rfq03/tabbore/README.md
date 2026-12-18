# Sensor tab free bores · U547–U549

Keep J4 disconnected and retain the manufacturing hold. The selected native-21 stage15b power PCB remains `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This is an isolated change to the A1-Q1 sensor tab, its two supports at each seat and the [fresh +28 mm panel study](../mountfit/README.md). The RFQ uses Ø2.7 mm holes. Never add the +28 bore to the +29.5 donor. The pilots overlap.

## U547 · Enlarge the three tab holes

The [new variant](board.sha256) starts from the [centred tracks and six courtyard circles](../mounts/README.md). Only H1, H2 and H3 change to a new board-only Ø3.3 mm footprint. Their centres, Ø6 mm courtyards and all components stay fixed. The [KiCad replay](board.sh) runs three stable, three development and three development refill checks with all ignored rules enabled. All nine report zero violations, opens and parity issues.

The [plot check](plots.py) compares 14 exports against the U132 reference after removing only the usual time fields. All four copper layers, both paste and silk layers, outline, plated drill and job metadata match. Only one drill tool and one circular aperture definition on each mask change from Ø2.7 to Ø3.3. The mask and drill readers recover exactly the three original centres. Four controls reject shifted drill coordinates, a wrong mask owner, a changed aperture and a modified copper flash.

## U548 · Allow eccentricity on both sides of the tab

Apply the knob contract P04 minimum of 0.20 mm **radially** to each free bore. The [contract hash](inputs.sha256) binds the original requirement. The proposed limits below are design conditions on finished dimensions including temperature and reassembly. They have no process approval.

| Free bore | Proposed size in mm | Maximum radial offset to shaft | Minimum clearance with Ø2.50 shaft |
|---|---:|---:|---:|
| Tab | 3.30 ±0.10 | 0.10 | 0.250 |
| Front insulating support | 3.40 ±0.10 | 0.15 | 0.250 |
| Rear insulating shim | 3.40 ±0.10 | 0.15 | 0.250 |

Each lower bound is half the minimum bore minus half the maximum shaft and the full offset. The U500 tab gave 0.025 mm and even a centred Ø2.8 support gave only 0.150 mm. The proposed tab fails the screen at 0.151 mm offset and a support fails at 0.201 mm. Enlarging the holes permits **more** free motion. The holes cannot enforce these offset bounds. Demonstrate registration without fixtures and retained alignment after thermal cycling, including the Hall datum.

## U549 · Check grip, bearing area and the new panel

Require flat Ø4.90–5.00 supports and shims, head bearing to at least radius 2.10 and no inner relief past radius 1.90. In the screw frame the largest tab opening reaches radius 1.80 and the displaced support openings reach 1.90. The smallest support outer radius reaches at least 2.30 in every direction. That leaves a common 1.90–2.10 annulus, 2.513274 mm², assuming flat faces. At H3 the largest support reaches 2.75 from the hole axis inside the [2.999597 keepout inradius](../mounts/holes.tsv). At +28 the radius-25 exclusion retains 0.25 if the screw axis stays within 0.10 of its panel datum in addition to 0.15 support eccentricity.

The [OpenCascade check](witness.cpp) rebuilds the four U500 examples using the DXF pattern and the tab's verified H3 location. It shifts the tab +0.10 and the two supports −0.15 and +0.15 relative to the screw. All [36 free-bore clearances](witness.txt) are 0.250 mm. The smallest tip gap stays 0.315 mm. These envelopes do not resolve hand assembly, washer or thread strength, usable engagement, bearing pressure, magnetic response, manufacturing tolerance capability or the rest of P01–P05. Any adopted revision must also update the upstream hole generator and drawings.

Run `sh docs/rfq03/tabbore/check.sh /absolute/path/to/temper` with both pinned KiCad versions, Rust and OpenCascade. All modified files and plots stay in scratch.
