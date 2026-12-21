#!/bin/sh
# Optional, needs network: re-read current LCSC and JLC stock for C codes. Not part of check.sh.
# usage: sh live.sh C2095781 C7836 ...     prints UTC, code, LCSC (mpn maker stock min), JLC (stock mpn maker)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
for c in "$@"; do
  l=$(curl -sS -m 30 -A "parts-check/1.0" "https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=$c" |
      jq -r 'if .result then .result|[.productModel,.brandNameEn,.stockNumber,(.minBuyNumber|tostring)]|@tsv else "no-record\t-\t-\t-" end')
  curl -sS -m 40 -A "parts-check/1.0" -H 'Content-Type: application/json' \
    -d "{\"keyword\":\"$c\",\"currentPage\":1,\"pageSize\":5}" \
    https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList/v2 > "$tmp/j.json"
  j=$(jq -r --arg c "$c" '[.data.componentPageInfo.list[]?|select(.componentCode==$c)][0] | if . then [.stockCount,.componentModelEn,.componentBrandEn]|@tsv else "none\t-\t-" end' "$tmp/j.json")
  printf '%s\t%s\t%s\t%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$c" "$l" "$j"
  sleep 1
done
