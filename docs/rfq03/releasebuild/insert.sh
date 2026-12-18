#!/bin/sh
set -eu
sh "${phase:?target directory}/../guardbuild/insert.sh" "$1"
# Retain each pass's four comparison files. Discard only disposable IDF
# intermediates after symbol checks and hashing to limit peak disk use.
# shellcheck disable=SC2016
sed '/turnguard\/patched.sha256/a\
(cd main/platform && patch -s -F0 -p1 -i "$phase/../jitterguard/raw.patch" && shasum -a256 --quiet -c "$phase/../jitterguard/stagger-raw.sha256")
/^     shasum .*pass.images.*)$/a\
    (cd "$pass"/temper-images.*/INHIBITED && test -f induction_cooker.elf && rm -rf esp-idf bootloader/esp-idf)
' "$1" >"$1.next"
grep -Fq 'jitterguard/raw.patch' "$1.next"
grep -Fq 'bootloader/esp-idf' "$1.next"
sh -n "$1.next"
mv "$1.next" "$1"
