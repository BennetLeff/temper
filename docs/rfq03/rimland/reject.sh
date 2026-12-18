#!/bin/sh
# Only the horizontal part of the via shift. Keep both resistor translations.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
trial=$here
export here trial
sed 's/new = (182720000, 29420000)/new = (182720000, 29300000)/' "$here/edit.py" >horizontal.py
# shellcheck disable=SC2016
sed -e 's@^trial=.*@trial="$here"@' -e '/^sh stage.sh/d' "$here/build.sh" >prepare.sh
sh prepare.sh
# shellcheck disable=SC2016
sed 's@here/edit.py@work/horizontal.py@' stage.sh >horizontal.sh
if sh horizontal.sh "$1" "$2" >trial.log 2>&1;then exit 1;fi
shasum -a256 --quiet -c "$here/rejected.sha256"
jq -e '.kicad_version=="10.99.0" and .ignored_checks==[] and .unconnected_items==[] and .schematic_parity==[]' balanced/refill.json >/dev/null
jq -S '.violations|map(.items|=sort_by(.uuid))' balanced/refill.json >found.json
cmp found.json "$here/rejected.json"
echo 'U323 rejected the horizontal fan via shift at 0.1058 mm.'
