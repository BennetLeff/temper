#!/bin/sh
set -eu
export LC_ALL=C
# These tests use no allocations. LeakSanitizer cannot inspect the traced runner.
export ASAN_OPTIONS=detect_leaks=0
here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
shasum -a 256 --quiet -c results.sha256
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
cd "$w"
build(){
    cc -std=c11 -Wall -Wextra -Werror -UNDEBUG -O2 -fsanitize=address,undefined -fno-sanitize-recover=all "$@"
}
{
    cp "$here/../edgeframe/receiver.h" .
    for variant in 479 593 612 622 644; do
        case "$variant" in
            479) delta=;;
            593) delta=../framespan/timing.patch;;
            612) delta=../phaseorder/phase.patch;;
            622) delta=../earlyframe/early.patch;;
            644) delta=cycle.patch;;
        esac
        if [ -n "$delta" ]; then
            sed '/^--- a\/edgeframe\/encoder.c/,$d' "$here/$delta" >receiver.patch
            patch -s -F0 receiver.h <receiver.patch
        fi
        if [ "$variant" = 622 ]; then
            build -I. "$here/confirm.c" -o confirm
            ./confirm
        fi
        build -I. -DFORMAT="$variant" "$here/cycle.c" -o test-cycle
        ./test-cycle
    done
    sed '/if (o->edges==3 && !within(s.us-o->first_fall,560,700))/d' receiver.h >without.h
    mv without.h receiver.h
    build -I. -DFORMAT=0 "$here/cycle.c" -o test-cycle
    ./test-cycle
} >output
cat output
cmp "$here/results.txt" output
