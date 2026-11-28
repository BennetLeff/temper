/* CR-2 RTD gain calibration, pure part (components/sensors/rtd_cal.c): the 28-byte record, its CRC and
 * validation (the load states the service exposes), the sampling accumulator, finish / commit ordering
 * against a fake store, and the bench console parser. Assertions are the oracle (built with -UNDEBUG).
 * The service wiring (gate, live apply, end to end) is in test_max31865.c. */
#include "rtd_cal.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static unsigned tests;
#define TEST(fn) do { fn(); tests++; printf("PASS %s\n", #fn); } while (0)

/* ------------------------------------------------------------------ fake store */
typedef struct {
    uint8_t blob[RTD_CAL_CHANNELS][64];
    size_t len[RTD_CAL_CHANNELS];
    bool present[RTD_CAL_CHANNELS];
    int fail_load, fail_save, fail_erase; /* next N calls fail */
    bool corrupt_saves;                   /* flip a bit in what is stored */
    unsigned loads, saves, erases;
} fake_store_t;
static fake_store_t FS;

static rtd_cal_load_t fs_load(void *c, uint8_t ch, uint8_t *buf, size_t cap, size_t *len)
{
    (void)c;
    FS.loads++;
    *len = 0;
    if (FS.fail_load) { FS.fail_load--; return RTD_CAL_LOAD_ERROR; }
    if (ch >= RTD_CAL_CHANNELS || !FS.present[ch]) return RTD_CAL_LOAD_NOT_FOUND;
    if (FS.len[ch] > cap) return RTD_CAL_LOAD_OK; /* as the NVS binding: too long reads as length 0 */
    memcpy(buf, FS.blob[ch], FS.len[ch]);
    *len = FS.len[ch];
    return RTD_CAL_LOAD_OK;
}
static bool fs_save(void *c, uint8_t ch, const uint8_t *buf, size_t len)
{
    (void)c;
    FS.saves++;
    if (FS.fail_save) { FS.fail_save--; return false; }
    assert(ch < RTD_CAL_CHANNELS && len <= sizeof FS.blob[0]);
    memcpy(FS.blob[ch], buf, len);
    if (FS.corrupt_saves) FS.blob[ch][5] ^= 0x01u;
    FS.len[ch] = len;
    FS.present[ch] = true;
    return true;
}
static bool fs_erase(void *c, uint8_t ch)
{
    (void)c;
    FS.erases++;
    if (FS.fail_erase) { FS.fail_erase--; return false; }
    FS.present[ch] = false;
    return true;
}
static const rtd_cal_store_t STORE = {.load = fs_load, .save = fs_save, .erase = fs_erase, .ctx = NULL};

static rtd_convert_params_t pan_params(void)
{
    rtd_convert_params_t p;
    rtd_convert_default_params(&p);
    p.loading_correction = true; /* as rtd_service */
    return p;
}

/* A consistent record for the simulated board (R39 +0.1 %, +253 mOhm in the reference). */
static double cvd_r(double t) { return 100.0 * (1.0 + RTD_CVD_A * t + RTD_CVD_B * t * t); }
#define BOARD_RREF_OHM (430.0 * 1.001 + 0.253)
static float board_code_exact(const rtd_convert_params_t *p, double r_true)
{
    double r_meas = (r_true + (double)p->loading_k0_ohm) / (1.0 - (double)p->loading_k1);
    return (float)(r_meas / BOARD_RREF_OHM * 32768.0);
}
static rtd_cal_record_t good_record(void)
{
    rtd_convert_params_t p = pan_params();
    rtd_cal_record_t r = {.version = RTD_CAL_RECORD_VERSION, .channel = RTD_CAL_CH_PAN, .n = 240,
                          .r_cal_ohm = (float)cvd_r(200.0), .code_sigma = 1.1f, .board_temp_c = 24.5f};
    r.code_mean = board_code_exact(&p, r.r_cal_ohm);
    assert(rtd_convert_gain_cal(&p, r.code_mean, r.r_cal_ohm, &r.gain) == RTD_GAIN_CAL_OK);
    return r;
}
static void store_record(uint8_t ch, const rtd_cal_record_t *r)
{
    rtd_cal_encode(r, FS.blob[ch]);
    FS.len[ch] = RTD_CAL_RECORD_BYTES;
    FS.present[ch] = true;
}

