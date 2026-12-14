#!/bin/sh
# Fixed, historical snapshot. No supplier API access or allocation.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
order=$(cd "${1:?path to the original RFQ 03 order folder}" && pwd)
cd "$here"
shasum -a 256 --quiet -c snapshots.sha256
(cd "$order"; shasum -a 256 --quiet -c "$here/parent.sha256")
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
unzip -p "$order/quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip" requirements.tsv > "$t/requirements.tsv"
cmp "$t/requirements.tsv" requirements.tsv
cmp "$order/next-rfq03/live.tsv" previous.tsv
cmp "$order/u21-quote/pads.tsv" u21.tsv
awk 'NR==1 || $1=="U14"' "$order/polarity-rfq03/contacts.tsv" | cmp - u14.tsv
rustc --edition 2021 -Dwarnings --test stock.rs -o "$t/tests"
"$t/tests"
rustc --edition 2021 -Dwarnings stock.rs -o "$t/stock"
"$t/stock" > "$t/balances.tsv"
cmp balances.tsv "$t/balances.tsv"
awk -F '\t' 'NR==1 || $5<0' balances.tsv
echo '119 lines, 110 exact codes, 1,147 placements. Loss and allocation remain unconfirmed.'
