#!/bin/sh
set -eu
export LC_ALL=C
cd "$(dirname "$0")"
shasum -a 256 --quiet -c results.sha256
here=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp veto.inc "$work/"
rustc -Dwarnings --edition 2021 -O traces.rs -o "$work/traces"
cd "$work"
./traces >observed
cmp "$here/results.txt" observed
./traces --fine >fine
cmp observed fine
cmp "$here/veto.inc" veto.inc
cat observed
reject(){
    sed "$1" "$here/veto.inc" >veto.inc
    if cmp -s veto.inc "$here/veto.inc"; then exit 1; fi
    if ./traces >bad 2>&1; then echo "Accepted change $1"; exit 1; fi
    if ! grep -Fq "$2" bad || ! grep -Fq 'measured' bad; then
        tail -10 bad
        exit 1
    fi
}
reject 's/^aU23 \[~p bad\]/aU23 [~p ~p]/' 'ls orig2'
reject 's/^R126 v25 flt 10k/R126 v25 flt 1k/' 'ha_4000ns orig1'
reject 's/ ~vb raw bus bad/ ~vb raw bad/' 'iso veto1'
reject 's/ ~vb l h k/ ~vb h k/' 'ls pwm'
reject 's/^aMemA one ca NULL trip_a/aMemA one ca NULL ~p/' 'ls veto1'
reject 's/^aMemB one cb NULL trip_b/aMemB one cb NULL ~p/' 'ls pwm'
reject 's/^aTripA \[~p ~va ~vb/aTripA [~p ~va/' 'valid_b veto1'
reject 's/^aTripB \[~p ~va ~vb/aTripB [~p ~vb/' 'valid_a pwm'
echo 'Eight circuit mutations rejected. No physical shutdown or rearm established.'
