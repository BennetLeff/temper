#!/bin/sh
# Compile once. Keep parallel ngspice filenames separate and output ordered.
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
rustc -Dwarnings --edition 2021 -O runner.rs -o "$work/runner"
cd "$work"
for step in --coarse --fine; do
    set -- startup copies skew gaps withdrawal clocks quick slow
    jobs=
    for group do
        mkdir "$group"
        (cd "$group" && ../runner "$step" "$group" >out) &
        jobs="$jobs $!"
    done
    fail=0
    for job in $jobs; do wait "$job" || fail=1; done
    test "$fail" = 0
    for group do cat "$group/out"; done >"results$step"
    for group do rm -r "$group"; done
done
cmp results--coarse results--fine
cat results--coarse
