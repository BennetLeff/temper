#!/bin/bash
# build.sh SRC OUT [-D...]: one study program on the firmware beside it. No generated files are needed; everything else is standard C.
T=$(cd "$(dirname "$0")/.." && pwd); F=$T/..; SRC=$1; OUT=$2; shift 2
cc -std=gnu99 -O3 -mcpu=native -flto -ffp-contract=off -w -DCONFIG_TEMPER_BENCH_COIL_MAX_C=105 -DCONFIG_TEMPER_BENCH_COOKER=1 -DDEAD_TIME_NS=500 -DFREQ_MAX_KHZ=50.0f -DFREQ_MIN_KHZ=38.0f -DHOST_BUILD -DOCP_THRESHOLD_AMPS=50.0f -DOVP_THRESHOLD_VOLTS=390.0f -DPAN_NO_LOAD_AMPS=20.0f -DPAN_VALID_MAX_AMPS=15.0f -DPAN_VALID_MIN_AMPS=3.0f -DTEMPER_PAN_CONTROL_C1=1 -DTEMP_PRECISION_C=0.5f -DTHERMAL_SHUTDOWN_C=85.0f -DWATCHDOG_TIMEOUT_MS=1600 "$@" \
 -I$T -I$F -I$F/test/unity -I$F/components/hal/include -I$F/components/hal/mock -I$F/components/control -I$F/components/safety -I$F/main -I$F/components/sensors/include \
 $F/test/unity/unity.c $F/components/control/{pan_temp_estimator,contact_shift,plant_gain,pan_rate_pid,contact_check,pan_sensor_guard,pan_temp_loop,pan_supervisor,current_sense_check,pan_leak_check,pan_rim_limit,pan_cold_soak,pan_soak_store,pan_dry_guard}.c \
 $F/components/sensors/rtd_convert.c $F/components/sensors/rim_ntc.c $F/main/pan_control.c $F/main/state_machine.c $F/main/state_handlers.c \
 $F/components/control/{cook_menu,probe_loop,thermal_mgmt,low_temp_control,pid_control,thermal_mass,profiles}.c \
 $F/test/state_machine_stubs.c $SRC -lm -o $OUT
