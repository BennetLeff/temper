# Clock limits and late withdrawal · U699–U708

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep J4 disconnected. Manufacturing and powered testing remain on hold.**

These calculations extend the [two-edge trial](../pairvote/README.md). Run `sh docs/rfq03/clockbounds/check.sh` for the [width model](widths.cjs), [relative timing](relative.cjs) and [expected output](results.txt). Both are standalone numerical checks. No board or firmware implementation is implied.

## U699–U705 · Check clock speed and the decision window together

**Five fresh rising edges per path are worth testing in the circuit model.** With the timing limits below, a path becomes ready between 660 ns and 3,810 ns after both approvals. That leaves 60 ns for unmodeled delays in the 1,100 ns withdrawal example. A 1,300 ns guard delay can still let a request through. These are calculations for a hypothetical receiver, with no hardware qualification.

### U699–U700 · Bounds on each completed level

Use the two RC nodes per clock from U697. During each level one capacitor charges toward 3 V through 990–1,010 Ω and 950–1,050 pF. The opposite capacitor discharges through a 10 Ω switch while its charge resistor remains connected. Start after a verified long LOW with the HIGH timer discharged. At each transition check the completed level before counting the edge. A missing, short or excessive level must invalidate the pending grant on both paths. Detecting a missing edge separately is an assumption here. An omitted pulse can merge two levels without crossing either width threshold. A stopped clock needs an upper threshold that can trip between edges.

The proposed thresholds and ±2 ns interval error are sensitivity assumptions. They do not come from measured electronics. The RC charging time constant is 940.5–1,060.5 ns. During discharge the asymptote is at most 30 mV and the time constant at most 10.5 ns.

| Level | Hypothetical minimum threshold | Previous level at least | Highest starting voltage | Earliest passing width | Conservative minimum |
|---|---|---:|---:|---:|---:|
| HIGH | 0.24–0.26 V | 100 ns | 30.263 mV | 66.885 ns | 65 ns |
| LOW | 0.35–0.37 V | 65 ns | 37.362 mV | 102.885 ns | 100 ns |

For a previous interval of duration d ns, the upper bound on starting voltage is 0.030 + 2.970 × exp(−(d − 2)/10.5). For initial voltage v and threshold u, charging takes RC × ln((3 − v)/(3 − u)). Subtract 2 ns for earliest acceptance and add 2 ns for latest acceptance. Each bound supplies the premise for the other after initialization. An unknown initial charge, a skipped transition or continued use of an invalid interval breaks that argument.

### U701 · A fast clock can still pass

At 990 Ω, 950 pF and the lower threshold values, 72 ns HIGH and 110 ns LOW pass 16 consecutive modeled cycles. This 182 ns period is faster than either nominal clock. It illustrates why rejecting the earlier 125 ns example alone is insufficient.

### U702 · Count complete intervals on each path

With both approvals present at zero, a first rising edge can arrive almost immediately. Four fresh edges include only three complete periods. Five include four, giving a conservative lower bound of 4 × (65 + 100) = 660 ns per path, including when the other veto is bypassed. Both clocks in this phase sweep have 182 ns periods. Each row covers 33,124 phase pairs on the 1 ns grid, with both vetoes intact and ties unresolved.

| Guard transport after loss | Arrival relative to approval | Fresh edges | Both paths ready first | Ties |
|---|---:|---:|---:|---:|
| 1,100 ns | +600 ns | 4 | 2,809 | 107 |
| 1,100 ns | +600 ns | 5 | 0 | 0 |
| 1,300 ns | +800 ns | 5 | 5,041 | 143 |

### U703–U704 · Prevent a slow clock from missing the window

The previous slow corner at 1.92 V admits a 1,050 ns HIGH and a 1,050 ns LOW. Five edges with the first at +1,800 ns give readiness at +10,200 ns. That misses even a full [10 µs grant window](../capture/README.md).

An illustrative upper trip threshold of 0.80–0.90 V yields a calculated earliest cutoff of 277.712 ns and latest of 380.254 ns. Both nominal levels fit. Bounding each accepted level by 381 ns gives at most 762 ns per continuously valid cycle. Five edges then take at most 3,810 ns, including the first partial cycle. If the full 10,000 ns is available, 6,190 ns remains for approval arrival and downstream logic. A grant arriving partway through the window has less time. Any invalid interval must cancel that attempt. This calculation does not authorize extending the deadline.

### U705 · Regression checks and remaining conditions

The separate JavaScript recurrence accepted all 256 nominal cases, rejected 15,872 cases spanning all 124 positive whole-nanosecond splits of a 125 ns period, and rejected 384 long-level cases. The grid uses endpoint values for R, C, the three thresholds and both timing errors. Six deliberate changes failed checks, including relaxed minimum thresholds, excess timing error, elevated discharge voltage, the previous upper threshold and counting one fewer edge.

The calculation assumes every edge is observed where the registers see it, invalidation wins at a decision boundary and both paths have independent authority to deny. It cannot detect a break after an upstream monitor or distinguish matching false commands. The next circuit replay needs to test comparator and reset timing, a missing transition, clock changes during an attempt and the timing of the final inhibition.

## U706–U708 · Which event sets the deadline?

**A startup delay only protects against a fault that occurred early enough.** Let G be the instant when permission would appear in a healthy attempt. A loss 500 ns before G reaches the veto at G − 500 ns + D, where D is the detection and transport delay. When D exceeds 500 ns, the healthy and failed attempts look identical to this logic at G. Increasing the wait moves G and leaves that interval exposed.

### U706 · Hold the loss fixed relative to approval

For loss 500 ns before approval and D = 1,300 ns, the guard arrives at +800 ns. Under the conditional 165–762 ns period limits, n fresh rising edges require at least (n − 1) × 165 ns and at most n × 762 ns. Six through thirteen edges fit strictly between 800 ns and 10,000 ns when the entire window is available. At six edges the lower bound exceeds 800 ns by just 25 ns. Thirteen edges leave 94 ns before expiry. These figures exclude downstream delays and do not select a hardware setting.

### U707 · Move the loss to 500 ns before the healthy grant

At 182 ns on each clock, with 1,300 ns transport and both paths intact, the same phase pairs give different outcomes when the event used as the reference changes.

| Rising edges | Permission first with loss before approval | Permission first with loss before grant |
|---|---:|---:|
| 4 | 33,124 | 33,124 |
| 5 | 5,041 | 33,124 |
| 6 | 0 | 33,124 |

The grant-relative calculation also covered 250 and 263 ns clocks, each single bypass, five edge counts and seven delays. All 10,381,770 cases followed the same ordering. At 490 ns the guard arrived first, 500 ns gave ties and 510 ns or longer gave permission first. These cases verify the timing identity. They provide no independent physical evidence.

### U708 · Fix the loss at one absolute instant

For an example with no phase-dependent choice of loss, use the nominal clocks, five rising edges and loss at +700 ns for every phase pair. A 510 ns delay puts the guard at +1,210 ns. Both paths finish earlier for 32,813 pairs, simultaneously for 367 and later for 32,570. The early count also follows from 209 × 157. The failure persists even when the loss instant is fixed across the grid.

**Decision** — Keep clock qualification as a startup check. Give it no credit for independent fault interruption. The next circuit test should hold the grant-relative loss fixed while varying receiver delay and bypassing each veto in turn. A separate measurement must bound the time from the actual fault through detection, inhibition and current decay. The 500 ns example supplies no product safety limit.
