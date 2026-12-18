#!/bin/sh
# Mutate the artwork on extra throwaway copies. Only the intended failures count.
set -eu
test -f .scratch && test -f routes/.scratch || exit 1
here=${extension:?}
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
mkdir controls
for variant in reference minimal routes;do
    mkdir "controls/$variant"
    cp -R "$variant/artwork" "$variant/controller.kicad_pcb" "controls/$variant/"
done
cd controls
touch .scratch
for case in stroke plane;do
    if test "$case" = stroke;then
        file=routes/artwork/controller-F_Cu.gtl
        sed 's/^X184900000Y-47100000D01/X184900001Y-47100000D01/' "../$file" > "$file"
    else
        file=routes/artwork/controller-In1_Cu.g1
        awk 'prev=="X204840000Y-24875875D01*" && $0=="X204840000Y-22647809D01*" {sub(/204840000/,"204850000");changed++}
             {prev=$0;print}
             END {if(changed!=1)exit 1}' "../$file" > "$file"
    fi
    ../plot > "$case.tsv"
    if LC_ALL=en_US.UTF-8 "$kpy" -IB "$here/readback.py" >"$case.log" 2>"$case.err";then
        echo "Accepted corrupted $case" >&2
        exit 1
    fi
    grep -F "AssertionError: $case mismatch" "$case.err" >/dev/null || { tail "$case.err" >&2;exit 1; }
    cp "../$file" "$file"
    echo "Rejected the altered $case."
done