/* ------------------------------------------------------------------ record */
static void test_record_layout_and_crc(void)
{
    assert(rtd_cal_crc32((const uint8_t *)"123456789", 9) == 0xCBF43926u); /* IEEE 802.3 check value */
    rtd_cal_record_t r = good_record(), d;
    uint8_t b[RTD_CAL_RECORD_BYTES];
    rtd_cal_encode(&r, b);
    assert(b[0] == RTD_CAL_RECORD_VERSION && b[1] == RTD_CAL_CH_PAN && b[2] == 240 && b[3] == 0);
    float g;
    memcpy(&g, b + 4, 4); /* little-endian host: the bytes are the float */
    assert(g == r.gain);
    assert(rtd_cal_decode(b, sizeof b, &d) == RTD_CAL_REJECT_NONE);
    assert(memcmp(&d, &r, sizeof r) == 0); /* no padding in the struct: u8 u8 u16 then floats */
    /* Every single-bit flip, in the data or in the CRC bytes, is caught. */
    for (unsigned bit = 0; bit < 8u * RTD_CAL_RECORD_BYTES; bit++) {
        uint8_t c[RTD_CAL_RECORD_BYTES];
        memcpy(c, b, sizeof c);
        c[bit / 8] ^= (uint8_t)(1u << (bit % 8));
        assert(rtd_cal_decode(c, sizeof c, &d) == RTD_CAL_REJECT_CRC);
    }
    assert(rtd_cal_decode(b, sizeof b - 1, &d) == RTD_CAL_REJECT_LENGTH);
    assert(rtd_cal_decode(b, sizeof b + 1, &d) == RTD_CAL_REJECT_LENGTH);
    assert(rtd_cal_decode(NULL, sizeof b, &d) == RTD_CAL_REJECT_LENGTH);
}

/* ------------------------------------------------------------------ load states */
static void test_load_valid_record_is_applied(void)
{
    memset(&FS, 0, sizeof FS);
    rtd_convert_params_t p = pan_params();
    rtd_cal_record_t r = good_record(), out;
    store_record(RTD_CAL_CH_PAN, &r);
    float g = 0.0f;
    rtd_cal_reject_t why = RTD_CAL_REJECT_CRC;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, &out, &why) == RTD_CAL_CALIBRATED);
    assert(g == r.gain && why == RTD_CAL_REJECT_NONE && out.n == 240);
    assert(fabs((double)g - BOARD_RREF_OHM / 430.0) < 2e-6);
    /* board_temp_c NaN (not recorded) is fine. */
    r.board_temp_c = NAN;
    store_record(RTD_CAL_CH_PAN, &r);
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, NULL) == RTD_CAL_CALIBRATED);
}

static void test_load_missing_is_uncalibrated(void)
{
    memset(&FS, 0, sizeof FS);
    rtd_convert_params_t p = pan_params();
    float g = 0.0f;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, NULL) == RTD_CAL_UNCALIBRATED && g == 1.0f);
}

static void expect_rejected(const rtd_cal_record_t *r, rtd_cal_reject_t reason)
{
    rtd_convert_params_t p = pan_params();
    store_record(RTD_CAL_CH_PAN, r);
    float g = 0.0f;
    rtd_cal_reject_t why = RTD_CAL_REJECT_NONE;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, &why) == RTD_CAL_REJECTED);
    assert(g == 1.0f && why == reason);
}

