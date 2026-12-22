/**
 * @file rtd_service.c
 * @brief Board-owned SPI2/MAX31865 bootstrap and DRDY handoff.
 *
 * Integrated controller, layout L2: SPI2 on RTD_SCK 11 / RTD_SDI (MOSI) 13 / RTD_SDO (MISO) 12,
 * CS 10, mode 3 so the MCP3202 can share the bus (DECISIONS C20). DRDY moved from GPIO14 to the
 * TCA9555 P07 (C23), so it is no longer an interrupt: the control task samples its level from the
 * expander snapshot every tick. The fault-cycle and conversion schedule is in rtd_service.h. A
 * missed or stuck DRDY ends in the fail-silent timeout (fail-closed), never in a stale reading.
 */

#include "rtd_service.h"

#include "hal.h"
#include "max31865.h"
#include "rtd_convert.h"
#include "state_machine.h"
#include "controller_pins.h"

#include <math.h>
#include <string.h>

/* SPI2 maps to HAL bus zero. MAX31865 supports modes 1 and 3; mode 3 is shared with the MCP3202
 * (C20). A 500 kHz clock is comfortably below its 5 MHz maximum while bring-up remains pending. */
#define RTD_SPI2_BUS       0
#define RTD_SPI_CLOCK_HZ   500000u

static max31865_device_t s_max31865;
static rtd_drdy_level_fn s_drdy_level;
static void *s_drdy_ctx;
static bool s_ready;
static bool s_bootstrap_failed;
static bool s_bootstrap_failure_reported;

typedef enum {
    RTD_PHASE_BIAS = 0,   /* VBIAS on, conversions off: wait STEP             */
    RTD_PHASE_STEP1,      /* manual step 1 written: wait STEP                 */
    RTD_PHASE_STEP2,      /* manual step 2 written: poll D3:D2, read 07h      */
    RTD_PHASE_RESTART,    /* 07h clean: wait RESTART from step 2              */
    RTD_PHASE_CONVERTING,
} rtd_phase_t;
static rtd_phase_t s_phase;
static uint8_t s_wait_ticks;          /* ticks waiting for the current cycle / conversion */
static hal_time_us_t s_phase_t0_us;   /* start of the running manual-cycle wait */
static bool s_drdy_armed;             /* DRDY seen high (released) since the last data read */

/* Latest RTD data word, read on each conversion (rtd_service_latest_word). */
static uint16_t s_rtd_word;
static bool s_rtd_word_valid;
static uint8_t s_rtd_word_age_ticks;
static hal_time_us_t s_word_at_us;

static bool word_fresh(void)
{
    if (!s_ready || !s_rtd_word_valid || s_rtd_word_age_ticks > RTD_DRDY_TIMEOUT_CONTROL_TICKS)
        return false;
    hal_time_us_t now = hal_timer->get_time_us();
    return now >= s_word_at_us && now - s_word_at_us <= RTD_WORD_MAX_AGE_US;
}

/* Converted sample and the reset verification (sensor-r3 D-RESET). */
typedef enum {
    RTD_VERIFY_NONE = 0,
    RTD_VERIFY_REQUESTED,    /* starts on the next converting tick */
    RTD_VERIFY_RUNNING,
    RTD_VERIFY_CYCLE_CLEAN,  /* 07h read 0: waiting for an unflagged conversion */
    RTD_VERIFY_CLEAN,
} rtd_verify_t;
static rtd_verify_t s_verify;
static bool s_power_up;               /* the running fault cycle is the power-up one */
static rtd_convert_params_t s_conv;
static rtd_sample_t s_sample;
static bool s_have_sample;
static uint16_t s_same_code;

/* CR-2 gain calibration (rtd_service.h). */
static const rtd_cal_store_t *s_cal_store;
static rtd_cal_permit_off_fn s_cal_permit_off;
static void *s_cal_permit_ctx;
static rtd_cal_state_t s_cal_state;
static rtd_cal_reject_t s_cal_reject;
static struct {
    bool active;
    uint8_t channel;
    float r_cal_ohm, board_temp_c;
    rtd_cal_acc_t acc;
    bool have_report;
    rtd_cal_report_t report;
} s_cal;

void rtd_service_set_drdy_source(rtd_drdy_level_fn level, void *context)
{
    s_drdy_level = level;
    s_drdy_ctx = context;
}

static bool drdy_sample(bool refresh, bool *low)
{
    return s_drdy_level != NULL && s_drdy_level(s_drdy_ctx, refresh, low);
}

