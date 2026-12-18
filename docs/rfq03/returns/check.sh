#!/bin/sh
# Rebuild the pinned controller in the same disposable workspace used for U100.
set -eu
export LC_ALL=C
returns=$(cd "$(dirname "$0")" && pwd)
corridor="$returns/../corridor"
export returns corridor
root=$(cd "${1:?original Temper root}" && pwd)
clock="$returns/../clock"
case ${2:-} in ""|--offset) ;; *) exit 2;; esac
offset=${2:-}
identity(){
    if test "$offset" = --offset;then
        (cd "$returns/../offset";shasum -a 256 --quiet -c results.sha256)
    fi
    for dir in "$returns" "$corridor" "$clock";do
        (cd "$dir";shasum -a 256 --quiet -c results.sha256)
    done
    (cd "$root/worktrees/ctrl-c51/zapote/controller";shasum -a 256 --quiet -c "$clock/rules.sha256")
}
identity
runner=$(mktemp)
trap 'rm -f "$runner"' EXIT
# shellcheck disable=SC2016
sed -e 's@^extension=.*@extension="$corridor/../terminals"@' \
    -e 's@^sh "$extension/boards.sh" "$root"$@mkdir source\
cp "$corridor/boards.sh" source/boards.sh\
patch -s -p1 -F0 -i "$returns/boards.patch"\
sh source/boards.sh "$root"@' \
    -e 's@^sh "$extension/audit.sh"$@sh "$returns/read.sh" "$root"@' \
    "$corridor/../terminals/check.sh" >"$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh source/boards.sh "$root"' "$runner"
# shellcheck disable=SC2016
grep -Fqx 'sh "$returns/read.sh" "$root"' "$runner"
if test "$offset" = --offset;then
    cat >>"$runner" <<'END_OFFSET'
sh "$returns/../offset/boards.sh" "$root"
sh "$returns/../offset/inspect.sh" "$root"
identity
END_OFFSET
fi
sh "$runner" "$root"
identity
