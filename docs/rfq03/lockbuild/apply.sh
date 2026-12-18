#!/bin/sh
# Extend only the disposable U431 trial.
set -eu
: "${phase:?}"
base="$phase/../panbuild"
phase="$base" sh "$base/apply.sh"
sh "$phase/../panlock/apply.sh" "$PWD"
