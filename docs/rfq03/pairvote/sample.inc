* Illustrative clocks. The two observation registers never delay invalidation.
VtickA clock_a 0 PULSE(0 3 45n 0.1n 0.1n 100n 250n)
VtickB clock_b 0 PULSE(0 3 81n 0.1n 0.1n 100n 263n)
aClocks [clock_a clock_b] [tick_a tick_b] sense
aClearA [trip_a ~qa ~qab] hold_a gate
aClearB [trip_b ~qba ~qb] hold_b gate
aSampleA one tick_a NULL hold_a first_a NULL mem
aSampleB one tick_b NULL hold_b first_b NULL mem
aReadyA first_a tick_a NULL hold_a ready_a NULL mem
aReadyB first_b tick_b NULL hold_b ready_b NULL mem
