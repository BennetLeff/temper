#!/bin/sh
# The owner's uv --offline controls package resolution only. Disable telemetry
# separately in a disposable HOME and prohibit Python socket operations.
set -eu
guard=$(cd "$(dirname "$0")/../atonames/offline" && pwd)
mkdir "$1/home" "$1/temp" "$1/home/.atopile"
export HOME="$1/home" TMPDIR="$1/temp" PYTHONPATH="$guard" PYTHONDONTWRITEBYTECODE=1
export UV_OFFLINE=1 UV_NO_CONFIG=1 UV_PYTHON_DOWNLOADS=never GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
printf 'telemetry: false\n' >"$HOME/.atopile/telemetry.yaml"
if ! uv tool run --offline --from atopile==0.2.69 python -B - 2>"$1/preflight.log" <<'PY'
from pathlib import Path
import os
import sys
from importlib.metadata import version

if Path(sys.modules["sitecustomize"].__file__).resolve() != Path(os.environ["PYTHONPATH"],"sitecustomize.py").resolve():
    raise SystemExit("Missing offline guard")
try:
    sys.audit("socket.connect")
except PermissionError:
    pass
else:
    raise SystemExit("Missing socket block")
from atopile import telemetry
if version("atopile") != "0.2.69" or telemetry.load_telemetry_setting() is not False:
    raise SystemExit("Unexpected version or telemetry enabled")
print("Atopile 0.2.69 with telemetry disabled and Python socket guard verified.")
PY
then
    tail -8 "$1/preflight.log" >&2
    exit 1
fi
entry=elec/src/power_stage_120v.ato
run() {
    uv tool run --offline --from atopile==0.2.69 "$@"
}
if ! run ato --non-interactive build "$entry:PowerStage120V" >compile.log 2>&1 || grep -q FAILED compile.log; then
    tail -35 compile.log >&2
    exit 1
fi
if ! run python -B tools/circuit_export.py "$PWD" "$PWD/resolved.json" --entry-file "$entry" --entry PowerStage120V >export.log 2>&1; then
    tail -12 export.log >&2
    exit 1
fi