static void report_bootstrap_failure_once(void)
{
    if (!s_bootstrap_failure_reported) {
        s_bootstrap_failure_reported = true;
        state_machine_report_rtd_device_fault(false, true, NULL);
    }
}

static void cal_abort_if_running(void);

/* Terminal: a fault went to the state machine (which has latched the power cut). */
static void fail_closed(bool report_open)
{
    cal_abort_if_running();
    s_ready = false;
    if (report_open) {
        state_machine_report_rtd_device_fault(false, true, NULL);
    }
}

hal_status_t rtd_service_bootstrap(void)
{
    const hal_spi_config_t spi_config = {
        .clock_hz = RTD_SPI_CLOCK_HZ,
        .mode = CTRL_RTD_SPI_MODE,
        .pin_mosi = CTRL_GPIO_RTD_SDI,
        .pin_miso = CTRL_GPIO_RTD_SDO,
        .pin_sclk = CTRL_GPIO_RTD_SCK,
        .pin_cs = CTRL_GPIO_RTD_CS_N,
        .cs_active_high = false,
    };
    hal_spi_device_t spi_device = NULL;
    hal_status_t status;

    s_max31865.spi_device = NULL;
    s_ready = false;
    s_bootstrap_failed = false;
    s_bootstrap_failure_reported = false;
    s_phase = RTD_PHASE_BIAS;
    s_wait_ticks = 0u;
    s_phase_t0_us = 0u;
    s_drdy_armed = false;
    s_rtd_word = 0u;
    s_rtd_word_valid = false;
    s_rtd_word_age_ticks = 0u;
    s_verify = RTD_VERIFY_NONE;
    s_power_up = true;
    rtd_convert_default_params(&s_conv);
    s_conv.loading_correction = true; /* CR-1 is fitted (controller C37) */
    /* CR-2: the stored factor, only if it validates; else 1.0 and the reason. */
    memset(&s_cal, 0, sizeof s_cal);
    s_cal_state = rtd_cal_load(s_cal_store, RTD_CAL_CH_PAN, &s_conv, &s_conv.gain_cal, NULL, &s_cal_reject);
    s_sample = (rtd_sample_t){0};
    s_have_sample = false;
    s_same_code = 0u;

    if (hal_spi == NULL || hal_timer == NULL || s_drdy_level == NULL) {
        s_bootstrap_failed = true;
        return HAL_ERROR_NOT_READY;
    }

    status = hal_spi->bus_init(RTD_SPI2_BUS, &spi_config);
    if (status != HAL_OK) {
        s_bootstrap_failed = true;
        return status;
    }

    status = hal_spi->device_add(RTD_SPI2_BUS, &spi_config, &spi_device);
    if (status != HAL_OK) {
        s_bootstrap_failed = true;
        return status;
    }

    /* Thresholds, then VBIAS on; the control tick runs the manual fault cycle. */
    status = max31865_initialize(&s_max31865, spi_device);
    if (status != HAL_OK) {
        s_bootstrap_failed = true;
        return status;
    }

    s_phase_t0_us = hal_timer->get_time_us();
    s_ready = true;
    return HAL_OK;
}

/* Read the data word (releases DRDY), then re-sample DRDY: the next low counts as a new
 * conversion only once DRDY has been seen high. A DRDY stuck low therefore yields one
 * conversion and then the fail-silent timeout. */
static bool read_word_and_rearm(uint16_t *word)
{
    bool ok = max31865_read_rtd_word(&s_max31865, word) == HAL_OK;
    bool low = true;
    s_drdy_armed = ok && drdy_sample(true, &low) && !low;
    return ok;
}

static bool waited(uint32_t wait_us)
{
    const hal_time_us_t now = hal_timer->get_time_us();
    return now >= s_phase_t0_us && now - s_phase_t0_us >= wait_us;
}

static void enter(rtd_phase_t phase)
{
    s_phase = phase;
    s_wait_ticks = 0u;
}

/* A phase that never completes (stopped clock, chip stuck in its cycle) must not leave the RTD
 * unmonitored. */
static void phase_wait(void)
{
    if (++s_wait_ticks >= RTD_DRDY_TIMEOUT_CONTROL_TICKS) {
        fail_closed(true);
    }
}

/* Release a stale DRDY, then start conversions. */
static void start_converting(void)
{
    uint16_t discard = 0u;
    (void)read_word_and_rearm(&discard); /* no conversion yet */
    if (max31865_start_conversions(&s_max31865) != HAL_OK) {
        fail_closed(true);
        return;
    }
    enter(RTD_PHASE_CONVERTING);
    s_power_up = false;
}

