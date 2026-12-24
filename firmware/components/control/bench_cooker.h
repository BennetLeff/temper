#ifndef TEMPER_BENCH_COOKER_H
#define TEMPER_BENCH_COOKER_H
/*
 * Limits for the open bench cooker (hardware/cooker-set/bench-cooker): a bought coil of unknown wire class, a pan
 * sensor under undrilled glass, water only. CONFIG_TEMPER_BENCH_COOKER selects them. Every temperature limit here is lower
 * than the normal one (asserted here and in the test); only the preheat time is longer, because water at 0.65 to 1 kW is slow.
 * firmware/test/test_bench_cooker.c runs them against a model of a pan of water.
 */
#ifdef ESP_PLATFORM
#include "sdkconfig.h"
#endif
#include "../../config.h"

#if CONFIG_TEMPER_BENCH_COOKER
#ifndef CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
#define CONFIG_TEMPER_BENCH_SPRUNG_MAX_C 0
#endif
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C  /* sprung sensor C1 through drilled glass (hardware/cooker-set/sensor-c1): raised step by step, each released by the reviewer */
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C < 100 || CONFIG_TEMPER_BENCH_SPRUNG_MAX_C > 250
#error "sprung sensor: 100 to 250 C"
#endif
#define COOK_MAX_TARGET_C        ((float)CONFIG_TEMPER_BENCH_SPRUNG_MAX_C)
#define COOK_PAN_CAP_C           (CONFIG_TEMPER_BENCH_SPRUNG_MAX_C + 30 > 250 ? 250.0f : (float)(CONFIG_TEMPER_BENCH_SPRUNG_MAX_C + 30))
#else
#define COOK_MAX_TARGET_C        100.0f    /* the sensor reads low: 100 C there still boils water, and holds a dry pan */
#define COOK_PAN_CAP_C           130.0f    /* as read, on the pan sensor and the rim bead */
#endif
#define COOK_SINK_TRIP_C          77.0f    /* read about 5 C low: the hottest device face is then at 82 C, its transistor at 125 C */
#define COOK_COIL_TRIP_C         ((float)CONFIG_TEMPER_BENCH_COIL_MAX_C)
#define COOK_MAX_PREHEAT_MS      (45u * 60u * 1000u) /* 2 kg of water at 650 W takes about 25 min in the model */
#define COOK_FULL_BLOWER         1
#define COOK_START_ARMS          1         /* one press after power-up: START resets the latch, then heats */
_Static_assert(CONFIG_TEMPER_BENCH_COIL_MAX_C <= 130, "bench coil limit only goes down");
#else
#define COOK_MAX_TARGET_C        MAX_TEMP
#define COOK_PAN_CAP_C           250.0f    /* owner, 2026-10-09 */
#define COOK_SINK_TRIP_C         OVER_TEMP_THRESHOLD
#define COOK_COIL_TRIP_C         165.0f
#define COOK_MAX_PREHEAT_MS      MAX_PREHEAT_TIME_MS
#define COOK_FULL_BLOWER         0
#define COOK_START_ARMS          0
#endif

/* Board fan 3, its speed read on J15 (EMC2301). At the driver's default range (32.768 kHz tach clock, 2 pulses per turn, multiplier 2)
 * rpm = 3932160 x 2 / count: 1310 is 6000 rpm, and a stopped fan reads near full scale. The 9000 rpm fan reads about 870. */
#define BOARD_FAN_COUNT_MAX 1310u
#define BOARD_FAN_BAD_S     5u /* one check a second */
#endif
