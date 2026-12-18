#!/bin/sh
# The U193 header was +0.123 mm along board Y from R8-VIA.
# Include another 0.013 mm in both the body check and the housing center.
set -eu
test -f .scratch && test -f balanced/.scratch || exit 1
here=$(cd "$(dirname "$0")" && pwd)
export j3fit="$here/../j3fit"
(cd "$j3fit"; shasum -a 256 --quiet -c results.sha256)
(cd "$here/../offset/chassis"; shasum -a 256 --quiet -c results.sha256)
(cd balanced; shasum -a 256 --quiet -c saved.sha256)
shasum -a 256 --quiet -c "$here/../anglefit/adapters.sha256"
# shellcheck disable=SC2016
sed -e 's@^here=.*@here=$j3fit@' -e 's/0[.]118/0.136/g;s/85[.]882/85.864/g' \
    "$j3fit/chassis.sh" >chassis.sh
sh chassis.sh "$1"
cmp balanced/controller.kicad_pcb overlay/cad/ready/board/controller.kicad_pcb
