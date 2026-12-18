# R86.1 and mask sensitivity · U333–U335

**Moving one unlocked via reduces the projected peak front overlaps from 173 to 172 at 50 µm of common mask travel.** The nominal 166 hits remain. The dominant sensitivity above this range comes from the locked via population. Keep all 1,328 vias filled and capped, J4 disconnected and manufacturing on hold. The trial uses the [U324 controller and U325 output](../rimland/README.md). The RFQ originals remain separate.

## U333 · Refine the search on the current layout

The [search](search.sh) joins native coordinates to the 213 previously clear front holes within 100 µm of an opening. Twelve are within 50 µm. Of the 213, 125 ground and 76 v3v3 vias are locked. The other twelve are unlocked. The [U302 selector](../viascan/README.md) retains all prior moves including FAN_TACH, its excluded nets, 0.250 mm growth limit, trace angle checks and 0.500 mm proximity screen.

Neither the 50 nor 25 µm search adds a move. The 10 and 5 µm grids find the same [R86.1 option](initial.tsv), with 160.249 µm drill reserve. Tightening the same-net reserve screen from 160 to 165 µm on the 5 µm grid selects [one move](moves.tsv) from (36.200, 52.300) to (36.335, 52.165) mm. The front drill-to-mask gap grows from 30.987550 to 165.249000 µm. The projected route grows by 0.239200 mm. The [five measured geometry comparisons](predicted.tsv) show the rear ct_mon trace's minimum gap to pwm_hb increasing from 0.325000 to 0.418430 mm. The via gap to pwm_hb grows slightly, from 0.473528 to 0.474971 mm. Verify current-sense noise separately.

## U334 · Apply diameter scenarios to the common mask shift

The [artwork model](art.sh) updates one drill in copies of the native and plotted inventories. All openings remain fixed. With 300 µm holes, [11 clear holes](mask.tsv) can individually reach front mask openings within 50 µm and 212 within 100 µm. The [whole-micron sweep](grid.tsv) gives peak counts of 172 and 355. All [380 reachable pairs](nets.tsv) through 100 µm have matching nets at this diameter. The larger-hole scenarios below assess counts only.

The [continuous solver](limits.rs) compares every displacement in each disk, including between whole-micron grid points. All counts below are maximum distinct holes touching an opening on the front. The rear stays clear through 100 µm for these three diameters. Tangency counts as contact.

| Common translation radius | Ø300 µm | Ø310 µm | Ø325 µm |
|---|---:|---:|---:|
| 0 µm | 166 | 166 | 169 |
| 50 µm | 172 | 172 | 172 |
| 55 µm | 172 | 172 | 296 |
| 65 µm | 172 | 296 | 356 |
| 100 µm | 355 | 355 | 359 |

Only 300 µm is specified by the plot. The other diameters are hypothetical probes. The model grows every opening radially by half the diameter increase, which gives the same intersection test as growing the hole. At Ø325 µm the openings near C85.1, U23.13 and U3.1 reach three extra holes even with no translation. [Added and lost counts](limits.tsv) always refer to the original zero-shift Ø300 µm geometry. A separate maximization finds the most new contacts, since some old ones can disappear.

## U335 · Bound the onset of simultaneous overlap

Each entry is a displacement interval in µm. The lower endpoint excludes the target count for **every** common shift within that radius. The upper endpoint admits a witness. This is a geometric comparison, with no process or acceptance limit implied.

| Projected threshold | Ø300 µm | Ø310 µm | Ø325 µm |
|---|---:|---:|---:|
| First new locked hole | (17.95, 18.00] | (12.95, 13.00] | (5.45, 5.50] |
| 173 total hits | (65.95, 66.00] | (60.95, 61.00] | (53.35, 53.40] |
| 100 new locked holes | (66.45, 66.50] | (61.45, 61.50] | (53.95, 54.00] |
| 300 total hits | (73.75, 74.00] | (68.75, 69.00] | (61.25, 61.50] |

The [locked-only search](steps.tsv) selects initially clear holes by actual via lock state. It uses all 468 locked vias to identify this subset. At nominal diameter the maximum new locked hits rises from 6 at 65.95 µm to 32 at 66.00 µm and 112 at 66.50 µm. Moving only unlocked vias cannot eliminate that response while the locked coordinates and openings remain fixed.

The [whole-board thresholds](budget.tsv) and locked thresholds use nested disks. Bisection requires a witness or an upper bound below the target for each intermediate decision. Both endpoint maxima must be resolved. The 300-hit threshold uses 0.25 µm brackets because the finer nominal endpoint at 73.90 µm left a 1 nm cell unresolved. Other thresholds use 0.05 µm brackets. Rotation, drill wander, local distortion, mask growth and cap quality need separate evidence. Confirm actual supplier tolerances before interpreting these scenarios.

Run [check.sh](check.sh) with the absolute U324 routed directory and U325 joint directory, in that order. It checks both parents and compares the original U325 control against all 48 previously recorded continuous objectives. Five tests cover rounding geometry, submicron peaks, shared openings, cardinal tangency and diameter growth. No KiCad board is edited by this replay.
