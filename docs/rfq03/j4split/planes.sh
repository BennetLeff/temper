#!/bin/sh
# Independent copper and connectivity readback of the combined controller.
set -eu
: "${kpy:?}" "${parent:?}" "${here:?}" "${root:?}"
touch .scratch
cp -R "$parent/revised" "$parent/refined" .
cp -R balanced/plots balanced/artwork
sed 's/("control", "balanced")/("balanced",)/' adapters/offset.py >extract.py
run(){
    LC_ALL=en_US.UTF-8 "$kpy" -IB "$@" 2>read.log || { tail -8 read.log;exit 1; }
}
run extract.py "$root/worktrees/ctrl-c51/zapote/controller"
cmp analog.txt "$parent/analog.txt"
(
    cd balanced
    sed 's/else 25/else 29/;s/1328/1334/g' ../adapters/rtd.py >branch.py
    run branch.py final
    cmp projection.tsv "$here/../j3gap/branches.tsv"
)
for f in all fourth;do
    sed -e 's/213750000,23561875/213750000,23570875/g' \
        -e 's/1335/1334/g;s/5694/5678/g' \
        -e '/let nets: Vec<_> = input/i\
    let input = format!("{}\\nbias_good_j16\\t", input.trim_end());
' "$parent/$f.rs" >"$f.rs"
    rustc --edition 2021 -Dwarnings -O "$f.rs" -o "$f"
    "./$f" >"$f.tsv"
done
cmp all.tsv fourth.tsv
cmp balanced/artwork/all-strokes.txt balanced/artwork/in4-strokes.txt
run "$parent/planes.py" >planes.tsv
cmp planes.tsv "$parent/post/planes.tsv"
