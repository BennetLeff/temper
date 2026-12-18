#!/bin/sh
# Synthetic inputs only, no device access or production changes.
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
record=$(mktemp)
trap 'rm -f "$record"' EXIT
python3 -IB - <<'PY'
import hashlib
from pathlib import Path

for entry in Path("results.sha256").read_text().splitlines():
    digest, path = entry.split()
    if hashlib.sha256(Path(path).read_bytes()).hexdigest() != digest:
        raise SystemExit("changed input " + path)
PY
python3 -IB test.py >"$record"
cmp "$record" results.txt
cat "$record"
