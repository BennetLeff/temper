#!/bin/sh
# All inputs here are copies or exports in the private replay directory.
set -eu
test -f .scratch && test -f routes/.scratch || exit 1
here=${extension:?}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
rustc --edition 2021 -Dwarnings --test "$here/plot.rs" -o plot-tests
./plot-tests
rustc --edition 2021 -Dwarnings "$here/plot.rs" -o plot
./plot >lengths.tsv
cmp lengths.tsv "$here/lengths.tsv"
export KICAD_CONFIG_HOME="$PWD/preparation"
for script in readback fields supply;do
    report=$script
    if test "$script" = readback;then report=coverage;fi
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/$script.py" >"$report.tsv" 2>"$script.err" || { tail -16 "$script.err" >&2; exit 1; }
    cmp "$report.tsv" "$here/$report.tsv"
done
cmp transitions.tsv "$here/transitions.tsv"
echo 'J3 plots, fill differences, coverage controls, ground vias and In2 via pairs reproduced.'
sh "$here/controls.sh"
LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/figure.py" 2>figure.err || { tail -16 figure.err >&2;exit 1; }
cmp crossings.svg "$here/crossings.svg"
