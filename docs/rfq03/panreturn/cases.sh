#!/bin/sh
set -eu
for a in 3 4 5 6 7;do
    for b in 3 4 5 6 7;do
        "$1" "$a" "$b" 10 ppp 0
    done
done
for pattern in p pp ppa ppappp aappp ppf appp;do
    "$1" 5 5 10 "$pattern" 0
done
for age in 2979 2980 2999 3000 3001 3010;do
    "$1" 5 5 "$age" ppp 0
done
for delay in 1 2 3;do
    "$1" 5 5 2978 ppp "$delay"
done
for invalid in zero negative nan infinity;do
    "$1" "$invalid" 5 10 ppp 0
done
