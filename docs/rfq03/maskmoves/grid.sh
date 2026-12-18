#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
cp "$1/balanced/geometry.tsv" initial.tsv
cp "$2/plots/rim.art" .
sed '1,2d;/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >shapes.rs
sed -e '/^    let mut moved/i\
    simulate(\&mut holes,\&input);
' -e 's/assert_eq!(moved.len(), 27);/assert_eq!(moved.len(), input.lines().count());/' "$here/../viafan/mask.rs" >model.rs
cat "$here/model.rs" >>model.rs
rustc --edition 2021 --test -Dwarnings model.rs -o tests
./tests
rustc --edition 2021 -Dwarnings -O model.rs -o grid
for profile in first moves floor;do
    mkdir "$profile"
    case "$profile" in
        first) cp first.tsv first/moves.tsv;;
        moves) cp moves.tsv moves/;;
        floor) cp retained.tsv floor/moves.tsv;;
    esac
    cp rim.art targets.tsv initial.tsv "$profile/"
    echo "$profile"
    (cd "$profile";../grid >mask.tsv 2>counts)
    sed "s@^@$profile @" "$profile/counts"
done
