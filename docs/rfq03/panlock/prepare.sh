#!/bin/sh
set -eu
: "${trial:?}" "${pan:?}" "${variant:?}"
sh "$pan/prepare.sh"
cp "$trial/bridge.c" test/
# Never link the simulated readiness stub under its real name.
sed -i.bak 's/^bool pan_detect_has_inputs(/bool mock_pan_detect_has_inputs(/' test/bridge_stubs.c
sed -i.bak 's/if (mode >= 3)/if (mode == 1 || mode >= 3)/;s/if (mode == 4) assert(pan_detect_init/if (mode == 1 || mode == 4) assert(pan_detect_init/;s/assert(result == PAN_ABSENT)/assert(result == PAN_UNAVAILABLE)/' test/detector.c
if test "$variant" = control; then
    # Override only the detector's view of the query in this separate host binary.
    sed -i.bak '/^#define detect_pan_presence native_presence/i\
extern bool offered;\
#define power_service_pan_pulse_supported() offered
' test/detector.c
fi
