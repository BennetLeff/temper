#!/bin/sh
# Run only from check.sh in its private workspace. Challenge the Rust checks
# downstream of input pinning, including equal-count revision substitutions.
set -eu
mkdir negative
cp ./*.art ./*.nm ./*.ipc negative/
cd negative
run(){
    mkdir "$1"
    (cd "$1"; cp ../*.art ../*.nm ../*.ipc .; ../../screen >log 2>&1)
}
reject(){
    if run "$1"; then echo "accepted $1" >&2;exit 1; fi
    grep -Fq "$2" "$1/log" || { cat "$1/log" >&2;exit 1; }
}
cp moved.ipc j7.ipc
reject stale-ipc 'IPC via missing'
sed '/^317.* VIA /{p;}' ../j7.ipc >j7.ipc
reject duplicate 'ambiguous IPC via'
sed 's/^317V3V3             J7    -2/317V9V9             J7    -2/' ../j7.ipc >j7.ipc
reject wrong-net 'pin net'
cp ../j7.ipc .
# A 10 um smaller R8.1 paste width increases the first positive gap.
# Unchanged mask, nominal contacts and via counts must not conceal it.
awk 'BEGIN{OFS="\t"} $1=="Paste" && $3=="R8" && $4==28646481 {$6-=10000;n++} {print} END{exit n!=1}' ../j7.art >j7.art
run opening
if cmp -s opening/first.tsv ../first.tsv;then echo 'missed R8.1 size change' >&2;exit 1;fi
grep -Fq '0.008519' opening/first.tsv
echo 'Rejected stale, duplicate and mislabelled IPC data. Detected a 10 um opening width change.'
