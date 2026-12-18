#!/bin/sh
# Extend the U122 scratch reconstruction, reusing its exact DRC and DFM checks.
set -eu
test -f .scratch && test -f complete/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
work=$PWD
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
# Run both projections on a DRC-clean control. Only its D3 branch may miss In4.
sed 's/if mode == "final":/if mode == "final" and name != "D3":/' adapters/seven.py >adapters/control.py
# shellcheck disable=SC2016
sed -n '/^        kicad-cli pcb export gerbers/,/^        echo .*Reproduced 22 layout checks/p' source/boards.sh |
    sed -e 's/= complete;then count/= balanced;then count/' \
        -e '/for pass in refill saved stable;do/a\
            if test "$variant" = control && test "$pass" != refill;then continue;fi
' -e '/^        cp .*controller.kicad_pro" \.$/i\
        if test "$variant" = control;then exit 0;fi
' >check-board.sh
grep -q 'Reproduced 22 layout' check-board.sh
grep -q 'count=5694' check-board.sh
for variant in control balanced;do
    mkdir "$variant"
    (
        cd "$variant"
        cp -R "$src/board/." .
        cp ../complete/controller.kicad_pcb .
        touch .scratch
        export KICAD_CONFIG_HOME="$work/preparation"
        run "$here/place.py" "$variant"
        echo "Built $variant"
        for file in controller.kicad_pro controller.kicad_sch controller.kicad_dru;do
            cmp "$file" "$src/board/$file"
        done
        shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
        if test "$variant" = control;then
            run ../adapters/control.py final
            awk '$2=="D3" && $9>0 && $10>0 {n++} END{exit n!=1}' projection.tsv
        else
            run ../adapters/seven.py final
        fi
        # shellcheck disable=SC1091
        . ../check-board.sh
    )
done
