#!/bin/sh
# Fully passive sensitivity replay. No energized hardware or library device models.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ngspice -n -b "$here/arm.cir" >ngspice.log
awk '/^(early_rise|late_rise|early_fall|late_fall|first_peak|second_peak) +[=]/ {print $1,$3}' ngspice.log >arm.txt
cmp "$here/arm.txt" arm.txt
cat arm.txt
