#include "board_watch.h"
#include "controller_pins.h"
#include <math.h>
#include <string.h>

/* U15 reads each bead as a share of its own supply, so these channels use codes for millivolts. */
#define CODES 4096.0f
#define BEAD_COMMON .r25_ohm = 100000.0f, .adc_gain = 1.0f, .v_ref_mv = CODES, .t_open_c = -60.0f, .t_short_c = 200.0f
/* The air bead is taken to be a 104GT-2, as the coil's (J2). */
static const ntc_channel_t AIR = {BEAD_COMMON, .r_pullup_ohm = 10000.0f, .beta_k = 4267.0f, .table = &NTC_TABLE_SEMITEC_104GT2,
                                  .v_meas_max_mv = 0.985f * CODES};
static const ntc_channel_t COIL = {BEAD_COMMON, .r_pullup_ohm = 16500.0f, .beta_k = 4267.0f, .table = &NTC_TABLE_SEMITEC_104GT2,
                                   .v_meas_max_mv = 0.967f * CODES};
static const ntc_channel_t SINK = {BEAD_COMMON, .r_pullup_ohm = 30000.0f, .beta_k = 4190.0f, .curve = &NTC_CURVE_VISHAY_MAT_D_4190,
                                   .v_meas_max_mv = 0.967f * CODES};

static ntc_status_t read(const ntc_channel_t *ch, bool fresh, uint16_t code, float *t)
{
    ntc_status_t st = fresh ? ntc_channel_temp_c(ch, (float)code, t) : NTC_BAD_ARG;
    if (st != NTC_OK) *t = NAN;
    return st;
}

board_bead_t board_bead_read(bool coil, bool fresh, uint16_t code)
{
    board_bead_t b = {0};
    b.state = read(coil ? &COIL : &SINK, fresh, code, &b.temp_c);
    return b;
}

float board_rim_read(float mean)
{
    static const ntc_channel_t RIM = {.r25_ohm = 100000.0f, .adc_gain = 1.0f, .v_ref_mv = CODES, .t_open_c = -60.0f, .t_short_c = 400.0f,
                                      .r_pullup_ohm = 1000.0f, .beta_k = 4267.0f, .table = &NTC_TABLE_SEMITEC_104GT2, .v_meas_max_mv = RIM_MISSING_CODE};
    float t;
    if (!isfinite(mean)) return NAN;
    const ntc_status_t st = ntc_channel_temp_c(&RIM, mean, &t);
    return st == NTC_OK ? t : st == NTC_SHORT ? 400.0f : NAN; /* a short counts as hot */
}

static bool held(float *s, bool on, float dt, float limit)
{
    *s = on ? fminf(*s + dt, limit) : 0.0f;
    return *s >= limit - 0.5f * dt;
}

/* Does the processor's own input agree with U15's? mv: at its pin, behind the divider pin_ch->adc_gain. */
static bool differs(const ntc_channel_t *pin_ch, const board_bead_t *u, uint16_t code, float supply_mv, float mv)
{
    if (u->state == NTC_BAD_ARG || !isfinite(supply_mv) || !isfinite(mv)) return false;
    float t;
    const ntc_status_t own = ntc_channel_temp_c(pin_ch, mv, &t);
    if (u->state != NTC_OK) return own == NTC_OK;
    if (own != NTC_OK) return u->temp_c > BOARD_WATCH_COLD_C || own == NTC_SHORT;
    const float expect = pin_ch->adc_gain * supply_mv * (float)code / CODES;
    const float per_k = fabsf(ntc_channel_mv_at(pin_ch, u->temp_c + 0.5f) - ntc_channel_mv_at(pin_ch, u->temp_c - 0.5f));
    return fabsf(mv - expect) > fmaxf(BOARD_WATCH_DIFFER_MV, BOARD_WATCH_DIFFER_K * per_k);
}

void board_watch_init(board_watch_t *w)
{
    memset(w, 0, sizeof *w);
    w->out = (board_watch_out_t){.supply_mv = NAN, .v15_v = NAN, .air_c = NAN, .v15_out = true,
                                 .sink = {NTC_BAD_ARG, NAN, false}, .coil = {NTC_BAD_ARG, NAN, false}};
}

