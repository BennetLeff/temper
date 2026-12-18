#!/bin/sh
set -eu
export LC_ALL=C
wait_study=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$1" && pwd)
export wait_study
(cd "$wait_study"; shasum -a256 --quiet -c results.sha256)
(cd "$wait_study/../resetproof"; shasum -a256 --quiet -c results.sha256)
(cd "$root"; shasum -a256 --quiet -c "$wait_study/../originals.sha256")
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
# Reconstruct the same disposable, verified firmware as the other host trials.
# shellcheck disable=SC2016
sed -e 's@^study=.*@study="$wait_study/../input"@' -e '/^# Exercise three versions/,$d' \
    "$wait_study/../input/check.sh" >"$scratch/setup"
cat >>"$scratch/setup" <<'SETUP'
fwcopy=$PWD
echo '920ec86b0a74300fd20c23b80f88750ac9111970d6dc8ef265955801f77d466e  sdkconfig.defaults' | shasum -a256 --quiet -c -
cd "$work"
sh "$wait_study/build.sh" "$fwcopy" >host.tsv
cmp host.tsv "$wait_study/host.tsv"
cat host.tsv
cp "$wait_study/../resetproof/receiver.inc" .
rustc --edition 2021 -Dwarnings "$wait_study/handoff.rs" -o handoff
./handoff >gate.tsv
cmp gate.tsv "$wait_study/gate.tsv"
cat gate.tsv
# One deliberate change on the accepted side of the measured boundary.
sed -n '/^old_1036/p' "$wait_study/host.tsv" | sed 's/1036	1056$/1035	1055/' >host.tsv
if ./handoff >negative 2>error; then exit 1; fi
grep -Fq 'old_1036 positive observed' error
# Keep the same name and timestamps but remove the edge from a positive control.
sed -n '/^fresh_exact/p' "$wait_study/host.tsv" | sed 's/2	1100	1120$/0	0	0/' >host.tsv
if ./handoff >negative 2>error; then exit 1; fi
grep -Fq 'assertion failed: matches!' error
(cd "$fwcopy";shasum -a256 --quiet -c "$wait_study/../history/inputs.sha256")
SETUP
sh "$scratch/setup" "$root"
(cd "$root"; shasum -a256 --quiet -c "$wait_study/../originals.sha256")
echo 'U489 verified firmware-to-receiver timing, inhibited refusals and intervening losses. Host and XSPICE only.'
