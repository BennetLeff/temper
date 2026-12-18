#!/bin/sh
# Offline groups from U634 forward. No KiCad worktree required.
set -eu
export LC_ALL=C
cd "$(dirname "$0")/.."
sh gapframe/review.sh
sh biasmemory/check.sh
sh dualveto/check.sh
sh fittravel/check.sh
echo '15 offline groups passed. Keep J4 disconnected and manufacturing on hold.'