void board_watch_step(board_watch_t *w, const board_watch_in_t *in, float dt)
{
    board_watch_out_t *o = &w->out;
    const bool fresh = in->fresh && in->ref != 0;
    o->supply_mv = fresh ? 2500.0f * CODES / (float)in->ref : NAN;

    o->sink.state = read(&SINK, fresh, in->sink, &o->sink.temp_c);
    o->coil.state = read(&COIL, fresh, in->coil, &o->coil.temp_c);
    o->sink.differ = held(&w->sink_s, differs(&THERMAL_NTC_SINK, &o->sink, in->sink, o->supply_mv, in->sink_pin_mv), dt, BOARD_WATCH_DIFFER_S);
    o->coil.differ = held(&w->coil_s, differs(&THERMAL_NTC_COIL, &o->coil, in->coil, o->supply_mv, in->coil_pin_mv), dt, BOARD_WATCH_DIFFER_S);

    o->v15_v = fresh ? (float)in->v15 / CODES * o->supply_mv * 1e-3f / CTRL_V15_DIV : NAN;
    o->v15_out = !(o->v15_v >= V15_MIN_V && o->v15_v <= V15_MAX_V);
    o->v15_stop = held(&w->v15_s, o->v15_out, dt, BOARD_WATCH_HOLD_S);

    o->air_ready = read(&AIR, fresh, in->air, &o->air_c) == NTC_OK;
    const bool gone = held(&w->air_none_s, !o->air_ready, dt, BOARD_WATCH_HOLD_S);
    const bool hot = held(&w->air_hot_s, o->air_ready && o->air_c >= AIR_BEAD_STOP_C, dt, BOARD_WATCH_HOLD_S);
    if (o->air_ready) {
        const float part = (AIR_BEAD_NONE_C - o->air_c) / (AIR_BEAD_NONE_C - AIR_BEAD_FULL_C);
        o->cap_pct = (uint8_t)(100.0f * fminf(1.0f, fmaxf(0.0f, part)));
        o->air_warm = o->air_c >= AIR_BEAD_WARN_C;
    }
    if (gone) o->air_stop = BOARD_AIR_NO_BEAD;
    else if (hot || (o->air_stop == BOARD_AIR_HOT && !(o->air_c < AIR_BEAD_WARN_C))) o->air_stop = BOARD_AIR_HOT;
    else if (o->air_ready) o->air_stop = BOARD_AIR_OK;
    if (o->air_stop != BOARD_AIR_OK) o->cap_pct = 0;

    /* The rim: time the pan was hot, less the time it was not. A NaN counts neither way. */
    if (in->pan_c >= RIM_MISSING_PAN_C) w->rim_s = fminf(w->rim_s + dt, RIM_MISSING_S);
    else if (in->pan_c < RIM_MISSING_PAN_C) w->rim_s = fmaxf(w->rim_s - dt, 0.0f);
    const bool open = fresh && isfinite(in->rim_mean) && in->rim_mean > RIM_MISSING_CODE;
    const bool both = held(&w->rim_pin_s, open && in->rim_pin_ok, dt, BOARD_WATCH_DIFFER_S);
    if (open && (both || w->rim_s >= RIM_MISSING_S - 0.5f * dt)) o->rim_missing = true;
    else if ((fresh && isfinite(in->rim_mean) && !open) || in->pan_c < RIM_COLD_PAN_C) o->rim_missing = false;
}

bool board_bead_merge(const board_bead_t *u, ntc_status_t st, float t, float *out_c, bool *cold_or_open)
{
    *out_c = NAN;
    *cold_or_open = false;
    if (u->differ) return false;
    if (st == NTC_OK) {
        *out_c = t;
        return true;
    }
    if (st != NTC_BELOW_RANGE && st != NTC_OPEN) return false;
    if (u->state == NTC_OK && u->temp_c <= BOARD_WATCH_COLD_C) {
        *out_c = u->temp_c;
        return true;
    }
    *cold_or_open = true;
    if (st == NTC_BELOW_RANGE) *out_c = t;
    return st == NTC_BELOW_RANGE;
}

const char *board_watch_notice(const board_watch_out_t *o)
{
    return o->air_warm ? "WARM AIR: CHECK VENTS" : NULL;
}

const char *board_watch_v15(const board_watch_out_t *o)
{
    return !o->v15_out ? NULL : o->v15_v >= V15_NONE_V ? "WRONG 15 V ADAPTER" : "15 V ADAPTER J13";
}

const char *board_watch_stop(const board_watch_out_t *o)
{
    return o->air_stop == BOARD_AIR_NO_BEAD ? "AIR SENSOR J2" : o->air_stop == BOARD_AIR_HOT ? "NO AIR OVER THE BOARD"
         : o->rim_missing ? "RIM SENSOR: PLUG J12" : NULL;
}
