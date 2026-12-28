#!/bin/sh
# the headline rows once more on seed 306, recorded after every choice was made
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
python3 record.py 306 150 data/test_f.npz; python3 run.py quick=1 test=test_f > out/run_fresh.txt
# the same cooks with a lens that has lost 5 or 10 % since the estimator was fitted
for d in .05 .1; do python3 run.py quick=1 test_only=1 test=test_f dirt=$d > out/run_dirt$d.txt; done
