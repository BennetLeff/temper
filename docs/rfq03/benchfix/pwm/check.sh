#!/bin/sh
# Tests the waveforms and commands, builds the Pico image and, given a folder with rp2040js 1.4.4 installed, runs that
# image in the emulator. check.sh OUT.uf2 [emulator folder]. Needs cargo with the thumbv6m-none-eabi target.
set -eu
out=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); emu=${2:-}; [ -z "$emu" ] || emu=$(cd "$emu" && pwd)
cd "$(dirname "$0")"; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
CARGO_TARGET_DIR=$tmp/host cargo test --locked --lib -q & host=$!
CARGO_TARGET_DIR=$tmp/pico cargo build --locked --release -q --target thumbv6m-none-eabi --bin bench1-pwm
wait $host
python3 -I uf2.py "$tmp/pico/thumbv6m-none-eabi/release/bench1-pwm" "$out"
if [ -n "$emu" ]; then node emulate.mjs "$out" "$emu"; else echo "NOT RUN: the emulator test (give a folder holding node_modules/rp2040js)"; fi
echo "PWM source checks passed"
