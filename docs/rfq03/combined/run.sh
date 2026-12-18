#!/bin/sh
set -eu
test -f .scratch && test -f j3fit/balanced/.scratch && test -f j3fit/post/planes.tsv || exit 1
here=$(cd "$(dirname "$0")" && pwd)
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
kpy=${TEMPER_PCBNEW_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -12 read.log;exit 1; }
}
mkdir combined
cp -R adapters layout tools preparation check-board.sh .scratch combined/
cd combined
work=$PWD
sh "$here/adapt.sh"
mkdir home temp docs cache balanced
export HOME="$work/home" TMPDIR="$work/temp" KICAD_DOCUMENTS_HOME="$work/docs" KICAD_CACHE_HOME="$work/cache"
export KICAD_CONFIG_HOME="$work/preparation"
(
    export variant=balanced
    cd balanced
    cp -R "$src/board/." .
    cp ../../j3fit/balanced/controller.kicad_pcb .
    touch .scratch
    # Restore the J3 input order before the one required zone fill. The
    # polygon clipper may otherwise retain different collinear vertices.
    restore_ids(){
        node "$here/../replayids/stable.cjs" "$1" "$src/board/controller.kicad_pcb" controller.kicad_pcb
        run "$here/../replayids/save.py"
        mv ordered.kicad_pcb "$1.kicad_pcb"
        # LoadBoard uses an alternate basename. Do not carry its project settings forward.
        cp "$src/board/controller.kicad_pro" .
    }
    restore_ids fit
    run ../apply.py
    # Anchor identities only after the original placement and fill checks.
    # A second refill would change the evidence, even for identical outlines.
    restore_ids restore
    shasum -a256 --quiet -c "$here/identity.sha256"
    echo 'U536 verified byte-identical U159 copper and 379 generated item identities.'
    node "$here/../replayids/stress.cjs" "$src/board/controller.kicad_pcb" controller.kicad_pcb
    shasum -a 256 controller.kicad_pcb controller.kicad_sch controller.kicad_dru >saved.sha256
    sed 's/else 7) and all(/else 25) and all(/' ../adapters/seven.py >../adapters/rtd.py
    run ../adapters/rtd.py final
    cmp projection.tsv "$here/../j3fit/branches.tsv"
    # shellcheck disable=SC1091
    . ../check-board.sh
)
