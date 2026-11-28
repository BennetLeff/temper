/**
 * @file rtd_cal.h
 * @brief CR-2 single-point RTD gain calibration: the stored record, its validation, the sampling
 *        accumulator and the store interface (controller DECISIONS C52/C53, CR-2 gate 1b).
 *
 * Pure, no hardware access: the NVS binding is main/rtd_cal_nvs.c, the service wiring is rtd_service.c.
 *
 * The factor feeds the over-temperature path's input (every pan reading), so nothing is ever applied
 * unless it passes rtd_cal_validate(): format version, channel, CRC-32, finite fields, and the factor
 * recomputed from the record's own code_mean and r_cal_ohm by rtd_convert_gain_cal() (|gain - 1| <=
 * RTD_GAIN_CAL_MAX_DEV) agreeing with the stored one. Anything else is gain 1.0 with a state that says
 * why: UNCALIBRATED (no record), REJECTED (a record that fails validation), STORE_ERROR (the store could
 * not be read; not evidence that there is no record).
 *
 * Record, RTD_CAL_RECORD_BYTES, little-endian, packed by rtd_cal_encode() (never a struct dump):
 *    0  u8   version (RTD_CAL_RECORD_VERSION)
 *    1  u8   channel (RTD_CAL_CH_*)
 *    2  u16  n            conversions averaged
 *    4  f32  gain         the factor (rtd_convert_params_t.gain_cal)
 *    8  f32  r_cal_ohm    the known resistor on the RTD input
 *   12  f32  code_mean    mean 15-bit code of the n conversions
 *   16  f32  code_sigma   their standard deviation, LSB
 *   20  f32  board_temp_c bay NTC at calibration; NaN when not available
 *   24  u32  crc32        IEEE 802.3 (reflected 0xEDB88320) over bytes 0..23
 */
#ifndef RTD_CAL_H
#define RTD_CAL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "rtd_convert.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RTD_CAL_CH_PAN   0u /* U30, the pan Pt100 (calibrated now) */
#define RTD_CAL_CH_FOOD  1u /* U50, the food Pt1000 (store reserved; not calibrated yet) */
#define RTD_CAL_CHANNELS 2u

#define RTD_CAL_RECORD_VERSION 1u
#define RTD_CAL_RECORD_BYTES   28u

/* Conversions per run. Default 240 (4.0 s at the 60 Hz continuous rate, 16.7 ms each). rtd_convert.h:
 * 0.01 K at 250 degC leaves 0.25 LSB for the calibration code, and 3 sigma / sqrt(N) <= 0.25 LSB needs
 * N >= 144 sigma^2: 240 covers a code sigma up to 1.29 LSB. It also stays below RTD_FROZEN_CONVERSIONS
 * (250 identical codes in a row stop the service as a frozen converter, rtd_service.h): a noiseless
 * resistor (sigma = 0, where averaging cannot beat the integer residual of <= 0.020 K at 250 degC)
 * still completes and reports sigma = 0. The run reports sigma and the resolution it reached
 * (rtd_cal_report_t), so a noisier board shows that it needs more, up to RTD_CAL_N_MAX (68 s, sigma up to
 * 5.3 LSB, above the data sheet's ~3.5 LSB input-referred figure). */
#define RTD_CAL_N_DEFAULT 240u
#define RTD_CAL_N_MIN     1u
#define RTD_CAL_N_MAX     4096u

/* The stored factor must equal the one recomputed from the record: a relative 1e-6 (about 8 float
 * ulp) allows a rebuild with different floating-point contraction, nothing more. */
#define RTD_CAL_GAIN_MATCH_REL 1e-6

typedef enum {
    RTD_CAL_UNCALIBRATED = 0, /* no record: gain 1.0 */
    RTD_CAL_CALIBRATED = 1,   /* a validated record is applied */
    RTD_CAL_REJECTED = 2,     /* a record failed validation: gain 1.0 */
    RTD_CAL_STORE_ERROR = 3,  /* the store could not be read: gain 1.0 */
} rtd_cal_state_t;

