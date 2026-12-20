# Include only the new pads, the five old command trees and local scope anchors.
FILENAME==ARGV[1] {newpart[$1]=1; next}
FILENAME==ARGV[2] {if ($6!="inline") newpart[$1]=1; if ($6 ~ /\./) anchor[$6]=1;next}
$1=="P" {
    split($3,p,".")
    $9 = ((p[1] in newpart || $3 in anchor || $2 ~ /^(window|fire_a|fire_b|hold_a|hold_b|j11_.*)$/) && $2 !~ /^io_unused_/ ? 1 : 0)
}
{ print }
