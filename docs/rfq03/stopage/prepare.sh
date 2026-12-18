#!/bin/sh
set -eu
: "${age:?}"
test -f .scratch
sed '/^int main(/,$d' test/bridge.c >test/handoff.inc
cp "$age/bridge.c" test/
# One tick of the fake bus keeps passing even during a UI scheduling gap.
# Faults alter only selected transport return values.
awk '
/^    if \(scenario\) scenario/ {print "    do {"; t++}
/^    if \(\+\+bus.tick == bus.until/ {
    print
    print "    } while (skip_poll(bus.tick));"
    u++
    next
}
/^            \(\(uint8_t \*\)t->rx_buffer\)\[2\]/ {
    print "            if (inject_fault(addr, &v)) return -1;"
    v++
}
{print}
END {exit !(t==1 && u==1 && v==1)}
' test/bridge.inc >test/paced.inc
mv test/paced.inc test/bridge.inc
