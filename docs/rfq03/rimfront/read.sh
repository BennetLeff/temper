#!/bin/sh
# Four new In1 windows increase plotted regions from 85 to 90.
# Retain all 31 regions on In4 from U240 and every other check.
set -eu
awk '1; /^    cp .*rescue.*\.rs/ {
    print "    if test \"$name\" = fourth;then"
    print "        sed -i.bak \047s/\"balanced\"=>27/\"balanced\"=>31/\047 fourth.rs"
    print "    else"
    print "        sed -i.bak \047s/{85} else {67}/{90} else {67}/\047 all.rs"
    print "    fi"
}' joined.sh >inspect-front.sh