static void test_load_bad_records_are_rejected_at_unity_gain(void)
{
    memset(&FS, 0, sizeof FS);
    rtd_convert_params_t p = pan_params();
    rtd_cal_record_t r;
    float g = 0.0f;
    rtd_cal_reject_t why;
    /* Bad CRC. */
    r = good_record();
    store_record(RTD_CAL_CH_PAN, &r);
    FS.blob[RTD_CAL_CH_PAN][7] ^= 0x10u;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, &why) == RTD_CAL_REJECTED);
    assert(g == 1.0f && why == RTD_CAL_REJECT_CRC);
    /* Wrong length (a truncated or an over-long blob). */
    store_record(RTD_CAL_CH_PAN, &r);
    FS.len[RTD_CAL_CH_PAN] = RTD_CAL_RECORD_BYTES - 4;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, &why) == RTD_CAL_REJECTED && why == RTD_CAL_REJECT_LENGTH);
    FS.len[RTD_CAL_CH_PAN] = 60;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, &why) == RTD_CAL_REJECTED && why == RTD_CAL_REJECT_LENGTH);
    /* Valid CRC, bad content. */
    r = good_record(); r.version = 2;              expect_rejected(&r, RTD_CAL_REJECT_VERSION);
    r = good_record(); r.version = 0;              expect_rejected(&r, RTD_CAL_REJECT_VERSION);
    r = good_record(); r.channel = RTD_CAL_CH_FOOD; expect_rejected(&r, RTD_CAL_REJECT_CHANNEL);
    r = good_record(); r.gain = NAN;               expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    r = good_record(); r.gain = INFINITY;          expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    r = good_record(); r.code_mean = NAN;          expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    r = good_record(); r.r_cal_ohm = NAN;          expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    r = good_record(); r.code_sigma = -1.0f;       expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    r = good_record(); r.board_temp_c = INFINITY;  expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    r = good_record(); r.n = 0;                    expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    r = good_record(); r.n = RTD_CAL_N_MAX + 1u;   expect_rejected(&r, RTD_CAL_REJECT_FIELDS);
    /* Gain out of bound: a self-consistent record whose factor is 0.6 % (r_cal wrong for the code). */
    r = good_record();
    r.r_cal_ohm *= 1.006f;
    r.gain *= 1.006f;
    expect_rejected(&r, RTD_CAL_REJECT_FACTOR);
    r = good_record(); r.code_mean = 32767.0f; expect_rejected(&r, RTD_CAL_REJECT_FACTOR); /* rail code */
    /* Stored gain not the one its own data gives (in bound, but not this record's). */
    r = good_record(); r.gain *= 1.001f; expect_rejected(&r, RTD_CAL_REJECT_MISMATCH);
    r = good_record(); r.gain = 1.0f;    expect_rejected(&r, RTD_CAL_REJECT_MISMATCH);
    /* A loading-correction change since the calibration also mismatches (the factor folds it in). */
    r = good_record();
    store_record(RTD_CAL_CH_PAN, &r);
    rtd_convert_params_t q = pan_params();
    q.loading_correction = false;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &q, &g, NULL, &why) == RTD_CAL_REJECTED && g == 1.0f);
}

static void test_load_store_error_is_unity_gain_with_its_own_state(void)
{
    memset(&FS, 0, sizeof FS);
    rtd_convert_params_t p = pan_params();
    rtd_cal_record_t r = good_record();
    store_record(RTD_CAL_CH_PAN, &r);
    FS.fail_load = 1;
    float g = 0.0f;
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, NULL) == RTD_CAL_STORE_ERROR && g == 1.0f);
    assert(rtd_cal_load(NULL, RTD_CAL_CH_PAN, &p, &g, NULL, NULL) == RTD_CAL_STORE_ERROR && g == 1.0f);
    /* The next read works: the record was never lost. */
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, NULL) == RTD_CAL_CALIBRATED && g == r.gain);
}

