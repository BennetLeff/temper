#!/bin/sh
# Additional offline checks. Leave the previously sealed 97 suites separate.
set -eu
export LC_ALL=C
cd "$(dirname "$0")/.."
for group in capture xhfit reelreview risecheck; do
    sh "$group/check.sh"
done
echo 'U634-U652 passed offline. Keep J4 disconnected and manufacturing on hold.'
