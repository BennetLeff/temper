/* TMP122 fascia temperature (UI board U10): word decoding and the 1 Hz fail-closed service.
 * Oracle: SBOS272B Table V (temperature data format; its last two bits are high impedance and shown
 * as 11). Assertions are the oracle (built with -UNDEBUG). */
#include "tmp122.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

#define NEAR(a, b, tol) (fabs((double)(a) - (double)(b)) <= (tol))

static void test_table_v_words_decode_to_their_temperatures(void)
{
    static const struct { uint16_t w; double c; } ROWS[] = {
        {0x4B07, 150.0}, {0x3E87, 125.0}, {0x0C87, 25.0}, {0x000F, 0.0625},
        {0x0007, 0.0},   {0xF387, -25.0}, {0xE487, -55.0}};
    for (unsigned i = 0; i < sizeof ROWS / sizeof ROWS[0]; i++) {
        float t = 0.0f;
        tmp122_status_t st = tmp122_decode(ROWS[i].w, &t);
        printf("  0x%04X -> %s %.4f C (table %.4f)\n", ROWS[i].w, tmp122_status_name(st), t, ROWS[i].c);
        assert(st == TMP122_OK);
        assert(NEAR(t, ROWS[i].c, 1e-6));
    }
}

static void test_high_impedance_bits_are_ignored(void)
{
    float a = 0, b = 0, c = 0;
    assert(tmp122_decode(0x0C84, &a) == TMP122_OK); /* D1, D0 read low */
    assert(tmp122_decode(0x0C85, &b) == TMP122_OK);
    assert(tmp122_decode(0x0C87, &c) == TMP122_OK);
    assert(a == 25.0f && b == 25.0f && c == 25.0f);
}

static void test_lsb_is_one_sixteenth_degree_and_sign_extends(void)
{
    float t = 0;
    assert(tmp122_decode((uint16_t)((1u << 3) | 0x4u), &t) == TMP122_OK && t == 0.0625f);
    assert(tmp122_decode((uint16_t)((0x1FFEu << 3) | 0x4u), &t) == TMP122_OK && t == -0.125f);
    /* 80.5 C: 1288 LSB */
    assert(tmp122_decode((uint16_t)((1288u << 3) | 0x7u), &t) == TMP122_OK && t == 80.5f);
}

static void test_stuck_bus_patterns_are_rejected(void)
{
    float t = 0;
    assert(tmp122_decode(0x0000, &t) == TMP122_ERR_STUCK_LOW && isnan(t));
    /* MISO held high reads 0xFFFF (Table V would call it -0.0625 C): rejected as a stuck bus. */
    assert(tmp122_decode(0xFFFF, &t) == TMP122_ERR_STUCK_HIGH && isnan(t));
    assert(tmp122_decode(0xFFFC, &t) == TMP122_ERR_STUCK_HIGH);
}

static void test_missing_d2_marker_is_rejected(void)
{
    float t = 0;
    assert(tmp122_decode(0x0C83, &t) == TMP122_ERR_MARKER && isnan(t)); /* 25 C with D2 = 0 */
    assert(tmp122_decode(0x0008, &t) == TMP122_ERR_MARKER);
}

static void test_out_of_operating_range_is_rejected(void)
{
    float t = 0;
    assert(tmp122_decode(0x4B0F, &t) == TMP122_ERR_RANGE && isnan(t)); /* 150.0625 */
    assert(tmp122_decode((uint16_t)(((uint16_t)(-881 * 8)) | 0x7u), &t) == TMP122_ERR_RANGE); /* -55.0625 */
    assert(tmp122_decode(0x7FFF, &t) == TMP122_ERR_RANGE);
}

static void test_service_discards_reads_before_the_first_conversion(void)
{
    tmp122_svc_t s;
    float t = 1.0f;
    tmp122_svc_init(&s, 1000u);
    tmp122_svc_update(&s, 1000u + TMP122_CONV_MAX_MS - 1u, true, 0x0007); /* 0 C power-up value */
    assert(!tmp122_svc_get(&s, 1000u + TMP122_CONV_MAX_MS, &t) && isnan(t));
    assert(s.n_ok == 0u && s.n_fail == 0u);
    tmp122_svc_update(&s, 1000u + TMP122_CONV_MAX_MS, true, 0x0C87);
    assert(tmp122_svc_get(&s, 1000u + TMP122_CONV_MAX_MS, &t) && t == 25.0f);
}

