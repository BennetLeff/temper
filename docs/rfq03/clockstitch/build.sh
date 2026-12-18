#!/bin/sh
set -eu
study=$(cd "$(dirname "$0")" && pwd)
export study final="$2"
(cd "$1";shasum -a256 --quiet -c "$study/../dualroute/parent.sha256" "$study/../dualroute/route.sha256")
(cd "$2";shasum -a256 --quiet -c "$study/../dualroute/outputs.sha256" "$study/library.sha256")
# Keep the existing full DRC, schematic, DFM and placement tests. The expected
# via count changes explicitly. All other DFM fields must match U337.
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$study"@' -e '/^.*here\/parent.sha256/d' \
    -e 's@^case .*profile.*@cp "$study/sites.tsv" .@' \
    -e 's@parent/balanced/controller@final/oblong/balanced/controller@' \
    -e '/^touch .scratch$/a\
if test -f controller.kicad_pcb;then cp "$final/oblong/balanced/libs/RF_Module.pretty/ESP32-S3-WROOM-1U.kicad_mod" libs/RF_Module.pretty/;fi
' \
    -e 's@here/thermal.txt@study/../frontdrill/thermal.txt@' \
    -e '/^mkdir home/i\
sed "/terminals/s/del(.tracks)/.vias=1335 | del(.tracks)/" check-board.sh >run-board.sh
' -e 's@\. ../check-board.sh@. ../run-board.sh@' "$study/../frontdrill/build.sh" >stage.sh
sh stage.sh "$1" "$3"
