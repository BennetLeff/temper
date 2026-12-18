#!/bin/sh
# Four new priority regions make 31 exported In4 rings versus 27.
# Retain all count and identity assertions on the other layers.
set -eu
awk '1; /^    cp .*rescue.*\.rs/ {
    print "    if test \"$name\" = fourth;then"
    print "        sed -i.bak \047s/\"balanced\"=>27/\"balanced\"=>31/\047 fourth.rs"
    print "    fi"
}' joined.sh >inspect-rim.sh