static void test_service_reports_latest_and_goes_stale(void)
{
    tmp122_svc_t s;
    float t = 0;
    tmp122_svc_init(&s, 0u);
    tmp122_svc_update(&s, 1000u, true, 0x0C87);
    assert(tmp122_svc_get(&s, 1000u, &t) && t == 25.0f);
    tmp122_svc_update(&s, 2000u, true, 0x3E87); /* 125 */
    assert(tmp122_svc_get(&s, 2000u, &t) && t == 125.0f);
    /* Failed polls keep the last reading until it is TMP122_STALE_MS old. */
    tmp122_svc_update(&s, 3000u, false, 0x0000);
    assert(s.last == TMP122_ERR_BUS);
    assert(tmp122_svc_get(&s, 2000u + TMP122_STALE_MS - 1u, &t) && t == 125.0f);
    assert(!tmp122_svc_get(&s, 2000u + TMP122_STALE_MS, &t) && isnan(t));
}

static void test_bad_words_never_replace_the_reading(void)
{
    tmp122_svc_t s;
    float t = 0;
    tmp122_svc_init(&s, 0u);
    tmp122_svc_update(&s, 1000u, true, 0x0C87);
    tmp122_svc_update(&s, 2000u, true, 0xFFFF);
    assert(s.last == TMP122_ERR_STUCK_HIGH && s.n_fail == 1u);
    assert(tmp122_svc_get(&s, 2000u, &t) && t == 25.0f);
    tmp122_svc_update(&s, 3000u, true, 0x0000);
    assert(s.last == TMP122_ERR_STUCK_LOW && s.n_fail == 2u);
    assert(tmp122_svc_get(&s, 3000u, &t) && t == 25.0f);
}

static void test_derate_value_fails_closed_hot(void)
{
    tmp122_svc_t s;
    tmp122_svc_init(&s, 0u);
    assert(tmp122_svc_derate_temp_c(&s, 0u) == TMP122_FAILSAFE_HOT_C); /* never read */
    tmp122_svc_update(&s, 1000u, true, 0x0C87);
    assert(tmp122_svc_derate_temp_c(&s, 1000u) == 25.0f);
    assert(tmp122_svc_derate_temp_c(&s, 1000u + TMP122_STALE_MS) == TMP122_FAILSAFE_HOT_C);
    /* A re-acquire (UI board power cycle) drops the old reading at once. */
    tmp122_svc_update(&s, 2000u, true, 0x0C87);
    tmp122_svc_init(&s, 2100u);
    assert(tmp122_svc_derate_temp_c(&s, 2100u) == TMP122_FAILSAFE_HOT_C);
}

/* A failed sensor may stay connected while the UI continues to answer.
 * Freshness must survive both a nearby wrap and whole cycles without data. */
static void test_service_long_outage(void)
{
    const uint64_t cycle = UINT64_C(1) << 32;
    const uint64_t first = cycle - 800u;
    tmp122_svc_t s;
    float t;
    tmp122_svc_init(&s, first - 1000u);
    tmp122_svc_update(&s, first, true, 0x0C87);
    assert(tmp122_svc_get(&s, first + TMP122_STALE_MS - 1u, &t) && t == 25.0f);
    assert(!tmp122_svc_get(&s, first + TMP122_STALE_MS, &t) && isnan(t));
    for (unsigned cycles = 1; cycles <= 2; ++cycles) {
        const uint64_t later = first + cycles * cycle;
        /* Even without intervening polls the old value must stay expired. */
        assert(!tmp122_svc_get(&s, later, &t) && isnan(t));
        tmp122_svc_update(&s, later + 704u, false, 0u);
        assert(!tmp122_svc_get(&s, later + 704u, &t) && isnan(t));
        assert(tmp122_svc_derate_temp_c(&s, later + 704u) == TMP122_FAILSAFE_HOT_C);
    }
    const uint64_t restart = first + 3u * cycle;
    tmp122_svc_init(&s, restart);
    tmp122_svc_update(&s, restart + TMP122_CONV_MAX_MS - 1u, true, 0x0007);
    assert(!tmp122_svc_get(&s, restart + TMP122_CONV_MAX_MS, &t));
    tmp122_svc_update(&s, restart + TMP122_CONV_MAX_MS, true, 0x3E87);
    assert(tmp122_svc_get(&s, restart + TMP122_CONV_MAX_MS, &t) && t == 125.0f);
}

int main(void)
{
    test_service_long_outage();
    test_table_v_words_decode_to_their_temperatures();
    test_high_impedance_bits_are_ignored();
    test_lsb_is_one_sixteenth_degree_and_sign_extends();
    test_stuck_bus_patterns_are_rejected();
    test_missing_d2_marker_is_rejected();
    test_out_of_operating_range_is_rejected();
    test_service_discards_reads_before_the_first_conversion();
    test_service_reports_latest_and_goes_stale();
    test_bad_words_never_replace_the_reading();
    test_derate_value_fails_closed_hot();
    printf("tmp122: all tests passed\n");
    return 0;
}