static void tick_fault_cycle(void)
{
    bool done = false;
    bool reported = false;

    switch (s_phase) {
    case RTD_PHASE_BIAS:
    case RTD_PHASE_STEP1:
        if (!waited(RTD_FAULT_CYCLE_STEP_US)) {
            phase_wait();
            return;
        }
        if ((s_phase == RTD_PHASE_BIAS ? max31865_manual_fault_step1(&s_max31865)
                                       : max31865_manual_fault_step2(&s_max31865)) != HAL_OK) {
            fail_closed(true); /* step 2 without step 1 would be the automatic cycle */
            return;
        }
        s_phase_t0_us = hal_timer->get_time_us();
        enter(s_phase == RTD_PHASE_BIAS ? RTD_PHASE_STEP1 : RTD_PHASE_STEP2);
        return;
    case RTD_PHASE_STEP2:
        if (max31865_fault_cycle_done(&s_max31865, &done) != HAL_OK) {
            fail_closed(true);
            return;
        }
        if (!done) {
            phase_wait();
            return;
        }
        if (max31865_check_fault_status(&s_max31865, state_machine_report_rtd_device_fault, NULL,
                                        &reported) != HAL_OK || (reported && s_power_up)) {
            fail_closed(false); /* the driver has reported */
            return;
        }
        if (!s_power_up) {
            /* Reset verification. Flagged: refuse the reset, keep converting. */
            s_verify = reported ? RTD_VERIFY_NONE : RTD_VERIFY_CYCLE_CLEAN;
        }
        enter(RTD_PHASE_RESTART);
        /* fall through */
    case RTD_PHASE_RESTART:
        if (!waited(RTD_FAULT_CYCLE_RESTART_US)) { /* s_phase_t0_us is still step 2's */
            phase_wait();
            return;
        }
        start_converting();
        return;
    case RTD_PHASE_CONVERTING:
    default:
        return;
    }
}

/* ---- CR-2 calibration run ---- */
/* The frozen-code stop (RTD_FROZEN_CONVERSIONS identical codes) is held off while a run is active: a
 * noiseless calibration resistor is a legitimately constant input, and the run may be longer than the stop
 * (N up to RTD_CAL_N_MAX) or start after the resistor has already sat on the input. Holding it off is safe
 * because every sample of a run re-checks cal_power_safe() (IDLE/fault state and RUN_EN provably low), and the
 * count restarts from zero when the run ends, so a stuck converter after a run still trips a full window
 * later. A stuck converter during a run gives sigma = 0, which the console report flags (< 0.5 LSB). */

static bool cal_power_safe(void)
{
    const system_state_t st = state_machine_get_state();
    const bool safe_state = st == STATE_IDLE || st == STATE_FAULT || st == STATE_RUNAWAY_FAULT;
    return safe_state && s_cal_permit_off != NULL && s_cal_permit_off(s_cal_permit_ctx);
}

static void cal_end(rtd_cal_run_t result)
{
    rtd_cal_report_t rep;
    rtd_cal_record_t rec;
    rtd_cal_run_t r = result;
    if (r == RTD_CAL_RUN_OK) {
        r = rtd_cal_finish(&s_cal.acc, s_cal.channel, &s_conv, s_cal.r_cal_ohm, s_cal.board_temp_c, &rec, &rep);
        if (r == RTD_CAL_RUN_OK) {
            float g = s_conv.gain_cal;
            r = rtd_cal_commit(s_cal_store, &rec, &s_conv, &g);
            if (r == RTD_CAL_RUN_OK) { /* validated, written, read back: apply live */
                s_conv.gain_cal = g;
                s_cal_state = RTD_CAL_CALIBRATED;
                s_cal_reject = RTD_CAL_REJECT_NONE;
            }
        }
    } else {
        (void)rtd_cal_finish(&s_cal.acc, s_cal.channel, &s_conv, s_cal.r_cal_ohm, s_cal.board_temp_c, NULL, &rep);
    }
    rep.result = r;
    rep.gain = s_conv.gain_cal; /* the factor now applied (new on OK, unchanged otherwise) */
    s_cal.report = rep;
    s_cal.have_report = true;
    s_cal.active = false;
}

/* One conversion during a run: the gate first, then the fault bit, then the code. */
static void cal_sample(uint16_t code, bool flagged, uint8_t fault_status)
{
    if (!s_cal.active) return;
    if (!cal_power_safe()) {
        cal_end(RTD_CAL_RUN_ABORTED);
        return;
    }
    if (rtd_cal_acc_add(&s_cal.acc, code, flagged, fault_status))
        cal_end(s_cal.acc.fault ? RTD_CAL_RUN_FAULT : RTD_CAL_RUN_OK);
}

