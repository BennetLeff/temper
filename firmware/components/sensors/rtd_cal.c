/**
 * @file rtd_cal.c
 * @brief CR-2 RTD gain calibration record, validation and run arithmetic (see rtd_cal.h).
 */
#include "rtd_cal.h"

#include <ctype.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

uint32_t rtd_cal_crc32(const uint8_t *buf, size_t len)
{
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; i++) {
        crc ^= buf[i];
        for (int b = 0; b < 8; b++) crc = (crc >> 1) ^ (0xEDB88320u & (uint32_t)-(int32_t)(crc & 1u));
    }
    return ~crc;
}

static void put_u16(uint8_t *p, uint16_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void put_u32(uint8_t *p, uint32_t v)
{
    for (int i = 0; i < 4; i++) p[i] = (uint8_t)(v >> (8 * i));
}
static void put_f32(uint8_t *p, float f)
{
    uint32_t v;
    memcpy(&v, &f, sizeof v);
    put_u32(p, v);
}
static uint16_t get_u16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static uint32_t get_u32(const uint8_t *p)
{
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
static float get_f32(const uint8_t *p)
{
    uint32_t v = get_u32(p);
    float f;
    memcpy(&f, &v, sizeof f);
    return f;
}

void rtd_cal_encode(const rtd_cal_record_t *rec, uint8_t out[RTD_CAL_RECORD_BYTES])
{
    out[0] = rec->version;
    out[1] = rec->channel;
    put_u16(out + 2, rec->n);
    put_f32(out + 4, rec->gain);
    put_f32(out + 8, rec->r_cal_ohm);
    put_f32(out + 12, rec->code_mean);
    put_f32(out + 16, rec->code_sigma);
    put_f32(out + 20, rec->board_temp_c);
    put_u32(out + 24, rtd_cal_crc32(out, 24));
}

rtd_cal_reject_t rtd_cal_decode(const uint8_t *buf, size_t len, rtd_cal_record_t *rec)
{
    if (buf == NULL || rec == NULL || len != RTD_CAL_RECORD_BYTES) return RTD_CAL_REJECT_LENGTH;
    if (get_u32(buf + 24) != rtd_cal_crc32(buf, 24)) return RTD_CAL_REJECT_CRC;
    rec->version = buf[0];
    rec->channel = buf[1];
    rec->n = get_u16(buf + 2);
    rec->gain = get_f32(buf + 4);
    rec->r_cal_ohm = get_f32(buf + 8);
    rec->code_mean = get_f32(buf + 12);
    rec->code_sigma = get_f32(buf + 16);
    rec->board_temp_c = get_f32(buf + 20);
    return RTD_CAL_REJECT_NONE;
}

static rtd_cal_state_t reject(float *gain, rtd_cal_reject_t *why, rtd_cal_reject_t r)
{
    if (gain) *gain = 1.0f;
    if (why) *why = r;
    return RTD_CAL_REJECTED;
}

rtd_cal_state_t rtd_cal_validate(const rtd_cal_record_t *rec, uint8_t channel, const rtd_convert_params_t *base,
                                 float *gain, rtd_cal_reject_t *why)
{
    if (rec == NULL || base == NULL) return reject(gain, why, RTD_CAL_REJECT_FIELDS);
    if (rec->version != RTD_CAL_RECORD_VERSION) return reject(gain, why, RTD_CAL_REJECT_VERSION);
    if (rec->channel != channel || channel >= RTD_CAL_CHANNELS) return reject(gain, why, RTD_CAL_REJECT_CHANNEL);
    /* board_temp_c may be NaN (not recorded), never infinite. */
    if (!isfinite(rec->gain) || !isfinite(rec->r_cal_ohm) || !isfinite(rec->code_mean) ||
        !isfinite(rec->code_sigma) || !(rec->code_sigma >= 0.0f) || isinf(rec->board_temp_c) ||
        rec->n < RTD_CAL_N_MIN || rec->n > RTD_CAL_N_MAX)
        return reject(gain, why, RTD_CAL_REJECT_FIELDS);
    float g = 0.0f;
    if (rtd_convert_gain_cal(base, rec->code_mean, rec->r_cal_ohm, &g) != RTD_GAIN_CAL_OK)
        return reject(gain, why, RTD_CAL_REJECT_FACTOR);
    if (fabs((double)rec->gain - (double)g) > RTD_CAL_GAIN_MATCH_REL * (double)g)
        return reject(gain, why, RTD_CAL_REJECT_MISMATCH);
    if (gain) *gain = rec->gain;
    if (why) *why = RTD_CAL_REJECT_NONE;
    return RTD_CAL_CALIBRATED;
}

rtd_cal_state_t rtd_cal_load(const rtd_cal_store_t *store, uint8_t channel, const rtd_convert_params_t *base,
                             float *gain, rtd_cal_record_t *rec, rtd_cal_reject_t *why)
{
    float g = 1.0f;
    rtd_cal_reject_t r = RTD_CAL_REJECT_NONE;
    rtd_cal_state_t st;
    rtd_cal_record_t tmp;
    uint8_t buf[RTD_CAL_RECORD_BYTES + 4];
    size_t len = 0;
    memset(&tmp, 0, sizeof tmp);
    if (store == NULL || store->load == NULL) {
        st = RTD_CAL_STORE_ERROR;
    } else {
        rtd_cal_load_t l = store->load(store->ctx, channel, buf, sizeof buf, &len);
        if (l == RTD_CAL_LOAD_NOT_FOUND) {
            st = RTD_CAL_UNCALIBRATED;
        } else if (l != RTD_CAL_LOAD_OK) {
            st = RTD_CAL_STORE_ERROR;
        } else if ((r = rtd_cal_decode(buf, len > sizeof buf ? 0 : len, &tmp)) != RTD_CAL_REJECT_NONE) {
            st = RTD_CAL_REJECTED;
        } else {
            st = rtd_cal_validate(&tmp, channel, base, &g, &r);
        }
    }
    if (st != RTD_CAL_CALIBRATED) g = 1.0f; /* never an unvalidated factor */
    if (gain) *gain = g;
    if (rec) *rec = tmp;
    if (why) *why = r;
    return st;
}

void rtd_cal_acc_start(rtd_cal_acc_t *a, uint32_t n_target)
{
    memset(a, 0, sizeof *a);
    a->n_target = n_target;
}

bool rtd_cal_acc_add(rtd_cal_acc_t *a, uint16_t code, bool flagged, uint8_t fault_status)
{
    if (a->fault || a->n >= a->n_target) return true;
    if (flagged || fault_status != 0u) {
        a->fault = true;
        a->fault_status = fault_status;
        return true;
    }
    if (a->n == 0u) {
        a->code0 = code;
        a->code_min = a->code_max = code;
    }
    const double d = (double)code - (double)a->code0;
    a->sum += d;
    a->sumsq += d * d;
    if (code < a->code_min) a->code_min = code;
    if (code > a->code_max) a->code_max = code;
    a->n++;
    return a->n >= a->n_target;
}

double rtd_cal_acc_mean(const rtd_cal_acc_t *a)
{
    return a->n ? (double)a->code0 + a->sum / (double)a->n : NAN;
}

double rtd_cal_acc_sigma(const rtd_cal_acc_t *a)
{
    if (a->n == 0u) return NAN;
    const double m = a->sum / (double)a->n;
    const double v = a->sumsq / (double)a->n - m * m;
    return v > 0.0 ? sqrt(v) : 0.0;
}

rtd_cal_run_t rtd_cal_finish(const rtd_cal_acc_t *a, uint8_t channel, const rtd_convert_params_t *base,
                             float r_cal_ohm, float board_temp_c, rtd_cal_record_t *rec, rtd_cal_report_t *rep)
{
    rtd_cal_report_t r;
    memset(&r, 0, sizeof r);
    r.channel = channel;
    r.n = a->n;
    r.gain = base ? base->gain_cal : 1.0f;
    r.code_mean = (float)rtd_cal_acc_mean(a);
    r.code_sigma = (float)rtd_cal_acc_sigma(a);
    r.code_min = a->code_min;
    r.code_max = a->code_max;
    r.fault_status = a->fault_status;
    r.factor_status = RTD_GAIN_CAL_OK;
    if (a->n) {
        /* K per LSB of the calibration code at 250 degC: R(250)/(dR/dT) / code_mean. */
        const double r250 = 1.0 + RTD_CVD_A * 250.0 + RTD_CVD_B * 250.0 * 250.0;
        const double s250 = RTD_CVD_A + 2.0 * RTD_CVD_B * 250.0;
        r.mean_3sigma_lsb = (float)(3.0 * rtd_cal_acc_sigma(a) / sqrt((double)a->n));
        r.resolution_k_250c = (float)((double)r.mean_3sigma_lsb / rtd_cal_acc_mean(a) * (r250 / s250));
    }
    if (a->fault) {
        r.result = RTD_CAL_RUN_FAULT;
    } else if (base == NULL || a->n == 0u || a->n < a->n_target) {
        r.result = RTD_CAL_RUN_ABORTED;
    } else {
        float g = 0.0f;
        r.factor_status = rtd_convert_gain_cal(base, r.code_mean, r_cal_ohm, &g);
        if (r.factor_status != RTD_GAIN_CAL_OK) {
            r.result = RTD_CAL_RUN_BAD_FACTOR;
        } else {
            r.result = RTD_CAL_RUN_OK;
            r.gain = g;
            if (rec) {
                *rec = (rtd_cal_record_t){.version = RTD_CAL_RECORD_VERSION, .channel = channel,
                                          .n = (uint16_t)a->n, .gain = g, .r_cal_ohm = r_cal_ohm,
                                          .code_mean = r.code_mean, .code_sigma = r.code_sigma,
                                          .board_temp_c = board_temp_c};
            }
        }
    }
    if (rep) *rep = r;
    return r.result;
}

rtd_cal_run_t rtd_cal_commit(const rtd_cal_store_t *store, const rtd_cal_record_t *rec,
                             const rtd_convert_params_t *base, float *gain)
{
    if (store == NULL || store->save == NULL || store->load == NULL) return RTD_CAL_RUN_NO_STORE;
    if (rec == NULL) return RTD_CAL_RUN_BAD_ARGS;
    float g = 1.0f;
    if (rtd_cal_validate(rec, rec->channel, base, &g, NULL) != RTD_CAL_CALIBRATED) return RTD_CAL_RUN_BAD_FACTOR;
    uint8_t out[RTD_CAL_RECORD_BYTES], back[RTD_CAL_RECORD_BYTES + 4];
    rtd_cal_encode(rec, out);
    if (!store->save(store->ctx, rec->channel, out, sizeof out)) return RTD_CAL_RUN_STORE_FAILED;
    size_t len = 0;
    float g_back = 1.0f;
    if (store->load(store->ctx, rec->channel, back, sizeof back, &len) != RTD_CAL_LOAD_OK || len != sizeof out ||
        memcmp(out, back, sizeof out) != 0 ||
        rtd_cal_load(store, rec->channel, base, &g_back, NULL, NULL) != RTD_CAL_CALIBRATED || g_back != g)
        return RTD_CAL_RUN_VERIFY_FAILED;
    if (gain) *gain = g_back;
    return RTD_CAL_RUN_OK;
}

const char *rtd_cal_state_name(rtd_cal_state_t s)
{
    switch (s) {
    case RTD_CAL_UNCALIBRATED: return "uncalibrated";
    case RTD_CAL_CALIBRATED: return "calibrated";
    case RTD_CAL_REJECTED: return "cal rejected";
    case RTD_CAL_STORE_ERROR: return "cal store error";
    default: return "?";
    }
}

const char *rtd_cal_reject_name(rtd_cal_reject_t r)
{
    static const char *const n[] = {"none", "length", "crc", "version", "channel", "fields", "factor", "mismatch"};
    return (unsigned)r < sizeof n / sizeof n[0] ? n[r] : "?";
}

const char *rtd_cal_run_name(rtd_cal_run_t r)
{
    static const char *const n[] = {"ok", "running", "refused: power stage not provably off", "refused: busy",
                                    "refused: not converting", "bad arguments", "no store",
                                    "fault bit during sampling", "aborted", "factor rejected",
                                    "store failed", "read-back verify failed"};
    return (unsigned)r < sizeof n / sizeof n[0] ? n[r] : "?";
}

/* ---- console ---- */
static const char *skip_ws(const char *s)
{
    while (*s && isspace((unsigned char)*s)) s++;
    return s;
}

/* Next whitespace-delimited token into tok (truncated to cap-1); returns the rest. */
static const char *token(const char *s, char *tok, size_t cap)
{
    size_t n = 0;
    s = skip_ws(s);
    while (*s && !isspace((unsigned char)*s)) {
        if (n + 1 < cap) tok[n++] = *s;
        s++;
    }
    tok[n] = '\0';
    return s;
}

rtd_cal_cmd_kind_t rtd_cal_parse(const char *line, rtd_cal_cmd_t *out)
{
    char t0[16], t1[16], t2[24], t3[16], t4[8];
    rtd_cal_cmd_t c = {.kind = RTD_CAL_CMD_NONE, .channel = RTD_CAL_CH_PAN, .r_cal_ohm = NAN,
                       .n = RTD_CAL_N_DEFAULT, .board_temp_c = NAN};
    if (line == NULL) return RTD_CAL_CMD_NONE;
    const char *s = token(line, t0, sizeof t0);
    if (strcmp(t0, "rtdcal") != 0) {
        if (out) *out = c;
        return RTD_CAL_CMD_NONE;
    }
    c.kind = RTD_CAL_CMD_INVALID;
    s = token(s, t1, sizeof t1);
    s = token(s, t2, sizeof t2);
    s = token(s, t3, sizeof t3);
    s = token(s, t4, sizeof t4);
    if (strcmp(t1, "pan") == 0) c.channel = RTD_CAL_CH_PAN;
    else if (strcmp(t1, "food") == 0) c.channel = RTD_CAL_CH_FOOD;
    else goto done;
    if (t4[0] != '\0') goto done;
    if (strcmp(t2, "clear") == 0 || strcmp(t2, "show") == 0) {
        if (t3[0] == '\0') c.kind = t2[0] == 'c' ? RTD_CAL_CMD_CLEAR : RTD_CAL_CMD_SHOW;
        goto done;
    }
    char *end = NULL;
    double r = strtod(t2, &end);
    if (t2[0] == '\0' || *end != '\0' || !isfinite(r) || !(r > 0.0)) goto done;
    c.r_cal_ohm = (float)r;
    if (t3[0] != '\0') {
        unsigned long n = strtoul(t3, &end, 10);
        if (*end != '\0' || t3[0] == '-' || n < RTD_CAL_N_MIN || n > RTD_CAL_N_MAX) goto done;
        c.n = (uint32_t)n;
    }
    c.kind = RTD_CAL_CMD_START;
done:
    if (out) *out = c;
    return c.kind;
}
