#!/bin/sh
# Reuse the pinned CSV reader and rounded-aperture distance implementation.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
{
    sed -n '/^fn csv(/,/^}/p' "$here/../fieldcheck/audit.rs"
    sed '1,/^type Point/d;/^    fn touches/,/^}/c\
}
/^fn near(/,/^}/d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs"
    echo 'type Point = Pt;'
    cat "$here/inspect.rs"
} >run.rs
rustc --edition 2021 -Dwarnings run.rs -o inspect
