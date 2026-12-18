# Checking the feedback at startup · U481–U483

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep stage15b and R8-VIA disconnected.** J4.1 carries 15 V on stage15b. This study concerns a proposed change to both ends of the [separate U61 and R8-VIA interface](../u61path/README.md). No selection, hardware, firmware or order change follows. Manufacturing and powered tests remain on hold.

## U481 · Reproduce the single-level failure

The [host fixture](challenge.c) uses the existing simulated R8 binding, GPIO35 and GPIO36 assignments and a disposable firmware checkout. It asserts that the default configuration remains INHIBITED. Commissioned mode is confined to the fake hardware fixture. No capture implementation exists on a device.

The [comparison](outcomes.tsv) covers 18 cases in each build under address and undefined-behavior sanitizers. The existing logic accepts a HIGH at the final read even for an open sink, a hard bridge or a single rise. The old 47 kΩ case uses a synthetic monotone step consistent with [the two U458 samples](../u61path/README.md). No continuous historical trace was measured. Removing the level callback exercises the optional-reader behavior of the generic binding. It makes no claim about an absent reader on a fitted R8.

## U482 · Require both readers

The [trial patch](frame.patch) checks both callback pointers before requesting RUN. With either missing, there are zero simulated gate rises. After the existing delay it requires a successful final HIGH and a valid [capture](../edgeframe/README.md) tied to the observed gate edge and the current attempt. A missing capture, a changed sample, lost PERMIT or a stale anchor forces refusal. A refusal after RUN withdraws the gate before restoring idle qualification. Keeping the request asserted produces no repeat start in the next 30 ms.

## U483 · Reject stale attempts

Withdrawing the first successful request and reusing its stored frame for the second one fails even when the anchor is updated. Intact and working 47 kΩ traces still pass. Exact imitation also passes. The frame alone leaves an interval between checking and releasing outputs. [The next trial](../runproof/README.md) injects faults in that interval. A real implementation would need independently timed capture, a consistent snapshot, bounded execution, wrap handling and a proven independent trip.

From the integration checkout run `sh docs/rfq03/edgebind/check.sh /Users/bennet/Desktop/temper`.
