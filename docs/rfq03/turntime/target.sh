#!/bin/sh
# Reuse the four U247 artifacts, test suites and compile guards verbatim.
set -eu
timing=$(cd "$(dirname "$0")" && pwd)
export timing
(cd "$timing";shasum -a256 --quiet -c target.sha256)
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# shellcheck disable=SC2016
awk '/^study=/{print "study=$timing/../queuebuild";next}
     /^RFQ03_SANITIZE/{print "sh \"$timing/insert.sh\" \"$scratch/runner\""}
     /^echo .U247/{next}
     {print}' "$timing/../queuebuild/verify.sh" >"$runner"
sh -n "$runner"
sh "$runner" "$1"
echo 'U260 matched two compact queue INHIBITED builds.'
