# Rear polarity on the U337 controller · U352–U354

**All four TVS cathodes match their J3 signal pads in the local plots.** The original RFQ has these parts on the front. Supplier interpretation of the rear placement remains unverified. Keep J4 disconnected and manufacturing on hold.

## U352 · Recover pad identity

The [reader](read.sh) exports the schematic netlist, copper, mask, paste, rear legend and native positions from pinned copies. The [comparison](inspect.rs) follows C42–C45 and D2–D5 from the original front copper through the [placement changes](../placementdelta/changes.tsv). All 16 numbered pads preserve signal and ground assignments. The distance from C42.1 to J3.1 is 2.987670 mm centre to centre.

## U353 · Check both views

The [results](results.tsv) use the placement export convention with negative board Y. Each trial diode has zero rotation and pad 1 at lower board X. On a horizontally mirrored view from underneath, that is the right-hand pad. The separate KiCad export with bottom X negated confirms this sign change. Do not apply both conventions to one file.

With centres aligned, the archived C61148 pad geometry differs by 12.286 µm per pad from the trial, versus 1,411.209 µm for reversed assignment. This checks the numbered geometry only. Verify the supplier's actual bottom-side rendering, package and orientation before ordering.

## U354 · Check the visible polarity marks

The closed bar is at each cathode. Nominal legend-to-mask and bar-to-mask gaps are 190 and 200 µm. The [replay](check.sh) rejects eight deliberately altered inputs after checking the file hashes. It takes the absolute U337 directory and original Temper root. No upload or assembly approval is implied.
