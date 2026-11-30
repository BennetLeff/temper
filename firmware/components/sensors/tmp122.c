/* TMP122 fascia temperature: word decoding (SBOS272B Tables IV, V) and the 1 Hz fail-closed service.
 * See tmp122.h; tests: firmware/test/test_tmp122.c. */
#include "tmp122.h"

#include <math.h>

const char *tmp122_status_name(tmp122_status_t st)
{
    switch (st) {
    case TMP122_OK: return "ok";
    case TMP122_ERR_STUCK_LOW: return "stuck-low";
    case TMP122_ERR_STUCK_HIGH: return "stuck-high";
    case TMP122_ERR_MARKER: return "no-D2";
    case TMP122_ERR_RANGE: return "range";
    case TMP122_ERR_BUS: return "bus";
    default: return "?";
    }
}

tmp122_status_t tmp122_decode(uint16_t word, float *temp_c)
{
    *temp_c = NAN;
    if (word == 0x0000u) return TMP122_ERR_STUCK_LOW;
    if ((word & TMP122_MARKER_BIT) == 0u) return TMP122_ERR_MARKER;
    if ((word & (TMP122_TEMP_MASK | TMP122_MARKER_BIT)) == (TMP122_TEMP_MASK | TMP122_MARKER_BIT))
        return TMP122_ERR_STUCK_HIGH;
    int16_t code = (int16_t)(word & TMP122_TEMP_MASK); /* T12..T0 in D15..D3: arithmetic, sign kept */
    float t = (float)(code / 8) * TMP122_LSB_C;
    if (t < TMP122_MIN_VALID_C || t > TMP122_MAX_VALID_C) return TMP122_ERR_RANGE;
    *temp_c = t;
    return TMP122_OK;
}

void tmp122_svc_init(tmp122_svc_t *s, uint32_t now_ms)
{
    s->have = false;
    s->temp_c = NAN;
    s->last_good_ms = now_ms;
    s->since_ms = now_ms;
    s->last = TMP122_ERR_BUS;
    s->n_ok = 0;
    s->n_fail = 0;
}

void tmp122_svc_update(tmp122_svc_t *s, uint32_t now_ms, bool xfer_ok, uint16_t word)
{
    /* Before the first conversion completes the register reads 0 C: nothing to judge yet. */
    if ((uint32_t)(now_ms - s->since_ms) < TMP122_CONV_MAX_MS) return;
    float t = NAN;
    tmp122_status_t st = xfer_ok ? tmp122_decode(word, &t) : TMP122_ERR_BUS;
    s->last = st;
    if (st != TMP122_OK) {
        s->n_fail++;
        return;
    }
    s->n_ok++;
    s->have = true;
    s->temp_c = t;
    s->last_good_ms = now_ms;
}

bool tmp122_svc_get(const tmp122_svc_t *s, uint32_t now_ms, float *temp_c)
{
    if (!s->have || (uint32_t)(now_ms - s->last_good_ms) >= TMP122_STALE_MS) {
        *temp_c = NAN;
        return false;
    }
    *temp_c = s->temp_c;
    return true;
}

float tmp122_svc_derate_temp_c(const tmp122_svc_t *s, uint32_t now_ms)
{
    float t;
    return tmp122_svc_get(s, now_ms, &t) ? t : TMP122_FAILSAFE_HOT_C;
}
