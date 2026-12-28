#!/bin/sh
# all recordings; about 10 minutes, 0.5 GB, 3 processes
cd "$(dirname "$0")"; mkdir -p data; export OMP_NUM_THREADS=1
(python3 record.py 11 400 data/train.npz) & python3 record.py 3 60 data/tune.npz & wait
(python3 record.py 12 400 data/train_z.npz zhf; python3 record.py 102 100 data/test_z.npz zhf) & (python3 record.py 13 200 data/train_q.npz quiet; python3 record.py 103 60 data/test_q.npz quiet) & python3 record.py 101 100 data/test.npz & wait; echo done
