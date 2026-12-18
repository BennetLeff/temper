# Rim return on In1 · U249–U251

**The disposable trial closes all five remaining nominal RIM_SENSE projection gaps.** Twelve gaps remain with either expanded margin. The new ground windows reduce local copper clearances and need review. Keep J4 disconnected and manufacturing on hold.

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This trial starts from the [U240 controller](../rimnext/README.md) and leaves the original RFQ untouched.

## U249 · Add four local In1 ground windows

The [editor](edit.py) duplicates the priority-1 ground zone settings from J3_RETURN on a scratch board. It checks each new window against other priority-1 and higher copper zones on In1. RIM_FRONT_0 through RIM_FRONT_2 use 0.195 mm local clearance. RIM_FRONT_3 uses 0.175 mm around the In2 exit near (183.7, 39.7) mm. The surrounding plane uses 0.200 mm. No signal, drill or pad moves. Four fixed zone UUIDs preserve plot order across rebuilds.

The [In1 plot](plane-area.tsv) gains 0.106542373 mm² and retains three outlines after union. The [artwork reader](read.sh) expects 90 In1 regions, up from 85, and retains 31 on In4. The [layout report delta](layout.diff) contains only the four new names.

## U250 · Check the clearance tradeoff

The [projection](projection.py) compares saved and exported fills, uses the largest connected polygon on each reference layer and retains the 0.200 mm allowance around the net's own vias and through terminals. The [results](rim-planes.tsv) include the original and both expanded projections.

| Signal layer | Ground | Nominal gaps U240 → U251 | Nominal missed mm² U240 → U251 | U251 gaps at +0.130 mm | U251 missed mm² at +0.130 mm |
|---|---|---:|---:|---:|---:|
| F.Cu | In1 | 3 → 0 | 0.002554719 → 0 | 3 | 0.020488834 |
| In2 | In1 | 2 → 0 | 0.001423906 → 0 | 3 | 0.025426809 |
| In3 | In4 | 0 → 0 | 0 → 0 | 0 | 0 |
| B.Cu | In4 | 0 → 0 | 0 → 0 | 6 | 0.120045871 |

In3 carries no RIM_SENSE segments or pads. In two [in-memory refills](sensitivity.tsv) only RIM_FRONT_3 changes. At 0.195 mm one In2 gap remains, measuring 0.000553268 mm². Even at 0.180 mm a 0.000006489 mm² remnant fails the same test. The 0.175 mm trial clears this spot without rounding away a gap or enlarging the terminal allowance. These trials establish sensitivity for this geometry only. Review the tighter local spacing with the fabricator and retain the U240 fan and rail interference checks. Projection alone cannot establish signal integrity or tolerance to manufacturing variation.

## U251 · Verify exported copper, drills and board identity

The [runner](run.sh) repeats KiCad 10.99.0 expanded saved and refill DRC and 10.0.4 saved DRC with four inherited ignores. All three return zero violations, unconnected items and schematic parity issues. The DFM and 22 layout checks pass. The [comparison](check.sh) requires identical drill data and five unchanged copper layers after timestamp removal, pins [both In1 plots](plots.sha256) and checks the previous clock, RTD, pad and via evidence against U240.

The [board pins](boards.sha256) require the trial SHA-256 `3bbbd56919c8224ff521394cad3b7ac5bc4cf48b6a52112e592484b64ee6eb7d`. From a completed U240 scratch replay, run the following with the same KiCad environment as [the extended replay](../extended.sh).

```sh
root=/Users/bennet/Desktop/temper
study="$root/worktrees/rfq03-integration/docs/rfq03/rimfront"
sh "$study/run.sh" "$root"
```

For a retained trial use `(cd rimfront && sh "$study/check.sh")` instead. This rechecks the pinned evidence and projections without regenerating the DRC reports.
