#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
for source in trial encoder; do
    cc -std=c11 -O1 -Wall -Wextra -Werror -UNDEBUG -fsanitize=address,undefined -fno-sanitize-recover=all \
      "$here/$source.c" -o "$source"
done
./encoder --deck >pwl
grep '^Vsend ' "$here/../edgewire/link.cir" | cmp - pwl
./encoder
./trial "$here/../edgewire/signals.tsv"
