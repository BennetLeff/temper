#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
before=native-21/frozen/resolved-components.json
jq -e --slurpfile old "$before" '
  def index_parts: .components | map({key:.attributes.designator, value:.attributes}) | from_entries;
  .atopile_version=="0.2.69" and (.components|length)==604 and
  (index_parts|length)==604 and ($old[0]|index_parts|length)==351 and
  (index_parts as $new | $old[0]|index_parts|to_entries|all(.value==$new[.key]))' resolved.json >/dev/null
attributes() {
    jq -r '.components | map(.attributes) | sort_by(.designator)[] |
       [.designator,.mpn,.footprint,.value // "-"] | @tsv' "$1"
}
attributes "$before" >old.tsv
attributes resolved.json >new.tsv
awk '$1!="TP101" && $1!="TP102" && $1!="TP103"' "$here/../j4g/parts.tsv" >retained.tsv
cut -f1-4 retained.tsv "$here/parts.tsv" >added.tsv
cat old.tsv "$here/../j4fowner/parts.tsv" added.tsv | LC_ALL=C sort >expected.tsv
LC_ALL=C sort new.tsv >actual.tsv
cmp actual.tsv expected.tsv
