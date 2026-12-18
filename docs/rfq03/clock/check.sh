#!/bin/sh
# Append this study to a temporary copy of the pinned U104 replay.
set -eu
export LC_ALL=C
followup=$(cd "$(dirname "$0")" && pwd)
export followup
root=$(cd "${1:?Temper root}" && pwd)
identity(){
    (cd "$followup";shasum -a 256 --quiet -c results.sha256)
    (cd "$followup/../terminals";shasum -a 256 --quiet -c results.sha256)
    (cd "$root/worktrees/ctrl-c51/zapote/controller";shasum -a 256 --quiet -c "$followup/rules.sha256")
}
identity
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# Expand the literal runner variables inside the child script.
# shellcheck disable=SC2016
sed -e 's@^extension=.*@extension="$followup/../terminals"@' \
    -e '/^sh "\$extension\/audit.sh"$/a\
sh "$followup/boards.sh" "$root"\
sh "$followup/review.sh" "$root"
' "$followup/../terminals/check.sh" >"$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$followup/review.sh" "$root"' "$runner"
sh "$runner" "$root"
identity
