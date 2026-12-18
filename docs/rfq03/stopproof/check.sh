#!/bin/sh
set -eu
study_dir=$(cd "$(dirname "$0")" && pwd)
export study_dir
export group="$study_dir/../requestguard"
(cd "$study_dir"; shasum -a256 --quiet -c results.sha256)
for dir in stopcapture stopread requestguard stopage handoff entryage blowerretry panpath; do
    (cd "$study_dir/../$dir"; shasum -a256 --quiet -c results.sha256)
done
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Start with the same disposable code and controls as U404.
# shellcheck disable=SC2016
sed -e 's@^age=.*@age="$group/../stopage"@' -e 's@age/replay.sh@study_dir/replay.sh@' "$group/../stopage/setup.sh" >"$tmp/setup"
sh "$tmp/setup" "${1:?original Temper root}"
(cd "$1"; shasum -a256 --quiet -c "$study_dir/../originals.sha256")
# Both inputs terminate on the same pinned UI-board device.
awk '
/\(property "Reference"/ {ref=$3;pad=""}
/\(pad "/ {pad=$2}
/\(property "Value" "MCP23S08-E\/SO"/ && ref=="\"U1\"" {device++}
/\(net "GP1_BTN_STOP"\)/ && ref=="\"U1\"" && pad=="\"11\"" {stop++}
/\(net "GP2_BTN_BACK"\)/ && ref=="\"U1\"" && pad=="\"12\"" {back++}
END {exit !(device==1 && stop==1 && back==1)}
' "$1/worktrees/ctrl-c51/zapote/ui-board/pcb/ui.kicad_pcb"
echo 'U443 verified Stop challenge, alternate veto and blind inputs. Host only.'