typedef enum {
    RTD_CAL_REJECT_NONE = 0,
    RTD_CAL_REJECT_LENGTH,
    RTD_CAL_REJECT_CRC,
    RTD_CAL_REJECT_VERSION,
    RTD_CAL_REJECT_CHANNEL,
    RTD_CAL_REJECT_FIELDS,    /* non-finite value, n out of range, negative sigma */
    RTD_CAL_REJECT_FACTOR,    /* rtd_convert_gain_cal() rejects the record's code_mean / r_cal_ohm */
    RTD_CAL_REJECT_MISMATCH,  /* stored gain differs from the recomputed one */
} rtd_cal_reject_t;

typedef struct {
    uint8_t version;
    uint8_t channel;
    uint16_t n;
    float gain;
    float r_cal_ohm;
    float code_mean;
    float code_sigma;
    float board_temp_c;
} rtd_cal_record_t;

/* ---- store (HAL-style; NVS on the target, a fake in the host tests) ---- */
typedef enum {
    RTD_CAL_LOAD_OK = 0,        /* *len bytes read (a too-long blob: OK with *len = 0, i.e. rejected) */
    RTD_CAL_LOAD_NOT_FOUND = 1,
    RTD_CAL_LOAD_ERROR = 2,
} rtd_cal_load_t;

typedef struct {
    rtd_cal_load_t (*load)(void *ctx, uint8_t channel, uint8_t *buf, size_t cap, size_t *len);
    bool (*save)(void *ctx, uint8_t channel, const uint8_t *buf, size_t len); /* written and committed */
    bool (*erase)(void *ctx, uint8_t channel); /* no record counts as erased; committed */
    void *ctx;
} rtd_cal_store_t;

uint32_t rtd_cal_crc32(const uint8_t *buf, size_t len);
void rtd_cal_encode(const rtd_cal_record_t *rec, uint8_t out[RTD_CAL_RECORD_BYTES]);
/* Length and CRC only; the content is judged by rtd_cal_validate(). */
rtd_cal_reject_t rtd_cal_decode(const uint8_t *buf, size_t len, rtd_cal_record_t *rec);
/* CALIBRATED with *gain = the record's factor, or REJECTED (*gain = 1.0f, *why says why). base: the
 * channel's conversion parameters (its gain_cal is ignored). */
rtd_cal_state_t rtd_cal_validate(const rtd_cal_record_t *rec, uint8_t channel, const rtd_convert_params_t *base,
                                 float *gain, rtd_cal_reject_t *why);
/* Reads and validates channel's record. *gain is 1.0f unless the result is CALIBRATED. rec and why
 * may be NULL. */
rtd_cal_state_t rtd_cal_load(const rtd_cal_store_t *store, uint8_t channel, const rtd_convert_params_t *base,
                             float *gain, rtd_cal_record_t *rec, rtd_cal_reject_t *why);

/* ---- one calibration run ---- */
typedef enum {
    RTD_CAL_RUN_OK = 0,
    RTD_CAL_RUN_RUNNING,         /* accepted, sampling */
    RTD_CAL_RUN_REFUSED_NOT_SAFE,/* power stage not provably off (state, RUN_EN) */
    RTD_CAL_RUN_REFUSED_BUSY,
    RTD_CAL_RUN_REFUSED_NOT_CONVERTING,
    RTD_CAL_RUN_BAD_ARGS,        /* channel not supported, n out of range, r_cal not finite > 0 */
    RTD_CAL_RUN_NO_STORE,
    RTD_CAL_RUN_FAULT,           /* a MAX31865 fault bit during sampling: nothing written */
    RTD_CAL_RUN_ABORTED,         /* left the safe state, SPI failure or service stopped: nothing written */
    RTD_CAL_RUN_BAD_FACTOR,      /* rtd_convert_gain_cal() rejected the result: nothing written */
    RTD_CAL_RUN_STORE_FAILED,    /* save or erase failed: the previous factor is kept */
    RTD_CAL_RUN_VERIFY_FAILED,   /* read-back differs or does not validate: the previous factor is kept */
} rtd_cal_run_t;

