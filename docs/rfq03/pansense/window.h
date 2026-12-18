// Offline acceptance of an isolated, fixed-frequency capture from one group-0 clock.
// All stamps and log copies must be immutable. Live R8 supplies no trusted fence.
typedef struct {
    bool fenced, io_ok;
    uint64_t seq, begin_tick, end_tick, observed_tick;
    uint32_t hz, period, dead;
    cap_log_t ha, ct;
} frame_t;
typedef struct {
    bool have;
    uint64_t last_seq, last_end;
} history_t;

// Compare the complete stream with the lattice determined by its first edge.
// Exact ideal ticks are deliberate. There is no measured jitter budget yet.
static bool lattice(const cap_log_t *log, uint32_t start, uint32_t length,
                    uint32_t period, uint32_t high, bool both, uint32_t *rise)
{
    if (log->n < (both ? 4u : 2u) || log->n >= CAP_EDGES) return false;
    bool pos = log->pos[0] != 0;
    uint32_t at = log->value[0] - start;  // counter may wrap once inside window
    if (!both && !pos) return false;
    if (at >= (both ? (pos ? period - high : high) : period)) return false;
    unsigned rising = 0;
    for (unsigned i = 0; i < log->n; i++) {
        if (log->pos[i] != (uint8_t)pos || at >= length || log->value[i] - start != at)
            return false;
        if (pos) {
            if (rising == 0) *rise = log->value[i];
            rising++;
        }
        at += both ? (pos ? high : period - high) : period;
        if (both) pos = !pos;
    }
    return rising >= 2 && at >= length;
}

static bool sample(history_t *h, const frame_t *f, float *phi)
{
    if (!phi) return false;
    *phi = NAN;
    if (!f || !h || !f->fenced || !f->io_ok || f->seq == 0 ||
        f->hz != 80000000 || f->period < 1334 || f->period > 2284 ||
        (f->period & 1) || f->dead != 16 ||
        f->begin_tick >= f->end_tick || f->observed_tick < f->end_tick ||
        f->observed_tick - f->begin_tick > 2000u * 80u ||
        (h->have && (f->seq != h->last_seq + 1u || f->begin_tick < h->last_end)))
        return false;
    uint32_t period = f->period, span = n21_capture_window_us(period, 2) * 80;
    if (f->end_tick - f->begin_tick != span) return false;
    uint32_t ha=0, ct=0, start=(uint32_t)f->begin_tick;
    if (!lattice(&f->ha, start, span, period, period/2 - f->dead, true, &ha) ||
        !lattice(&f->ct, start, span, period, 0, false, &ct))
        return false;
    n21_phase_cfg_t cfg = {.period_ticks = period, .vsw_delay_ticks = 8,
                          .min_lag_rad = 5.0f * 0.0174532925f};
    float cosine, lag;
    uint32_t edge = n21_capture_phase(ct, ha, f->dead, period, f->hz);
    if (!n21_cos_phi(&cfg, edge, &cosine, &lag) || !isfinite(lag) ||
        !isfinite(cosine) || cosine <= 0) return false;
    *phi = lag;
    *h = (history_t){true, f->seq, f->end_tick};
    return true;
}
