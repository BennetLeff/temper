#!/bin/sh
# Use the same target-specific editor, KiCad exporter, independent reader and
# two motion calculations as U428. Dependencies are hash-checked by check.sh.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
mkdir source
cp "$here"/../stencilreserve/build.sh "$here"/../stencilreserve/edit.rs "$here"/../stencilreserve/compile.sh "$here"/outline.rs source/
mkdir scallop maskpriority
cp "$here"/../scallop/verify.rs scallop/
cp "$here"/../maskpriority/priority.rs maskpriority/
sed -e 's/new { 39000 }/new { 59000 }/' \
    -e 's/assert_eq!(web, 410000.);/assert_eq!(web, if new {311000.} else {410000.});/' \
    -e 's/new { 28000 }/new { 49000 }/' \
    -e 's/best\[4\] >= 60000/best[4] >= if new {80000} else {60000}/' \
    "$here"/../stencilreserve/inspect.rs >source/inspect.rs
sh source/build.sh "$1"
sh source/compile.sh
./inspect >results.tsv
