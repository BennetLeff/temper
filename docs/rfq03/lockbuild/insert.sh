#!/bin/sh
set -eu
sh "${phase:?}/../panbuild/insert.sh" "$1"