typedef struct {
    uint32_t n_target, n;
    uint16_t code0;          /* first code: the sums are taken relative to it (no cancellation) */
    double sum, sumsq;       /* of (code - code0) */
    uint16_t code_min, code_max;
    bool fault;
    uint8_t fault_status;    /* 07h of the first flagged conversion */
} rtd_cal_acc_t;

void rtd_cal_acc_start(rtd_cal_acc_t *a, uint32_t n_target);
/* One conversion. flagged: the data word's fault bit; fault_status its 07h (0 if not read). Returns
 * true when the run is complete (n_target reached, or a fault, which ends it at once). */
bool rtd_cal_acc_add(rtd_cal_acc_t *a, uint16_t code, bool flagged, uint8_t fault_status);
double rtd_cal_acc_mean(const rtd_cal_acc_t *a);
double rtd_cal_acc_sigma(const rtd_cal_acc_t *a); /* population standard deviation, LSB */

typedef struct {
    rtd_cal_run_t result;
    rtd_gain_cal_status_t factor_status; /* rtd_convert_gain_cal()'s verdict when it ran */
    uint8_t channel;
    uint32_t n;
    float gain;              /* the new factor (OK), else the factor still applied */
    float code_mean, code_sigma;
    uint16_t code_min, code_max;
    uint8_t fault_status;
    float mean_3sigma_lsb;   /* 3 sigma / sqrt(n): the code-mean resolution reached */
    float resolution_k_250c; /* that resolution as K at 250 degC (0.25 LSB = 0.01 K) */
} rtd_cal_report_t;

/* Ends a complete accumulation: fault -> RUN_FAULT; else the factor from rtd_convert_gain_cal()
 * (BAD_FACTOR if rejected) and a record ready to commit. Fills the report's statistics. Writes nothing. */
rtd_cal_run_t rtd_cal_finish(const rtd_cal_acc_t *a, uint8_t channel, const rtd_convert_params_t *base,
                             float r_cal_ohm, float board_temp_c, rtd_cal_record_t *rec, rtd_cal_report_t *rep);
/* Validates rec first (never writes an invalid record), saves it, reads it back, compares the bytes
 * and validates the read-back. RUN_OK with *gain = the factor to apply; anything else leaves *gain. */
rtd_cal_run_t rtd_cal_commit(const rtd_cal_store_t *store, const rtd_cal_record_t *rec,
                             const rtd_convert_params_t *base, float *gain);

const char *rtd_cal_state_name(rtd_cal_state_t s);
const char *rtd_cal_reject_name(rtd_cal_reject_t r);
const char *rtd_cal_run_name(rtd_cal_run_t r);

/* ---- console command (bench), parsed purely so it is host-tested ----
 *   rtdcal pan <r_cal_ohm> [n]   start a run (n defaults to RTD_CAL_N_DEFAULT)
 *   rtdcal pan clear             erase the record, back to 1.0 / UNCALIBRATED
 *   rtdcal pan show              print the state and factor
 * "food" parses (the API is channel-indexed) and is refused by the service for now. */
typedef enum {
    RTD_CAL_CMD_NONE = 0, /* not an rtdcal line */
    RTD_CAL_CMD_START,
    RTD_CAL_CMD_CLEAR,
    RTD_CAL_CMD_SHOW,
    RTD_CAL_CMD_INVALID,  /* an rtdcal line that does not parse */
} rtd_cal_cmd_kind_t;

typedef struct {
    rtd_cal_cmd_kind_t kind;
    uint8_t channel;
    float r_cal_ohm;
    uint32_t n;
    float board_temp_c;   /* filled by the caller (NaN if none) */
} rtd_cal_cmd_t;

rtd_cal_cmd_kind_t rtd_cal_parse(const char *line, rtd_cal_cmd_t *out);

#ifdef __cplusplus
}
#endif

#endif /* RTD_CAL_H */