/* ------------------------------------------------------------------ accumulator */
static void test_accumulator_mean_sigma_and_fault(void)
{
    rtd_cal_acc_t a;
    rtd_cal_acc_start(&a, 4);
    assert(!rtd_cal_acc_add(&a, 13379, false, 0));
    assert(!rtd_cal_acc_add(&a, 13381, false, 0));
    assert(!rtd_cal_acc_add(&a, 13379, false, 0));
    assert(rtd_cal_acc_add(&a, 13381, false, 0));
    assert(a.n == 4 && rtd_cal_acc_mean(&a) == 13380.0 && fabs(rtd_cal_acc_sigma(&a) - 1.0) < 1e-12);
    assert(a.code_min == 13379 && a.code_max == 13381);
    assert(rtd_cal_acc_add(&a, 0, false, 0) && a.n == 4); /* complete: further codes ignored */
    /* A fault bit ends the run at once, whatever the count. */
    rtd_cal_acc_start(&a, 240);
    assert(!rtd_cal_acc_add(&a, 13380, false, 0));
    assert(rtd_cal_acc_add(&a, 13380, true, 0x80u) && a.fault && a.fault_status == 0x80u);
    rtd_cal_acc_start(&a, 240);
    assert(rtd_cal_acc_add(&a, 13380, false, 0x04u) && a.fault); /* a 07h bit alone counts too */
    /* Sums relative to the first code: no cancellation at 4096 codes near full scale. */
    rtd_cal_acc_start(&a, 4096);
    for (unsigned i = 0; i < 4096; i++) (void)rtd_cal_acc_add(&a, (uint16_t)(29000u + (i & 1u)), false, 0);
    assert(fabs(rtd_cal_acc_mean(&a) - 29000.5) < 1e-9 && fabs(rtd_cal_acc_sigma(&a) - 0.5) < 1e-9);
}

/* ------------------------------------------------------------------ finish / commit */
static void test_finish_outcomes(void)
{
    rtd_convert_params_t p = pan_params();
    const float r_cal = (float)cvd_r(200.0);
    rtd_cal_acc_t a;
    rtd_cal_record_t rec = {0};
    rtd_cal_report_t rep;
    /* Fault. */
    rtd_cal_acc_start(&a, 8);
    (void)rtd_cal_acc_add(&a, 13380, true, 0x80u);
    assert(rtd_cal_finish(&a, RTD_CAL_CH_PAN, &p, r_cal, NAN, &rec, &rep) == RTD_CAL_RUN_FAULT);
    assert(rep.fault_status == 0x80u && rec.version == 0); /* no record */
    /* Incomplete. */
    rtd_cal_acc_start(&a, 8);
    (void)rtd_cal_acc_add(&a, 13380, false, 0);
    assert(rtd_cal_finish(&a, RTD_CAL_CH_PAN, &p, r_cal, NAN, &rec, &rep) == RTD_CAL_RUN_ABORTED && rec.version == 0);
    /* Out of bound: the resistor named is 1 % off what the code says. */
    rtd_cal_acc_start(&a, 2);
    const uint16_t c = (uint16_t)lroundf(board_code_exact(&p, r_cal));
    (void)rtd_cal_acc_add(&a, c, false, 0);
    (void)rtd_cal_acc_add(&a, c, false, 0);
    assert(rtd_cal_finish(&a, RTD_CAL_CH_PAN, &p, r_cal * 1.01f, NAN, &rec, &rep) == RTD_CAL_RUN_BAD_FACTOR);
    assert(rep.factor_status == RTD_GAIN_CAL_OUT_OF_BOUND && rec.version == 0);
    /* Good. */
    assert(rtd_cal_finish(&a, RTD_CAL_CH_PAN, &p, r_cal, 23.0f, &rec, &rep) == RTD_CAL_RUN_OK);
    assert(rec.version == RTD_CAL_RECORD_VERSION && rec.n == 2 && rec.gain == rep.gain && rec.board_temp_c == 23.0f);
    assert(rep.code_sigma == 0.0f && rep.mean_3sigma_lsb == 0.0f);
}

