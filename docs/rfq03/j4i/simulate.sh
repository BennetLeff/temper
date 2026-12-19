#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
rustc --edition 2021 -Dwarnings -O --cfg j4h --cfg j4i --test "$here/../j4g/guard.rs" -o supervisor
./supervisor --test-threads=1 --nocapture >events.raw
sed 's/; finished in [0-9.]*s$//' events.raw | sed '/^$/d' >events.txt
cmp "$here/events.txt" events.txt
cat events.txt
rustc --edition 2021 -Dwarnings -O "$here/filter.rs" -o filter
./filter >filter.txt
cmp "$here/filter.txt" filter.txt
cat filter.txt
sh "$here/rc-control/check.sh" "$here/../j4h" >analog.txt
echo 'H arm waveform and rejected analog alternative reproduced.'
