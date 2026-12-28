# Programs behind the empty-pan guard's figures

The figures in `hardware/cooker-set/OPEN.md` R13 and the decisions of 2026-12-27 come from these. They run the real firmware against two pan models; nothing is measured.
Build one: `bash build.sh long.c /tmp/long`. Not part of the test suite; the tests are in `../test_dry_pan.c`, the wide sweeps in `../dry_pan_sweep.c`.

| Program | Asks | Run |
|---|---|---|
| `long.c` | how long a pot stays at 98 °C in the 30 minutes after the boil | `long ring`, `long plate`: `hi98`, the median of the 60 cooks of each weight, in seconds |
| `seeds.c`, `seeds.py` | do good cooks lose power before the boil | `SEED=1 seeds ring > a` for 1 to 5 and both models, then `python3 seeds.py a b ...` |
| `fuzz.c` (a reviewer's) | random cooks: mode 0 inside the first rules, 1 outside, 2 small loads, 3 longer cooks | `fuzz 0 plate 1 151` |
| `kept_warm.c`, `press.c`, `refill.c`, `direct.c` (the same) | kept warm till dry; START pressed after LOW HEAT; START and what it keeps; single cases | see the first lines of each |
| `low_hold.c` | does it hold 50 to 90 °C after the first hour | `low_hold ring`, `low_hold plate` |
| `attacks.c`, `swapped.c` | cooks made to fool the water estimate; a pan emptied or swapped under heat | `attacks frozen plate 5 12` |
