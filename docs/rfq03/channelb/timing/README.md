# When could bias disappear before BR1 stops receiving line power?

**Offline sensitivity study only. Keep the boards disconnected. Hold powered testing and manufacturing.** No timing in this study is a component specification or a safe delay.

At 10 ms of **assumed** bias hold after PS2 input loss, commanding both feeds open together puts bias loss at or before BR1 feed extinction in 9,306 of 36,000 grid cases. In 6,554 cases a rectified line crest is still possible at or after that loss. These counts describe the grid, not failure probabilities.

A concrete example starts at a line voltage zero. Suppose the PS2 path stops conducting at 5 ms and BR1 at 30 ms. With that 10 ms hold, bias disappears at 15 ms. Further voltage crests occur at approximately 20.83 and 29.17 ms. A crest is only a possible recharge event. The bridge can conduct between crests, and stored bus and tank energy can persist after interruption.

## Assumptions and controls

- Time zero is the opening command. Detection and electronic inhibit delays are outside the model. The single effective contact on each commanded branch parts after 5, 10, 20 or 30 ms. The conducting path ends at parting, 2 ms later, or at the first line voltage zero at or after parting. Those three illustrative arc assumptions omit current phase, bounce and restrike. A voltage zero carries no guarantee of extinction.
- The model sweeps 250 equally spaced phases over a 60 Hz half-cycle in exact 1/30 ms ticks. Both branches see the same phase. Each BR1 row in [results.txt](results.txt) covers 250 phases. The count includes crests strictly after the command through feed extinction, including an endpoint tie. The latest crest is the maximum across phases. A tick-by-tick scan checks both count and last crest.
- In the simultaneous command rows each branch independently takes one of 12 timing combinations. The second scenario removes PS2 input at time zero with the line still live, as could occur through the thermal loop. Each case adds 0, 10, 50 or 200 ms to PS2 input loss to represent loss of the first required bias rail. The gap is the largest positive interval from that loss to BR1 feed extinction, clipped at zero.
- Opening BR1 alone retains the PS2 input if the line and thermal loop remain intact. Continued bias is an assumption. A welded sole BR1 contact leaves the line available indefinitely. Loss of mains at time zero removes both inputs even with a weld. The checks cover these cases separately from the finite grid.

Run `bash check.sh` with Rust to regenerate the report in scratch space and compare it with the saved result. The model omits filter storage, backfeed, PS2 dynamics, actual gate clamping and sensor validity. Even a zero count says nothing about residual voltage or safe rearm. Independent evidence of interruption, bias and stored energy remains necessary.
