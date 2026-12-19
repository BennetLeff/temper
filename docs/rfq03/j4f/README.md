# J4-F · 19 December 2026 · Mac layout experiment

**Do not build or mate.** The original stage15b still supplies 15 V on J4.1. Only this disposable power-board design removes that connection. The later [G3 schematic](../j4g/README.md) has no layout. Never use this PCB as its matching board.

## What changed

The [Atopile patch](../j4fowner/source.patch) starts at the frozen power stage, keeps the local bias veto and uses U56 and R154/R155 to return the qualified grant on J4.1. U60/U61 require two rising edges before a fresh request. U63/U64 count falling edges after the request. U69 clears that count if either buffered command or the latch drops. U66 compares the grant with the local output ahead of the resistors. Its RC filter delays disagreement detection. Neither the two buffers nor the local oscillator establish an independent command. The [event comparison](post_reset.txt) retains shared J4.9 and U65 failures and an interval before RC settlement.

The [layout preparation](base.sh) uses the stage15b study cleanup and U26 patches. The [board fingerprints](board.sha256) identify this Mac copy. It retains 1,068 original numbered pads in place. Of the original 15 V export, only PS1.4 and board test point TP12 remain on that net. All sixteen J4 roles matched the controller map in the experiment. Electrical compatibility and timing remain unqualified. The placement screen compared 171 proposed pads with retained copper in 41,101 checks. C173.2 to the CT_MON via improved from −0.040000 mm to 1.051460 mm.

## Verification

- Atopile 0.2.69 resolved 398 parts, 226 nets and 1,182 pins. The owner-source check rejected 18 net mutations and two incorrect MPNs. The board check rejected eight altered records and the earlier C173 placement.
- KiCad 10.0.4 [full DRC](drc.json) had zero violations, zero opens and zero parity differences. Both 8 mm creepage rules remained enabled. Five inherited ignores cover missing courtyards, track centering on vias, tuning geometry, footprint filters and footprint types. The CLI reported a missing lock during cleanup after saving the report and returned success. A separate rebuild reproduced all seven hashes.
- [ERC](erc.rpt) had zero errors and 71 warnings. Nine are ground pin warnings and 62 are isolated labels. The [eight additions](added.labels) are seven unused logic pins and the now-local 15 V rail. None of these checks qualifies the insulation system or transient response.

See [replay commands](../j4g/README.md). This branch includes the additional post-request delay previously flagged in U733. The original controller startup deadline is still an open constraint.