static void test_commit_validates_before_writing_and_verifies_after(void)
{
    rtd_convert_params_t p = pan_params();
    rtd_cal_record_t r = good_record();
    float g = 0.75f;
    /* An invalid record is never written. */
    memset(&FS, 0, sizeof FS);
    rtd_cal_record_t bad = r;
    bad.gain *= 1.006f;
    bad.r_cal_ohm *= 1.006f;
    assert(rtd_cal_commit(&STORE, &bad, &p, &g) == RTD_CAL_RUN_BAD_FACTOR && FS.saves == 0 && g == 0.75f);
    bad = r;
    bad.gain = NAN;
    assert(rtd_cal_commit(&STORE, &bad, &p, &g) == RTD_CAL_RUN_BAD_FACTOR && FS.saves == 0);
    /* A failed save keeps the factor. */
    FS.fail_save = 1;
    assert(rtd_cal_commit(&STORE, &r, &p, &g) == RTD_CAL_RUN_STORE_FAILED && g == 0.75f);
    /* A store that does not hold what was written: verify fails. */
    FS.corrupt_saves = true;
    assert(rtd_cal_commit(&STORE, &r, &p, &g) == RTD_CAL_RUN_VERIFY_FAILED && g == 0.75f);
    FS.corrupt_saves = false;
    /* A read-back that fails. */
    FS.fail_load = 1;
    assert(rtd_cal_commit(&STORE, &r, &p, &g) == RTD_CAL_RUN_VERIFY_FAILED && g == 0.75f);
    /* Good. */
    assert(rtd_cal_commit(&STORE, &r, &p, &g) == RTD_CAL_RUN_OK && g == r.gain);
    assert(rtd_cal_load(&STORE, RTD_CAL_CH_PAN, &p, &g, NULL, NULL) == RTD_CAL_CALIBRATED);
    assert(rtd_cal_commit(NULL, &r, &p, &g) == RTD_CAL_RUN_NO_STORE);
}

/* ------------------------------------------------------------------ console */
static void test_console_parser(void)
{
    rtd_cal_cmd_t c;
    assert(rtd_cal_parse("rtdcal pan 175.856", &c) == RTD_CAL_CMD_START);
    assert(c.channel == RTD_CAL_CH_PAN && fabsf(c.r_cal_ohm - 175.856f) < 1e-4f && c.n == RTD_CAL_N_DEFAULT);
    assert(isnan(c.board_temp_c));
    assert(rtd_cal_parse("  rtdcal   pan  175.86   1000 ", &c) == RTD_CAL_CMD_START && c.n == 1000);
    assert(rtd_cal_parse("rtdcal food 1758.6", &c) == RTD_CAL_CMD_START && c.channel == RTD_CAL_CH_FOOD);
    assert(rtd_cal_parse("rtdcal pan clear", &c) == RTD_CAL_CMD_CLEAR);
    assert(rtd_cal_parse("rtdcal pan show", &c) == RTD_CAL_CMD_SHOW);
    assert(rtd_cal_parse("hello", &c) == RTD_CAL_CMD_NONE);
    assert(rtd_cal_parse("", &c) == RTD_CAL_CMD_NONE);
    assert(rtd_cal_parse(NULL, &c) == RTD_CAL_CMD_NONE);
    const char *bad[] = {"rtdcal", "rtdcal pan", "rtdcal rim 175", "rtdcal pan abc", "rtdcal pan 175x",
                         "rtdcal pan -175", "rtdcal pan 0", "rtdcal pan nan", "rtdcal pan inf",
                         "rtdcal pan 175 0", "rtdcal pan 175 4097", "rtdcal pan 175 -5", "rtdcal pan 175 12x",
                         "rtdcal pan clear now", "rtdcal pan 175 240 extra"};
    for (unsigned i = 0; i < sizeof bad / sizeof bad[0]; i++) assert(rtd_cal_parse(bad[i], &c) == RTD_CAL_CMD_INVALID);
    assert(rtd_cal_parse("rtdcal pan 175 4096", &c) == RTD_CAL_CMD_START && c.n == RTD_CAL_N_MAX);
    assert(rtd_cal_parse("rtdcal pan 175 1", &c) == RTD_CAL_CMD_START && c.n == 1);
}

int main(void)
{
    TEST(test_record_layout_and_crc);
    TEST(test_load_valid_record_is_applied);
    TEST(test_load_missing_is_uncalibrated);
    TEST(test_load_bad_records_are_rejected_at_unity_gain);
    TEST(test_load_store_error_is_unity_gain_with_its_own_state);
    TEST(test_accumulator_mean_sigma_and_fault);
    TEST(test_finish_outcomes);
    TEST(test_commit_validates_before_writing_and_verifies_after);
    TEST(test_console_parser);
    printf("rtd_cal: %u tests passed\n", tests);
    return 0;
}
