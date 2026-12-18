#!/bin/sh
# All moves change native and exported holes. Only the first 27 remove
# contacts, and those are exactly the U306 movements.
set -eu
study=$(cd "$(dirname "$0")" && pwd)
export study
head -27 moves.tsv | cmp - "$study/../viascan/moves.tsv"
# shellcheck disable=SC2016
sed -e 's@^here=.*@here="$study"@' -e '/^sh native.sh/i\
sed -i.bak "/^awk .*remove/s/NR==FNR{/NR==FNR{if(FNR>27)next;/" native.sh
' "$study/../viafan/delta.sh" >compare.sh
sh compare.sh "$1"
awk '$2=="post/trial.native"' "$study/../viafan/route.sha256" | shasum -a256 --quiet -c -
