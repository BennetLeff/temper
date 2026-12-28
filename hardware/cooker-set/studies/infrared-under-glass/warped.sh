#!/bin/sh
# pans less flat than any in training, seed 303: does the estimator know?
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
python3 record.py 303 150 data/test_w.npz warped; python3 run.py quick=1 test=test_w test_only=1 > out/run_warped.txt
