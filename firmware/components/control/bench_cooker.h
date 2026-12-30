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
#define COOK_FLAT_TARGET_C       100.0f    /* the flat sensor's limits, and those of any sensor not yet proven to be C1 */
#define COOK_FLAT_CAP_C          130.0f
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C  /* sprung sensor C1 through drilled glass (hardware/cooker-set/sensor-c1): raised step by step, each released by the reviewer */
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C < 100 || CONFIG_TEMPER_BENCH_SPRUNG_MAX_C > 250
#error "sprung sensor: 100 to 250 C"
#endif
#define COOK_RING_C              280.0f    /* the hottest ring of the pan: the power is limited for it (pan_control.c) */
#define COOK_RING_K_PER_W        0.06f     /* ring over middle, for each watt: at least this, */
#define COOK_RING_S              32.0f     /* and this times the pan's K per joule */
#define COOK_RING_THIN_K_J       3.0e-3f   /* an empty pan of 1 mm steel: it learns 3.2 to 4.1e-3, one of 2 mm at most 2.7e-3 (model) */
#define COOK_RING_OTHER_K_J      4.1e-3f   /* a pan that came in the middle of a cook counts as the thinnest of those */
#define COOK_RING_THIN_S         37.0f     /* its ring stands 0.12 to 0.13 K over the middle for each watt */
#define COOK_SENSOR_LOW          0.012f    /* the sprung sensor loses heat to the glass beside it and reads low by so much of (pan - room): the loop aims lower by that. C1 as
                                            * drawn (4.9 mW/K, sensor-c1/study/thermal-axisym.json, G_hot and G_cold; 59 of contact): 0.004 to 0.02 by its contact. S1, which
                                            * replaces C1: 0.0056 (1.3 K at 250 C, pan-sensor/README.md). Put in what the bench measures. With 0 the pan's middle stood
                                            * 0.2 to 4.7 K over the setting at 230 C. Not from the bead: then a frozen reading and the bead held the pan between them, unseen */
#ifndef COOK_SPRUNG_TOP_C
#define COOK_SPRUNG_TOP_C        240.0f    /* the hottest setting for now, whatever the line above allows: over it the pan's middle passes 280 C in some fades of the contact, and
                                            * the cap takes the power first (model). 250 is the aim; the owner decides. The tests of the range itself are built with 250 */
#endif
#define COOK_MAX_TARGET_C        (CONFIG_TEMPER_BENCH_SPRUNG_MAX_C < COOK_SPRUNG_TOP_C ? (float)CONFIG_TEMPER_BENCH_SPRUNG_MAX_C : COOK_SPRUNG_TOP_C)
#define COOK_PAN_CAP_C           (CONFIG_TEMPER_BENCH_SPRUNG_MAX_C + 30 > 250 ? 250.0f : (float)(CONFIG_TEMPER_BENCH_SPRUNG_MAX_C + 30))
#else
#define COOK_MAX_TARGET_C        COOK_FLAT_TARGET_C /* the sensor reads low: 100 C there still boils water, and holds a dry pan */
#define COOK_PAN_CAP_C           COOK_FLAT_CAP_C /* as read, on the pan sensor and the rim bead */
#endif
#define COOK_SINK_TRIP_C          77.0f    /* read about 5 C low: the hottest device face is then at 82 C, its transistor at 125 C */
#define COOK_COIL_TRIP_C         ((float)CONFIG_TEMPER_BENCH_COIL_MAX_C)
#define COOK_MAX_PREHEAT_MS      (45u * 60u * 1000u) /* 2 kg of water at 650 W takes about 25 min in the model */
#ifndef CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS
#define CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS 0 /* preheat_progress.h */
#endif
#ifndef COOK_DRY_GUARD
#define COOK_DRY_GUARD           (!CONFIG_TEMPER_BENCH_SPRUNG_MAX_C) /* flat sensor: full power only once a load has shown, pan_dry_guard.h */
#endif
#define COOK_FULL_BLOWER         1         /* J10 at its full 12 V: the fans' speed is set by their own signal, box_fans.h */
#define COOK_START_ARMS          1         /* one press after power-up: START resets the latch, then heats */
_Static_assert(CONFIG_TEMPER_BENCH_COIL_MAX_C <= 130, "bench coil limit only goes down");
#else
#define COOK_MAX_TARGET_C        MAX_TEMP
#define COOK_PAN_CAP_C           250.0f    /* owner, 2026-10-09 */
#define COOK_SINK_TRIP_C         OVER_TEMP_THRESHOLD
#define COOK_COIL_TRIP_C         165.0f
#define COOK_MAX_PREHEAT_MS      MAX_PREHEAT_TIME_MS
#define COOK_FULL_BLOWER         0
#define COOK_DRY_GUARD           0
#define COOK_START_ARMS          0
#endif

#endif
