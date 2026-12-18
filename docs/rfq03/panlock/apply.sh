#!/bin/sh
# Run only against the disposable U431 overlay, before test configuration.
set -eu
lock=$(cd "$(dirname "$0")" && pwd)
cd "${1:?U431 firmware copy}"
shasum -a256 --quiet -c "$lock/base.sha256" "$lock/../panbuild/applied.sha256"
patch -s -F0 -p1 -i "$lock/../panready/ready.patch"
shasum -a256 --quiet -c "$lock/../panready/applied.sha256"
patch -s -F0 -p1 -i "$lock/service.patch"
shasum -a256 --quiet -c "$lock/applied.sha256"
