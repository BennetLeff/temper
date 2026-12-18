#!/bin/sh
# Read the symbol size from the actual target ELF in each configuration.
set -eu
timing=$(cd "$(dirname "$0")" && pwd)
export timing
(cd "$timing";shasum -a256 --quiet -c target.sha256)
driver=$(mktemp)
trap 'rm -f "$driver"' EXIT
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$timing/../input"@' -e '/^# Exercise three versions/,$d' "$timing/../input/check.sh" >"$driver"
cat >>"$driver" <<'DRIVER'
for p in "$here/firmware-audit/back.patch" "$study/sample.patch" "$here/expiry/turn.patch";do
    (cd main/platform;patch -s -F0 -p1 -i "$p")
done
shasum -a256 --quiet -c "$here/queuebuild/applied.sha256"
for trial in queuebuild turntime;do
    if test "$trial" = turntime;then
        (cd main/platform;patch -s -F0 -p1 -i "$timing/compact.patch";shasum -a256 --quiet -c "$timing/patched.sha256")
    fi
    (
        mkdir "$work/$trial"
        TMPDIR="$work/$trial" bash tools/home-lab/verify-images.sh >"$work/build.log" 2>&1 || { tail -20 "$work/build.log";exit 1; }
        cd "$work/$trial"/temper-images.*/INHIBITED
        shasum -a256 -c "$here/$trial/images.sha256"
        xtensa-esp32s3-elf-nm -S -t d induction_cooker.elf >sizes
        awk -v board="$trial" '$4=="s_ui" && $3 ~ /^[bd]$/ {print board, $4, $2+0; n++} END {exit n!=1}' sizes
    )
done
DRIVER
sh "$driver" "$1"