/* Convert one data word. A flagged word is reported and kept: the converter stays up so the probe can
 * be verified for a reset, and a flagged over-temperature stays a temperature (D-OPEN). False when
 * the service has stopped. */
static bool take_sample(uint16_t word)
{
    const bool flagged = (word & MAX31865_RTD_WORD_FAULT) != 0u;
    rtd_sample_t smp = {.code = (uint16_t)(word >> 1), .spi_ok = true, .seq = s_sample.seq + 1u};

    if (flagged && (max31865_read_fault_status(&s_max31865, &smp.fault_status) != HAL_OK ||
                    smp.fault_status == 0u)) {
        fail_closed(true); /* flagged, with no readable reason */
        return false;
    }
    smp.r_ohm = rtd_convert_code_to_ohm(&s_conv, smp.code);
    smp.t_c = rtd_convert_code_to_c(&s_conv, smp.code);
    smp.cal_state = (uint8_t)s_cal_state;
    if (s_cal.active) {
        s_same_code = 0u; /* frozen-code stop held off during a calibration run (see above) */
    } else {
        s_same_code = s_sample.seq != 0u && smp.code == s_sample.code ? (uint16_t)(s_same_code + 1u) : 1u;
    }
    s_sample = smp;
    s_have_sample = true;

    if (flagged) {
        s_verify = RTD_VERIFY_NONE;
        max31865_report_status(state_machine_report_rtd_device_fault, smp.fault_status, NULL);
    } else if (s_verify == RTD_VERIFY_CYCLE_CLEAN) {
        s_verify = RTD_VERIFY_CLEAN;
    }
    cal_sample(smp.code, flagged, smp.fault_status);
    if (s_same_code >= RTD_FROZEN_CONVERSIONS) {
        fail_closed(false);
        state_machine_report_rtd_frozen();
        return false;
    }
    return true;
}

static void tick_converting(void)
{
    bool low = false;
    bool sampled = drdy_sample(false, &low);
    bool completed = false;

    if (s_verify == RTD_VERIFY_REQUESTED) {
        /* VBIAS has been on throughout, so step 1 follows the clear at once. */
        if (max31865_bias_on_clear(&s_max31865) != HAL_OK ||
            max31865_manual_fault_step1(&s_max31865) != HAL_OK) {
            fail_closed(true);
            return;
        }
        s_verify = RTD_VERIFY_RUNNING;
        s_phase_t0_us = hal_timer->get_time_us();
        enter(RTD_PHASE_STEP1);
        return;
    }

    if (sampled && !low) {
        s_drdy_armed = true;
    } else if (sampled && low && s_drdy_armed) {
        uint16_t word = 0u;
        completed = true;
        s_rtd_word_valid = read_word_and_rearm(&word);
        s_rtd_word = word;
        s_word_at_us = hal_timer->get_time_us();
        s_rtd_word_age_ticks = 0u;
        s_wait_ticks = 0u;
        if (!s_rtd_word_valid) {
            s_sample.spi_ok = false;
            s_have_sample = false;
            if (s_cal.active) cal_end(RTD_CAL_RUN_ABORTED);
        } else if (!take_sample(word)) {
            return;
        }
    }

    if (!completed && ++s_wait_ticks >= RTD_DRDY_TIMEOUT_CONTROL_TICKS) {
        /* A silent MAX31865 or broken DRDY path must not leave the RTD interlock unmonitored. */
        fail_closed(true);
        return;
    }
}

void rtd_service_control_tick(void)
{
    if (s_rtd_word_age_ticks < UINT8_MAX) {
        s_rtd_word_age_ticks++;
    }

    if (s_bootstrap_failed) {
        /* Bootstrap runs before the control task. Report the failure here so
         * only the control task changes state-machine context. */
        report_bootstrap_failure_once();
        return;
    }
    if (!s_ready) {
        return;
    }
    if (s_phase == RTD_PHASE_CONVERTING) {
        tick_converting();
    } else {
        tick_fault_cycle();
    }
}

bool rtd_service_startup(void (*step)(void *context), void *context)
{
    for (uint32_t i = 0u; i < RTD_STARTUP_MAX_TICKS; i++) {
        if (step != NULL) {
            step(context);
        }
        rtd_service_control_tick();
        if (rtd_service_latest_word(NULL, NULL)) {
            return true;
        }
        if (!s_ready) {
            return false; /* reported by the tick */
        }
    }
    fail_closed(true);
    return false;
}

