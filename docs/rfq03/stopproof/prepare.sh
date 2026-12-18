#!/bin/sh
set -eu
: "${study_dir:?}"
# Keep U410's SPI transfer emulator, transport assertions and fault hook.
read_dir="$study_dir/../stopread"
study_dir="$read_dir" sh "$read_dir/prepare.sh"
cp "$study_dir/bridge.c" test/
