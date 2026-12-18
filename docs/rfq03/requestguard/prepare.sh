#!/bin/sh
set -eu
: "${age:?}" "${entry:?}" "${retry:?}" "${pan:?}"
test -f .scratch
case "${driver:?}" in
    stop) sh "$age/prepare.sh";;
    entry)
        echo "#define CHECK_CONSUMED() assert(!platform_ui_take_start_entry())" >test/variant.h
        awk '/^enum test /{exit} {print}' test/bridge.c >test/base.inc
        cp "$entry/bridge.c" test/;;
    retry)
        cp "$retry/retry.c" test/bridge.c
        echo 'void set_pan(bool p) { mock_sm_set_pan_status(p ? PAN_PRESENT : PAN_ABSENT); }' >>test/bridge_stubs.c;;
    pan) sh "$pan/prepare.sh";;
    *) exit 1;;
esac
