#!/bin/sh
# Expand the stimulus window around the temperature transaction without
# touching the device implementation, publication hooks or failure controls.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
export cadence="$here/../readphase"
(cd "$cadence";shasum -a256 --quiet -c results.sha256)
tmp=$(mktemp -d)
export tmp
trap 'rm -rf "$tmp"' EXIT
sed -e 's/920 + offset/870 + offset/' -e 's/{30,31,wire,478,479,911}/{wire,479}/' \
    -e 's/time_us == wire ? 2u : 0u/2u/' -e 's/begin = 940; begin < (time_us == wire ? 959u : 941u)/begin = 900; begin < 1020/' \
    -e '/if (!hits) continue;/i\
                        if (!hits \&\& j==1 \&\& action!=STOP) printf("miss\\t%u\\t%s\\t%u\\t%u\\n",time_us,names[action],begin,offset);
' "$cadence/replay.c" >"$tmp/long.c"
# shellcheck disable=SC2016
sed -e 's@^study_root=.*@study_root="$cadence"@'\
    -e 's@compile "$study_root/replay.c"@compile "$tmp/long.c"@' \
    -e '/^# Preserve all U231/,$d' "$cadence/check.sh" >"$tmp/runner"
cat >>"$tmp/runner" <<'CLOSE'
}
DRIVER
sh "$driver" "${1:?original root}"
CLOSE
sh "$tmp/runner" "$1"
