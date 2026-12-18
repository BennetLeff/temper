# U4.41 individual openings · U252–U254

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Only the disposable R8-VIA controller artwork is studied here. Keep J4 disconnected, RFQ 03 unchanged and manufacturing on hold.

## U252 · Let each opening use its local clearance

The [U243 rectangle](../windowfit/README.md) leaves 3.613 µm at the land and 4.031 µm to the drilled edges under ±0.050° rotation about (123, 58) mm and an additional 0.050 mm radial movement. Keep those assumptions, the centered 1.400 mm pitch, all drill locations and **7.290000 mm² total opening area**. Change the width and height individually. Coordinates are top-view board X and Y, with Y increasing downwards.

| [Opening dimensions](grid.tsv), µm | X 205.1 mm | X 206.5 mm | X 207.9 mm |
|---|---|---|---|
| Y 48.01 mm | 965 × 839 | 966 × 837 | 965 × 835 |
| Y 49.41 mm | 968 × 840 | 969 × 838 | 968 × 835 |
| Y 50.81 mm | 970 × 836 | 971 × 836 | 970 × 835 |

The minimum outward-rounded land bound is 7.983 µm at the lower right. The limiting drill bound is **7.970 µm** at the center window. The minimum web falls from 0.440 to 0.4295 mm. Individual opening areas now range from 0.805775 to 0.813120 mm². Confirm registration, stencil rounding, transfer and voiding on the hidden joint. These are geometric checks only. They do not remove any nominal via-to-land flags or reduce the fill and cap requirement.

## U253 · Check the maximum with area fixed

The [Rust solver](solve.rs) imports the pinned [U241 geometry](../windowfit/bounds.rs). It checks each corner against the four land edges and inverse-transforms the twelve nearby drills. It checks that an actual endpoint attains the worst computed drill gap. It rounds both minima down to whole nm and subtracts a further 1 nm. The U241 exclusion of more distant drills still holds because half-dimensions never exceed 0.500 mm.

The search admits centered, axis-aligned rectangles with each dimension independently selectable from 800 to 1,000 µm in whole µm. The worst possible inter-window web in this family is 0.400 mm. The land and via tests can therefore be solved separately per window. Increasing either dimension only enlarges the rectangle, so the feasible heights at a fixed width form a prefix. The solver finds the largest feasible height for each width, then sums the nine independent maximum areas.

To check exact area, subtract each feasible rectangle's area from its cell maximum. A dynamic program accumulates all attainable sums of these nonnegative deficits, taking one rectangle per cell. Only deficits up to the excess over 7,290,000 µm² matter. At 7,970 nm the proposed grid attains the desired total. At **7,971 nm** the maximum exceeds it by 3,043 µm², but the [exact sum is unattainable](capacity.tsv). Every stricter threshold is a subset, so 7,970 nm maximizes the conservative integer score within this family. This does not bound shifted openings, rotated rectangles, finer grids or other aperture shapes.

## U254 · Price additional clearance in area

| Required bound | [Maximum individual sizing](alternatives.tsv), mm² | Best common dimensions, µm | Common total, mm² |
|---|---:|---:|---:|
| 10 µm | 7.226276 | 961 × 830 | 7.178670 |
| 20 µm | 6.907377 | 941 × 810 | 6.859890 |
| 25 µm | 6.750147 | 931 × 801 | 6.711579 |

These bounds do not specify supplier capability. A 10 µm target costs at least 0.063724 mm² with independently sized windows in the tested family. The common 961 × 830 µm alternative avoids nine distinct dimensions but gives up 0.111330 mm².

Run the absolute path to [check.sh](check.sh) with `sh` from the U232 scratch plot directory containing [the centered artwork and native land data](plots.sha256). A decoded candidate plot as the sole argument additionally checks all records against the nine proposed dimensions. The five tests cover the baseline, exact threshold, brute-force height comparison, rejection of unmodified squares and rejection of extra records.
