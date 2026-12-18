#!/bin/sh
# Consumed by check.sh, always inside a private scratch copy.
set -eu
: "${py:?}" "${vtk:?}" "${here:?}" "${step:?}" "${m:?}"
test -f .scratch
patch -s -p1 -F0 -i "$here/guide.patch"
patch -s -p1 -F0 -i "$here/domain.patch"
"$py" -IB "$here/assembly.py"
"$py" -IB "$here/rebase.py" "$step" "$m"
for task in check_ps3_retention check_ps3_clearances survey_mains_span; do
    echo "Running $task on the disposable assembly"
    "$py" -IB - "$vtk" "evidence/ps3/$task.py" > "$task.log" 2>&1 <<'PY' || { tail -24 "$task.log"; exit 1; }
import runpy
import sys
sys.path.append(sys.argv[1])
runpy.run_path(sys.argv[2], run_name="__main__")
PY
done
