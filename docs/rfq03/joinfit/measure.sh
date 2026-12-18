#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
root=${1:?original Temper root}
mfg="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21"
ord="$mfg/owner-items/order"
r43="$root/output/temper-manufacturing-r43"
py=${OCP_PY:-"$root/output/temper-airflow-r1/.venv/bin/python"}
test -f .scratch && test -f fit/.scratch || exit 1
(cd "$mfg/board-of-record-s57"; shasum -a 256 --quiet -c SHA256SUMS)
(cd "$ord/body-rfq03"; shasum -a 256 --quiet -c SHA256SUMS)
cd fit
sed -e '/^def evaluate/,$d' -e 's/^here = .*/here = Path(sys.argv.pop())/' "$here/../underside/fit.py" >measure.py
cat "$here/j12.py" >>measure.py
"$py" -IB measure.py "$ord" "$mfg/board-of-record-s57/board.step" "$r43" "$here"
