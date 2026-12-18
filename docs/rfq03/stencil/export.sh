#!/bin/sh
# Export each controller on its own. Never pair the quote holes with the trial.
set -eu
test -f .scratch && test -f balanced/.scratch && test -f post/trial.nm || exit 1
src="$1/worktrees/ctrl-c51/zapote/controller/evidence/c53-order/standard-vias"
mkdir stencil
cp post/R8.nm post/trial.nm stencil/
cp post/R8.native post/trial.native stencil/
cp moved/post/trial.nm stencil/moved.nm
cp moved/post/trial.native stencil/moved.native
cp j7/post/trial.nm stencil/j7.nm
cp j7/post/trial.native stencil/j7.native
mkdir stencil/archive
unzip -q "$src/REVIEW-gerbers.zip" 'controller-?_Mask.*' 'controller-?_Paste.*' 'controller-*PTH.drl' -d stencil/archive
for design in R8 trial moved j7;do
    (
        mkdir "stencil/$design"
        if test "$design" = R8;then
            cp -R "$src/board/." "stencil/$design"
        else
            dir=balanced
            if test "$design" != trial;then dir="$design/balanced";fi
            cp -R "$dir/libs" "$dir/fp-lib-table" "$dir"/controller.kicad_* "stencil/$design"
        fi
        export KICAD_CONFIG_HOME="$PWD/preparation"
        export HOME="$PWD/home" TMPDIR="$PWD/temp" KICAD_DOCUMENTS_HOME="$PWD/docs" KICAD_CACHE_HOME="$PWD/cache"
        cd "stencil/$design"
        kicad-cli pcb export gerbers -l F.Mask,B.Mask,F.Paste,B.Paste -o art/ controller.kicad_pcb >plot.log 2>&1 || { tail plot.log;exit 1; }
        kicad-cli pcb export drill --excellon-separate-th --drill-origin absolute --excellon-units mm -o art/ controller.kicad_pcb >>plot.log 2>&1 || { tail plot.log;exit 1; }
    )
done
