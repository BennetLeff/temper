#!/bin/sh
# Replace only the two byte comparisons from U156. Reject missing changes
# and any unexpected change among all 736 combinations and 32 cut sites.
for table in counts sites;do
    if diff "${here:?}/$table.tsv" "$table.tsv" >"$table.diff";then exit 1;else test "$?" = 1;fi
    cmp "$table.diff" "${reg:?}/$table.diff"
done
