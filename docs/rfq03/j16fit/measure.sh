#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
mfg="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21"
ord="$mfg/owner-items/order"
r43="$root/output/temper-manufacturing-r43"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
test -f .scratch
sed -e '/^def evaluate/,$d' -e 's/^here = .*/here = Path(sys.argv.pop())/' "$here/../underside/fit.py" >measure.py
cat "$here/j16.py" >>measure.py
"$py" -IB measure.py "$ord" "$mfg/board-of-record-s57/board.step" "$r43" "$here"
cmp registered.json "$here/../coverage/registered.json"
