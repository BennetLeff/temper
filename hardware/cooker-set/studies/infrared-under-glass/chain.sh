#!/bin/sh
# question 4, all tables; two processes side by side
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
W="can=3 gain=.05 pyro=2 pyro_gain=.02 glass=.06"; X="lift=.2 drift=.15 e_lo=.08 led=.3"
(python3 run.py > out/run_base.txt; python3 run.py quick=1 $W $X > out/run_poor_both.txt; python3 run.py quick=1 test_only=1 $W $X > out/run_poor_unannounced.txt) &
(python3 run.py quick=1 $W > out/run_poor_parts.txt; python3 run.py quick=1 $X > out/run_poor_pans.txt; python3 run.py quick=1 can=.3 gain=.005 pyro=.5 pyro_gain=.005 glass=.01 led=.05 > out/run_good.txt) & wait; echo chain done
