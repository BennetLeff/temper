#!/usr/bin/env bash
set -euo pipefail
s=$(cd "$(dirname "$0")" && pwd -P)
ss=${SUITESPARSE:-/opt/homebrew}
cc -O2 -Wall -Wextra -Werror -I"$ss/include/suitesparse" -c "$s/solver.c" -o solver.o
rustc --edition 2021 -Dwarnings -O "$s/sheet.rs" -C link-arg=solver.o -L "$ss/lib" -l cholmod -o sheet
