#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
rustc --edition 2021 -Dwarnings -O --cfg j4h --test "$here/../j4g/guard.rs" -o supervisor
./supervisor --test-threads=1 --nocapture
rustc --edition 2021 -Dwarnings -O "$here/contacts.rs" -o contacts
./contacts >contacts.txt
cmp "$here/contacts.txt" contacts.txt
cat contacts.txt
sh "$here/analog.sh"
