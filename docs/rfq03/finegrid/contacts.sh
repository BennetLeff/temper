#!/bin/sh
# Reuse U126's complete native-vs-plotted contact check, including U34.6.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for ext in art native nm;do cp "oblong.$ext" "$tmp/grid.$ext";done
cp "$here/../windowmargin/grid.tsv" "$tmp/"
sed -e 's/\["R8", "trial", "moved", "j7"\]/["grid"]/' \
    -e 's/"moved" | "j7"/"grid"/' \
    -e '/^            for dy in /,/^        } else {/ {
        /^        } else {/!d
        i\
            for row in include_str!("grid.tsv").lines().skip(1) {\
                let fields: Vec<i64> = row.split_whitespace().map(|s| s.parse().unwrap()).collect();\
                paste.push(Shape {at: (fields[0], fields[1]), w: fields[2]*1000, h: fields[3]*1000, r: 0});\
            }
    }' "$here/../stencil/inspect.rs" >"$tmp/inspect.rs"
cd "$tmp"
rustc --edition 2021 -Dwarnings -O inspect.rs -o inspect
./inspect
