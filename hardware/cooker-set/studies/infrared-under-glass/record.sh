#!/bin/sh
# all recordings, about 3 minutes, 3 processes
cd "$(dirname "$0")"; mkdir -p data; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
python3 record.py 5 30 data/t.npz; (python3 record.py 211 400 data/train.npz) & (python3 record.py 212 400 data/train_z.npz zhf) & (python3 record.py 301 150 data/test.npz; python3 record.py 302 150 data/test_z.npz zhf) & wait
