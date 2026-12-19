# Single-connector power-board review

**Experimental copies only. Keep J4 disconnected. No order, fabrication or powered test.** The selected stage15b board puts 15 V on the unmodified controller's readback input. The change below belongs only to a separate design.

## J4-A

The [Atopile patch](../j4owner/source.patch) changes J4.1 from the PS1 supply to buffered status. U59 conditions the request and U54 remembers the rising request until clear. U55 now controls both R6 and R14. U56 drives J4.1 through R154 and R155. R153 loads the incoming command. U40 retains its direct veto. See [receiver limits](../j4receiver/README.md) before interpreting the 2 ms readback.

The [layout adapter](kicad.py) starts from the [U62 cleanup](../native/README.md) on a disposable copy. It preserves PS1.4 to TP12, removes the rest of the old 15 V export, splits the command path and reassigns TP17 to qualified permission. It extends the existing provisional SELV-to-HOT rule to every new net. The [router](route.rs) searches a local 0.1 mm grid on the outer layers with connections to the existing inner supply planes. KiCad checks the refilled result. The [independent comparison](verify.rs) checks the source delta against the schematic, numbered pads and original R8-VIA connector. No producer placement or copper JSON has been promoted.

An earlier diagnostic showed a C167 courtyard overlap. Moving the capacitor and using distinct UUID generation seeds removed the observed duplicate IDs. The corrected board had zero opens and zero ERC errors. Three single-pin labels were added to the existing 63 warnings. Two are unused logic pins. The third is the now-local 15 V rail whose test point exists only on the board.

The [startup model](history.cjs) deliberately retains counterexamples. U53 can assert on clear release with A low and B high per [TI table 7-1](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf#page=13). The model includes no analog delay or setup and hold. No local oscillator proves a remote monitor is working.
