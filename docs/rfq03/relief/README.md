# J3 routing and return coverage · U209–U211

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The study changes a disposable [U193 controller](../register/README.md) only. Keep J4 disconnected and RFQ 03 unchanged.

## U209 · Move the parts and clear J3 pin 1

The [placement bounds](../j3limit/README.md) motivate moving C44 and J3 by +0.006 and +0.013 mm in board Y. J3 pin 1 ends at (206.250, 23.561875) mm. D3 moves (+0.010, +0.020) mm and D4 moves (+0.015, 0) mm. All four J3 drills follow the footprint.

During development, leaving the ground via fixed gave just 0.1426 mm to J3.1 against 0.150 mm required. KiCad reported that same conflict on six layers. The [trial edit](edit.py) moves the unlocked ground via from (207.050, 24.950) to (207.030, 24.980) mm and updates the connected trace. It checks the saved item inventory and connectivity after refilling.

## U210 · Recover the projected returns

Two exploratory checks narrowed the usable RTD_SCK via movement. At +0.035 mm in Y, the In2 external negative sense trace missed its +0.130 mm projection by 0.000345274 mm². Moving its bend at X 213.800 from Y 24.955 to 24.967 mm fixed that case. The front clock still missed by 0.000000350 mm² despite passing DRC. These discarded probes are development observations. The [replay](run.sh) checks the retained design with the bend and **+0.023 mm** via movement, ending at (209.696, 26.593) mm.

The [routing changes](geometry.diff) affect 20 segments and two vias. Locked items remain fixed. All [eight rear branches](branches.tsv) retain +0.175 mm coverage. The three clock and 22 analog projections retain +0.130 mm, and all 14 supply comparisons reproduce U193.

## U211 · Check the tradeoffs

The expanded KiCad 10.99.0 saved and refill runs and stable 10.0.4 saved run passed, as did DFM and 22 layout checks. Stable retains four project ignores. The [independent geometry checks](inspect.sh) compare 722,152 pairs each at native and rounded via centers.

- The [local drill separation](holes.diff) drops from 1.232789 to 1.213255 mm against a 1.200 mm screen. The [nearby shared ground distance](stitches.diff) improves from 1.631474 to 1.618448 mm. The farthest RTD stitch remains 7.034640 mm away.
- The [positive force length](sweep.diff) within 0.5 mm of digital routing grows from 0.597832 to 0.608347 mm. The external negative sense exposure also increases. Check actual noise with display and rail activity.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. This builds the standalone trial in scratch directory `rescue`, then checks [both edits together](../joined/README.md) and the [combined artwork](../joinart/README.md). Manufacturing remains on hold.
