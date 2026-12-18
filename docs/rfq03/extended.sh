#!/bin/sh
# Keep the U137 runner pinned. Append these dependent checks before cleanup.
set -eu
export LC_ALL=C
review=$(cd "$(dirname "$0")" && pwd)
export review
root=$(cd "${1:?original Temper root}" && pwd)
identity(){
    for dir in stencil offset/chassis assembly webs rtd j3fit combined registration rear backvias rotation angular anglefit angleart register regfit regart relief j3limit maskfit joined joinfit joinart rim windows windowfit rimnext union rimfront windowmargin finegrid rimreserve windowshift scallop fillets rimrear frontdrill viaexposure assembled rimin2 viascan viafan rimfinish maskmoves masktrial registerdisk rimland rimheadroom maskreserve dualroute placementdelta maskangle backpolarity clockstitch maskdatum stitchpaths stitchmargin maskerror stitchedmask; do
        (cd "$review/$dir"; shasum -a 256 --quiet -c results.sha256)
    done
    (cd "$review/backvias"; shasum -a 256 --quiet -c cad.sha256)
}
identity
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# shellcheck disable=SC2016
sed -e 's@^returns=.*@returns="$review/returns"@' \
    -e '/^END_OFFSET$/i\
sh "$review/stencil/audit.sh" "$root"\
sh "$review/j7/locate.sh"\
sh "$review/offset/chassis/measure.sh" "$root"\
sh "$review/controller-trials.sh" "$root"
' "$review/returns/check.sh" >"$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$review/controller-trials.sh" "$root"' "$runner"
sh "$runner" "$root" --offset
identity