bool rtd_service_is_ready(void)
{
    return s_ready;
}

bool rtd_service_converting(void)
{
    return s_ready && s_phase == RTD_PHASE_CONVERTING;
}

bool rtd_service_latest_word(uint16_t *rtd_word, uint8_t *age_ticks)
{
    if (!word_fresh()) {
        return false;
    }
    if (rtd_word != NULL) {
        *rtd_word = s_rtd_word;
    }
    if (age_ticks != NULL) {
        *age_ticks = s_rtd_word_age_ticks;
    }
    return true;
}

bool rtd_service_latest_sample(rtd_sample_t *out)
{
    if (out == NULL || !s_have_sample || !word_fresh()) {
        return false;
    }
    *out = s_sample;
    return true;
}

bool rtd_service_fault_status_clean(void)
{
    if (!s_ready) {
        return false;
    }
    if (s_verify == RTD_VERIFY_CLEAN) {
        s_verify = RTD_VERIFY_NONE; /* consumed by the reset it allows */
        return true;
    }
    if (s_verify == RTD_VERIFY_NONE) {
        s_verify = RTD_VERIFY_REQUESTED;
    }
    return false;
}

/* ---- CR-2 calibration API ---- */
static void cal_abort_if_running(void)
{
    if (s_cal.active) cal_end(RTD_CAL_RUN_ABORTED);
}

void rtd_service_set_cal_store(const rtd_cal_store_t *store)
{
    s_cal_store = store;
}

void rtd_service_set_cal_permit_off(rtd_cal_permit_off_fn fn, void *context)
{
    s_cal_permit_off = fn;
    s_cal_permit_ctx = context;
}

rtd_cal_state_t rtd_service_cal_state(uint8_t channel, float *gain, rtd_cal_reject_t *why)
{
    if (channel != RTD_CAL_CH_PAN) { /* the food channel is not calibrated yet */
        if (gain) *gain = 1.0f;
        if (why) *why = RTD_CAL_REJECT_NONE;
        return RTD_CAL_UNCALIBRATED;
    }
    if (gain) *gain = s_conv.gain_cal;
    if (why) *why = s_cal_reject;
    return s_cal_state;
}

rtd_cal_run_t rtd_service_cal_start(uint8_t channel, float r_cal_ohm, uint32_t n, float board_temp_c)
{
    if (channel != RTD_CAL_CH_PAN || !isfinite(r_cal_ohm) || !(r_cal_ohm > 0.0f) || n < RTD_CAL_N_MIN ||
        n > RTD_CAL_N_MAX)
        return RTD_CAL_RUN_BAD_ARGS;
    if (s_cal.active) return RTD_CAL_RUN_REFUSED_BUSY;
    if (s_cal_store == NULL) return RTD_CAL_RUN_NO_STORE;
    if (!cal_power_safe()) return RTD_CAL_RUN_REFUSED_NOT_SAFE;
    if (!rtd_service_converting()) return RTD_CAL_RUN_REFUSED_NOT_CONVERTING;
    s_cal.channel = channel;
    s_cal.r_cal_ohm = r_cal_ohm;
    s_cal.board_temp_c = isinf(board_temp_c) ? NAN : board_temp_c;
    s_cal.have_report = false;
    rtd_cal_acc_start(&s_cal.acc, n);
    s_same_code = 0u; /* the resistor may already have sat on the input before the command */
    s_cal.active = true;
    return RTD_CAL_RUN_RUNNING;
}

rtd_cal_run_t rtd_service_cal_clear(uint8_t channel)
{
    if (channel != RTD_CAL_CH_PAN) return RTD_CAL_RUN_BAD_ARGS;
    if (s_cal.active) return RTD_CAL_RUN_REFUSED_BUSY;
    if (s_cal_store == NULL || s_cal_store->erase == NULL) return RTD_CAL_RUN_NO_STORE;
    if (!cal_power_safe()) return RTD_CAL_RUN_REFUSED_NOT_SAFE;
    if (!s_cal_store->erase(s_cal_store->ctx, channel)) return RTD_CAL_RUN_STORE_FAILED;
    s_conv.gain_cal = 1.0f;
    s_cal_state = RTD_CAL_UNCALIBRATED;
    s_cal_reject = RTD_CAL_REJECT_NONE;
    return RTD_CAL_RUN_OK;
}

bool rtd_service_cal_result(rtd_cal_report_t *out)
{
    if (!s_cal.have_report) return false;
    s_cal.have_report = false;
    if (out) *out = s_cal.report;
    return true;
}

bool rtd_service_cal_busy(void)
{
    return s_cal.active;
}
