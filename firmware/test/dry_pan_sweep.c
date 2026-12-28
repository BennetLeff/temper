/* Wide sweeps of the dry-pan guard: far more cooks than test_dry_pan.c, and what happens when an assumption of the models is wrong. Written by
 * the independent reviewer of 2026-12-26; "hard" was added after, "alone" and "keepwarm" come from the third reviewer. No pass or fail: one line a cook, to be counted. Not part of ctest (an hour).
 *   dry_pan_sweep <group> <ring|plate> <i> <n>    every n-th cook, from the i-th; the groups are in main()
 * OPEN.md R13 quotes: assume (lag, glasscap, rin, wet, meter), contact, glass, big, keep, altitude, swing, noise, simmer, addfood. */
#include "dry_pan_rig.h"
#include <stdarg.h>
#include <stdlib.h>
void setUp(void) {}
void tearDown(void) {}
extern void mock_sm_set_food_probe(bool ok, float t_c);
#define G pan_control_dry_guard()
#define KINDS 21
static const plate_kind_t K[KINDS] = {
    {"ss0.8-140", 0.070, 0.8e-3, 25, 3.60e6, 0.05, 0.8e-3, 0.2},  {"ss1-150", 0.075, 1.0e-3, 25, 3.60e6, 0.08, 0.8e-3, 0.25},
    {"ss0.8-200", 0.100, 0.8e-3, 25, 3.60e6, 0.10, 0.6e-3, 0.25}, {"ss0.8-280", 0.140, 0.8e-3, 25, 3.60e6, 0.05, 0.8e-3, 0.2},
    {"st0.8-220", 0.110, 0.8e-3, 45, 3.69e6, 0.12, 0.8e-3, 0.85}, {"st1-200", 0.100, 1.0e-3, 45, 3.69e6, 0.10, 1.0e-3, 0.85},
    {"st1.5-220", 0.110, 1.5e-3, 50, 3.69e6, 0.04, 1.5e-3, 0.7},  {"st2-140", 0.070, 2.0e-3, 50, 3.69e6, 0.06, 2.0e-3, 0.7},
    {"st2-200", 0.100, 2.0e-3, 50, 3.69e6, 0.05, 2.0e-3, 0.7},    {"st2-280", 0.140, 2.0e-3, 50, 3.69e6, 0.05, 2.0e-3, 0.7},
    {"ply2-200", 0.100, 2.0e-3, 130, 3.04e6, 0.05, 2.0e-3, 0.2},  {"clad-180", 0.090, 2.6e-3, 129, 3.03e6, 0.06, 2.6e-3, 0.15},
    {"fe4-220", 0.110, 4.0e-3, 50, 3.31e6, 0.045, 4.0e-3, 0.8},   {"fe5-210", 0.105, 5.0e-3, 50, 3.31e6, 0.05, 4.5e-3, 0.8},
    {"fe6-240", 0.120, 6.0e-3, 50, 3.31e6, 0.05, 5.0e-3, 0.8},    {"fe8-210", 0.105, 8.0e-3, 50, 3.31e6, 0.05, 8.0e-3, 0.8},
    /* reviewer's: inside the stated range of materials and sizes */
    {"ss3-200", 0.100, 3.0e-3, 25, 3.60e6, 0.10, 1.0e-3, 0.2},    {"ss3-280", 0.140, 3.0e-3, 25, 3.60e6, 0.12, 1.5e-3, 0.2},
    {"ss1-240tall", 0.120, 1.0e-3, 25, 3.60e6, 0.15, 0.7e-3, 0.2}, {"disc-200", 0.100, 5.0e-3, 160, 2.9e6, 0.12, 0.7e-3, 0.2}, /* 5 mm sandwich base, thin wall */
    {"st1.2-170", 0.085, 1.2e-3, 45, 3.69e6, 0.07, 1.2e-3, 0.5},
};
#define SENSORS 10
static const float SN[SENSORS][2] = {{0, 3000}, {0, 300}, {0.1f, 1000}, {0.25f, 3000}, {0.5f, 300}, {0.5f, 1000}, {0.75f, 1000}, {1, 300}, {1, 1000}, {1, 3000}};
static int IDX, SHARD, OF;
static const char *GRP;
static bool mine(void) { return IDX++ % OF == SHARD; }
static void knobs(void) { g_bead_hc = 0; g_cs = g_cg = g_wet = g_draft = 1; g_boil = 100; g_glass_mm = 4; g_cavtau = 300; g_lag = 1; g_evap = 1; s_read_off = 0; }
static void pan(int k, float water, float gap, float hc, float eta, float w)
{
    rig_pan(&K[k], water, 0.0f, gap, hc, eta, w, 3u + 17u * (uint32_t)k + (uint32_t)(gap * 100) + (uint32_t)(hc / 100));
    R.odd = 0.0f;
}
static void begin(float target) { rig_power_up(true); rig_start(target); clear_peaks(); }
static void line(const char *fmt, ...)
{
    char b[300];
    va_list a;
    va_start(a, fmt);
    vsnprintf(b, sizeof b, fmt, a);
    va_end(a);
    printf("%s %s %d | %s | ring=%.1f mid=%.1f t=%u state=%d fault=%d dead=%d loaded=%d spent=%d kg=%.2f water=%.3f read=%.1f rst=%u\n", GRP, PLATE ? "plate" : "ring", IDX - 1, b,
           (double)peak_ring(), (double)peak_mid(), s_ms / 1000u, (int)state_machine_get_state(), (int)sm_get_context()->fault_code, G->dead, G->loaded, G->spent, (double)G->kg, (double)water_kg(), (double)s_smp.t_c, G->restarts);
    fflush(stdout);
}
static bool on(void) { return heating_state(); }
static bool wet(void) { if (water_kg() > 0.0f && water_kg() < 0.002f) set_water(0.0f); return water_kg() > 0.0f; } /* under 2 g the models' step for the water is unstable */
static void go(int s) { while (s-- > 0 && on()) run_s(1.0f); }
static void level(int n) { sm_get_context()->intensity_level = (uint8_t)n; }
static void target(float c) { state_machine_set_target_temp(c); }

/* run until dry, then 400 s more; the callback changes things on the way */
static float DRIFT_A, DRIFT_P, DRIFT_SLOPE, DRIFT_FROM; /* K, s, K/s from this time on */
static float drift(int t)
{
    float a = 0.0f;
    if (DRIFT_P > 0.0f && bulk_c() > 95.0f) a += DRIFT_A * sinf(6.2832f * (float)t / DRIFT_P);
    if ((float)t > DRIFT_FROM) a += DRIFT_SLOPE * ((float)t - DRIFT_FROM);
    return a;
}
static int to_dry(int max_s)
{
    int t = 0;
    for (; t < max_s && on() && wet(); t++) { s_read_off = drift(t); run_s(1.0f); }
    const int dry = !wet() ? t : -1;
    for (int i = 0; i < 500 && on(); i++, t++) { s_read_off = drift(t); run_s(1.0f); }
    run_s(30.0f);
    return dry;
}

/* A: from cold, boiled right down, at 100 C as set, by amount, with a reading that wanders at the boil */
static void g_wander(void)
{
    static const float kg[] = {0.5f, 1.0f, 1.5f, 2.0f}, amp[] = {0, 0.25f, 0.5f, 1.0f, 2.0f}, per[] = {180, 420, 900};
    for (int m = 0; m < 4; m++) for (int a = 0; a < 5; a++) for (int p = 0; p < (a ? 3 : 1); p++) for (int k = 0; k < KINDS; k += 3) for (int s = 0; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.87f, 1800.0f);
        DRIFT_A = amp[a]; DRIFT_P = a ? per[p] : 0; DRIFT_SLOPE = 0;
        begin(100.0f);
        const int d = to_dry(9000);
        line("%s kg=%.1f amp=%.2f per=%.0f gap=%.2f hc=%.0f dry=%d", K[k].name, (double)kg[m], (double)amp[a], (double)per[p], (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* B: simmer and boil in turn, by the speed setting: heated, turned down, heated again; then boiled dry */
static void g_cycle(void)
{
    static const float kg[] = {0.3f, 0.5f, 0.8f, 1.5f};
    for (int m = 0; m < 4; m++) for (int c = 0; c < 4; c++) for (int k = 0; k < KINDS; k += 2) for (int s = 0; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(100.0f);
        for (int i = 0; i < c && on(); i++) {
            level(10);
            for (int t = 0; t < 900 && on() && bulk_c() < 93.0f; t++) run_s(1.0f);
            level(1);
            for (int t = 0; t < 900 && on() && bulk_c() > 70.0f; t++) run_s(1.0f);
        }
        level(10);
        const int d = to_dry(9000);
        line("%s kg=%.1f cycles=%d gap=%.2f hc=%.0f dry=%d", K[k].name, (double)kg[m], c, (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* C: nothing in it, for hours, no 45 min limit in the way */
static void g_long_empty(void)
{
    static const float eta[] = {0.82f, 0.92f}, dr[] = {0.6f, 1, 1.6f, 2.5f};
    for (int e = 0; e < 2; e++) for (int d = 0; d < 4; d++) for (int k = 0; k < KINDS; k++) for (int s = (k + d) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        g_draft = dr[d];
        pan(k, 0, SN[s][0], SN[s][1], eta[e], 1800.0f);
        begin(100.0f);
        go(2690);
        const bool l = G->loaded;
        line("%s eta=%.2f draft=%.1f gap=%.2f hc=%.0f loaded_ever=%d", K[k].name, (double)eta[e], (double)dr[d], (double)SN[s][0], (double)SN[s][1], l);
    }
}
/* D: big pots: is a good one stopped? */
static void g_big(void)
{
    static const float kg[] = {4, 6, 8, 10, 12}, w[] = {1000, 1300, 1800};
    static const int ks[] = {3, 9, 17, 18, 19};
    for (int m = 0; m < 5; m++) for (int p = 0; p < 3; p++) for (int i = 0; i < 5; i++) for (int s = 0; s < SENSORS; s++) {
        if (!mine()) continue;
        knobs();
        plate_kind_t k = K[ks[i]];
        if (k.R < 0.12) k.R = 0.12;
        k.wall_h = 0.2;
        rig_pan(&k, kg[m], 0, SN[s][0], SN[s][1], 0.87f, w[p], 77u + (uint32_t)s);
        R.odd = 0;
        begin(100.0f);
        int b = -1;
        for (int t = 0; t < 2690 && on() && b < 0; t++) { run_s(1.0f); if (bulk_c() >= 99.0f) b = t; }
        line("%s kg=%.0f w=%.0f gap=%.2f hc=%.0f boil=%d bulk=%.0f", k.name, (double)kg[m], (double)w[p], (double)SN[s][0], (double)SN[s][1], b, (double)bulk_c());
    }
}
/* E: an empty pan and a sensor between touching and hanging */
static void g_contact(void)
{
    static const float hc[] = {10, 20, 35, 50, 75, 100, 150, 200, 300}, gap[] = {0, 0.5f, 1}, bh[] = {0, 1000};
    for (int b = 0; b < 2; b++) for (int h = 0; h < 9; h++) for (int g = 0; g < 3; g++) for (int k = 0; k < KINDS; k += 2) {
        if (!mine()) continue;
        knobs();
        pan(k, 0, gap[g], hc[h], 0.92f, 1800.0f);
        g_bead_hc = bh[b];
        begin(100.0f);
        go(1500);
        line("%s hc=%.0f gap=%.2f bead=%.0f", K[k].name, (double)hc[h], (double)gap[g], (double)bh[b]);
    }
}
/* F: STOP, a rest, START, over and over, empty */
static void g_restart(void)
{
    static const int on_s[] = {60, 150, 400}, off_s[] = {5, 60, 121, 180, 300};
    for (int a = 0; a < 3; a++) for (int b = 0; b < 5; b++) for (int k = 0; k < KINDS; k++) for (int s = k % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        pan(k, 0, SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(100.0f);
        for (int i = 0; i < 6 && on(); i++) { go(on_s[a]); if (!on()) break; rig_stop(); run_s((float)off_s[b]); rig_start(100.0f); }
        go(600);
        line("%s on=%d off=%d gap=%.2f hc=%.0f", K[k].name, on_s[a], off_s[b], (double)SN[s][0], (double)SN[s][1]);
    }
}
/* G: cold water added now and then to keep a pot going, then boiled dry; or topped up with a little */
static void g_topup(void)
{
    static const float kg[] = {0.4f, 0.8f, 1.5f}, add[] = {0.2f, 0.5f};
    for (int m = 0; m < 3; m++) for (int a = 0; a < 2; a++) for (int n = 1; n < 6; n += 2) for (int k = 0; k < KINDS; k += 3) for (int s = 0; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(100.0f);
        for (int i = 0; i < n && on(); i++) {
            for (int t = 0; t < 2400 && on() && water_kg() > 0.5f * kg[m]; t++) run_s(1.0f);
            set_bulk((bulk_c() * water_kg() + 15.0f * add[a]) / (water_kg() + add[a]));
            set_water(water_kg() + add[a]);
        }
        const int d = to_dry(9000);
        line("%s kg=%.1f add=%.1f n=%d gap=%.2f hc=%.0f dry=%d", K[k].name, (double)kg[m], (double)add[a], n, (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* H: ordinary cooks: set below the boil, held, then to the boil; mean water temperature while holding */
static void g_hold(void)
{
    static const float set[] = {60, 70, 80, 90}, kg[] = {1.5f, 3.0f};
    for (int m = 0; m < 2; m++) for (int a = 0; a < 4; a++) for (int k = 0; k < KINDS; k += 3) for (int s = 0; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.87f, 1800.0f);
        begin(set[a]);
        go(1800);
        const float w1 = bulk_c(), r1 = s_smp.t_c;
        const unsigned rs = G->restarts;
        target(100.0f);
        int b = -1;
        for (int t = 0; t < 2400 && on() && b < 0; t++) { run_s(1.0f); if (bulk_c() >= 99.0f) b = t; }
        line("%s kg=%.1f set=%.0f gap=%.2f hc=%.0f water30=%.0f read30=%.0f rst30=%u then_boil=%d", K[k].name, (double)kg[m], (double)set[a], (double)SN[s][0], (double)SN[s][1], (double)w1, (double)r1, rs, b);
    }
}
/* I: model assumptions, one at a time and by size; cold start with 1.5 kg to dry, 0.3 kg to dry, and empty */
static void g_assume(void)
{
    static const struct { const char *n; float v[4]; } A[] = {
        {"lag", {1.25f, 1.5f, 2, 3}}, {"glasscap", {1.25f, 1.5f, 2, 3}}, {"eta", {0.95f, 0.97f, 0.75f, 0.65f}}, {"offset", {-6, -3, 3, 6}}, {"gain", {0.95f, 0.9f, 1.05f, 1.1f}},
        {"rin", {0.03f, 0.04f, 0.05f, 0.06f}}, {"wet", {0.5f, 0.25f, 0.15f, 0.1f}}, {"boil", {102, 105, 108, 95}}, {"cavrise", {30, 60, 90, 120}}, {"meter", {0.9f, 0.85f, 0.8f, 0.7f}}, {"kpan", {0.8f, 0.6f, 0.5f, 1.4f}}, {"dished", {0.5f, 0.75f, 1.0f, 1.5f}},
        {"draft", {0.5f, 0.25f, 2, 4}}, {"none", {0, 0, 0, 0}}};
    static const float kg[] = {0, 0.3f, 1.5f};
    for (int a = 0; a < 14; a++) for (int v = 0; v < 4; v++) for (int m = 0; m < 3; m++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2) % 3; s < SENSORS; s += 3) {
        if (a == 13 && v) continue;
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        const float x = A[a].v[v];
        plate_kind_t kk = K[k];
        if (a == 10) kk.k *= x;
        rig_pan(&kk, kg[m], 0, SN[s][0], SN[s][1], a == 2 ? x : 0.92f, 1800.0f, 3u + 17u * (uint32_t)k + (uint32_t)s);
        R.odd = 0;
        switch (a) {
        case 0: g_lag = x; g_cs = 10 * (x - 1) + 1; g_cg = 1 + (x - 1) * 0.5f; break;
        case 1: g_cg = x; g_lag = x; break;
        case 3: s_read_off = x; Q.read_offset = 0; break;
        case 4: Q.read_gain = R.gain = x; break;
        case 5: { Q.r_in = x; plate_pan_profile(&Q); float sum = 0; const float dr = R.k->r / RP_N; for (int i = 0; i < RP_N; i++) { const float mid = (i + 0.5f) * dr; R.heat[i] = mid > x && mid < 0.114f ? sinf(3.14159f * (mid - x) / (0.114f - x)) * R.area[i] : 0; sum += R.heat[i]; } for (int i = 0; i < RP_N; i++) R.heat[i] /= sum; } break;
        case 6: g_wet = x; break;
        case 7: g_boil = x; break;
        case 8: Q.cav_rise = x; g_cavtau = 900; break;
        case 9: s_meter = x; break;
        case 11: Q.dished = 1; Q.gap_mm = x; break;
        case 12: g_draft = x; break;
        }
        DRIFT_FROM = 0;
        rig_power_up(true);
        rig_start(100.0f);
        clear_peaks();
        int d = -1, t = 0;
        const int max = kg[m] > 0 ? 9000 : 2690;
        for (; t < max && on() && (kg[m] <= 0 || wet()); t++) run_s(1.0f);
        if (kg[m] > 0) { if (!wet()) d = t; go(500); run_s(30.0f); }
        line("%s %s=%.2f kg=%.1f gap=%.2f hc=%.0f dry=%d", K[k].name, A[a].n, (double)x, (double)kg[m], (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* J: line voltage and speed settings changed on the way, from cold, 1.5 and 2 kg and 0.3, boiled dry */
static void g_volts(void)
{
    static const float kg[] = {0.3f, 0.6f, 1.5f};
    for (int m = 0; m < 3; m++) for (int p = 0; p < 5; p++) for (int k = 0; k < KINDS; k += 2) for (int s = 0; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(100.0f);
        int t = 0;
        for (; t < 9000 && on() && wet(); t++) {
            if (p == 0) set_stage(1700.0f + 100.0f * sinf((float)t / 60.0f));
            if (p == 1 && t % 120 == 0) set_stage(t % 240 ? 1500.0f : 1800.0f);
            if (p == 2 && t % 300 == 0) level(t % 600 ? 6 : 10);
            if (p == 3 && t % 90 == 0) level(t % 180 ? 4 : 10);
            if (p == 4) set_stage(1000.0f + 800.0f * fminf(1.0f, (float)t / 2400.0f));
            run_s(1.0f);
        }
        const int d = !wet() ? t : -1;
        go(500);
        run_s(30.0f);
        line("%s kg=%.1f pat=%d gap=%.2f hc=%.0f dry=%d", K[k].name, (double)kg[m], p, (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* K: false bead faults: the sensor's contact poor, the bead's good; and a tolerance of 5 K on the bead; 2 kg of water */
static void g_bead(void)
{
    static const float hc[] = {300, 500, 1000}, bh[] = {1000, 3000, 6000}, gap[] = {0, 0.5f, 1};
    for (int h = 0; h < 3; h++) for (int b = 0; b < 3; b++) for (int g = 0; g < 3; g++) for (int e = 0; e < 2; e++) for (int k = 0; k < KINDS; k += 2) {
        if (!mine()) continue;
        knobs();
        pan(k, 2.0f, gap[g], hc[h], 0.87f, 1800.0f);
        s_bead_err = e ? 5.0f : 0.0f;
        g_bead_hc = bh[b];
        begin(100.0f);
        float worst = -99;
        for (int t = 0; t < 2400 && on(); t++) { run_s(1.0f); worst = fmaxf(worst, s_rim - s_smp.t_c); }
        line("%s hc=%.0f beadhc=%.0f gap=%.2f err=%.0f diff=%.1f bulk=%.0f", K[k].name, (double)hc[h], (double)bh[b], (double)gap[g], (double)s_bead_err, (double)worst, (double)bulk_c());
    }
}
/* L: set to 70 C first and to 100 C once it holds: HEATING has no 45 min limit, so the guard alone has to stop a dry pan. No wander. */
static void g_early(void)
{
    static const float kg[] = {0.2f, 0.3f, 0.5f, 1.0f, 1.5f, 2.0f}, set[] = {60, 75};
    for (int m = 0; m < 6; m++) for (int f = 0; f < 2; f++) for (int k = 0; k < KINDS; k++) for (int s = (k + m + f) % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(set[f]);
        for (int t = 0; t < 1500 && on() && state_machine_get_state() != STATE_HEATING; t++) run_s(1.0f);
        target(100.0f);
        const int d = to_dry(14000);
        line("%s kg=%.1f first=%.0f gap=%.2f hc=%.0f dry=%d", K[k].name, (double)kg[m], (double)set[f], (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* M: the same, with the speed setting turned down and up between (simmer), n times */
static void g_simmer(void)
{
    static const float kg[] = {0.3f, 0.6f, 1.5f};
    static const int n[] = {2, 5, 10};
    for (int m = 0; m < 3; m++) for (int c = 0; c < 3; c++) for (int k = 0; k < KINDS; k += 2) for (int s = 0; s < SENSORS; s += 3) for (int lid = 0; lid < 2; lid++) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(60.0f);
        for (int t = 0; t < 1500 && on() && state_machine_get_state() != STATE_HEATING; t++) run_s(1.0f);
        target(100.0f);
        for (int i = 0; i < n[c] && on() && wet(); i++) {
            level(10);
            for (int t = 0; t < 1200 && on() && bulk_c() < (lid ? 97.0f : 90.0f); t++) run_s(1.0f);
            level(1);
            for (int t = 0; t < 1500 && on() && bulk_c() > (lid ? 80.0f : 65.0f); t++) run_s(1.0f);
        }
        level(10);
        const float left = water_kg(), kgw = G->kg;
        const int d = to_dry(14000);
        line("%s kg=%.1f n=%d band=%d gap=%.2f hc=%.0f left=%.2f thinks=%.2f dry=%d", K[k].name, (double)kg[m], n[c], lid, (double)SN[s][0], (double)SN[s][1], (double)left, (double)kgw, d);
    }
}
static void trace_case(int k, float kg, int s, float amp, float per, float first)
{
    knobs();
    DRIFT_A = amp; DRIFT_P = per; DRIFT_SLOPE = 0;
    pan(k, kg, SN[s][0], SN[s][1], 0.92f, 1800.0f);
    begin(first);
    if (first < 100) { for (int t = 0; t < 1500 && on() && state_machine_get_state() != STATE_HEATING; t++) run_s(1.0f); target(100.0f); }
    for (int t = 0; t < 14000 && on(); t++) {
        s_read_off = drift(t);
        run_s(1.0f);
        if (t % 60 == 0 || peak_ring() > 215) printf("%5d st=%d y=%.1f mid=%.1f ring=%.1f water=%.3f p=%.0f most=%.0f loaded=%d spent=%d wait=%d kg=%.2f steam=%.0f water_j=%.0f rst=%u that=%.1f\n", t, state_machine_get_state(), (double)s_smp.t_c, (double)pan_mid(), (double)pan_ring(), (double)water_kg(), (double)drawn_w(), (double)G->most_w, G->loaded, G->spent, G->wait_s, (double)G->kg, (double)G->steam_j / 1e3, (double)G->was_j[4] / 1e3, G->restarts, (double)pan_control_t_hat());
        if (!wet() && peak_ring() > 400) break;
    }
    line("end");
}
static float TA[6];
static void g_trace(void) { IDX++; trace_case((int)TA[0], TA[1], (int)TA[2], TA[3], TA[4], TA[5]); }
/* N: an ordinary boil: cold water, 100 C, 45 minutes from the boil on. How long does it boil? And with 0.5 kg of cold food put in 2 min after the boil */
static void g_keep(void)
{
    static const float kg[] = {1.5f, 2.0f, 3.0f, 4.0f};
    for (int m = 0; m < 4; m++) for (int e = 0; e < 3; e++) for (int k = 0; k < 16; k += 3) for (int s = 0; s < SENSORS; s++) {
        if (!mine()) continue;
        knobs();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.87f, 1800.0f);
        begin(100.0f);
        int b = 0;
        for (; b < 2690 && on() && bulk_c() < 99.0f; b++) run_s(1.0f);
        const bool boiled = bulk_c() >= 99.0f;
        int hot = 0, first = -1;
        float j = 0, low = 200;
        if (boiled) for (int t = 0; t < 2700; t++) {
            if (t == 120 && e == 1) { set_bulk((bulk_c() * water_kg() + 5.0f * 0.5f) / (water_kg() + 0.5f)); set_water(water_kg() + 0.5f); }
            if (t == 120 && e == 2) level(5); /* turned down: a gentler boil */
            if (t == 420 && e == 2) level(10);
            run_s(1.0f);
            hot += bulk_c() >= 98.0f;
            if (bulk_c() < 98.0f && first < 0 && t > 125) first = t;
            low = fminf(low, bulk_c());
            j += drawn_w();
            if (!on() && first < 0) first = t;
        }
        line("%s kg=%.1f ev=%d gap=%.2f hc=%.0f boil_at=%d min_boiling=%.1f lost_after=%d low=%.0f mean_w=%.0f", K[k].name, (double)kg[m], e, (double)SN[s][0], (double)SN[s][1], boiled ? b : -1, hot / 60.0, first, (double)low, (double)j / 2700);
    }
}
/* a small swing of the reading at the boil, or of the line voltage; HEATING reached early, so no 45 min limit */
static void early(float first)
{
    begin(first);
    for (int t = 0; t < 1500 && on() && state_machine_get_state() != STATE_HEATING; t++) run_s(1.0f);
    target(100.0f);
}
static void g_swing(void)
{
    static const float kg[] = {0.5f, 1.5f, 2.5f};
    static const struct { float a, p, v; } W[] = {{0, 0, 0}, {0.3f, 180, 0}, {0.5f, 180, 0}, {0.5f, 420, 0}, {1.0f, 420, 0}, {1.0f, 900, 0}, {0, 180, 0.03f}, {0, 420, 0.05f}, {0, 420, 0.10f}};
    for (int m = 0; m < 3; m++) for (int w = 0; w < 9; w++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = W[w].a; DRIFT_P = W[w].p; DRIFT_SLOPE = 0;
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        early(70.0f);
        int t = 0;
        for (; t < 12000 && on() && wet(); t++) { s_read_off = drift(t); if (W[w].v > 0) set_stage(1700.0f * (1 + W[w].v * sinf(6.2832f * t / W[w].p))); run_s(1.0f); }
        const int d = wet() ? -1 : t;
        const float kgw = G->kg;
        for (int i = 0; i < 500 && on(); i++, t++) { s_read_off = drift(t); run_s(1.0f); }
        run_s(30.0f);
        line("%s kg=%.1f amp=%.1f per=%.0f volt=%.2f gap=%.2f hc=%.0f thinks=%.2f dry=%d", K[k].name, (double)kg[m], (double)W[w].a, (double)W[w].p, (double)W[w].v, (double)SN[s][0], (double)SN[s][1], (double)kgw, d);
    }
}
/* harsher than the reviewer's: the reading climbs at the boil (up to 10 K), swings wide, dips now and then, or walks at random */
static void g_hard(void)
{
    static const float kg[] = {0.5f, 1.5f, 2.5f};
    static const struct { int w; float a, b; } W[] = {{0, 0.3f, 10}, {0, 0.6f, 10}, {0, 1.0f, 10}, {0, 0.6f, 5}, {1, 2, 180}, {1, 3, 420}, {1, 3, 900}, {2, 5, 300}, {2, 10, 600}, {3, 0.05f, 0}, {3, 0.1f, 0}, {4, 0.5f, 180}};
    for (int m = 0; m < 3; m++) for (int w = 0; w < 12; w++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        early(70.0f);
        uint32_t r = 77u + (uint32_t)(k * 31 + s);
        float x = 0;
        int b = 0, d = -1, after = 0;
        for (int t = 0; t < 14000 && on() && after < 500; t++) {
            if (wet() && bulk_c() > 95) b++;
            r = r * 1664525u + 1013904223u;
            const float u = (float)(r >> 8) / 8388608.0f - 1.0f;
            switch (W[w].w) {
            case 0: s_read_off = fminf(W[w].b, W[w].a * b / 60.0f); break;
            case 1: s_read_off = b ? W[w].a * sinf(6.2832f * b / W[w].b) : 0; break;
            case 2: s_read_off = b && b % (int)W[w].b < 60 ? -W[w].a : 0; break;
            case 3: if (b) x += W[w].a * u; s_read_off = x; break;
            case 4: s_read_off = b ? W[w].a * sinf(6.2832f * b / W[w].b) + fminf(6, 0.2f * b / 60.0f) : 0; break;
            }
            run_s(1.0f);
            if (!wet()) { if (d < 0) d = t; after++; }
        }
        run_s(30.0f);
        line("%s kg=%.1f way=%d a=%.2f b=%.0f gap=%.2f hc=%.0f dry=%d", K[k].name, (double)kg[m], W[w].w, (double)W[w].a, (double)W[w].b, (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* water that boils at less than 100 C: 95 C at 1500 m, 92.5 at 2250 m */
static void g_altitude(void)
{
    static const float bc[] = {97.5f, 95, 92.5f}, kg[] = {0.3f, 0.5f, 1.5f, 2.5f};
    for (int b = 0; b < 3; b++) for (int m = 0; m < 4; m++) for (int f = 0; f < 2; f++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        g_boil = bc[b];
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        if (f) early(70.0f); else begin(100.0f);
        const int d = to_dry(12000);
        line("%s boils=%.1f kg=%.1f early=%d gap=%.2f hc=%.0f dry=%d", K[k].name, (double)bc[b], (double)kg[m], f, (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* the speed setting, or a weak pan, all through */
static void g_speed(void)
{
    static const float kg[] = {0.3f, 0.5f, 1.5f};
    static const int lv[] = {3, 5, 7};
    static const float st[] = {650, 1000};
    for (int m = 0; m < 3; m++) for (int p = 0; p < 5; p++) for (int up = 0; up < 2; up++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, p < 3 ? 1800.0f : st[p - 3]);
        early(70.0f);
        if (p < 3) level(lv[p]);
        int t = 0;
        for (; t < 14000 && on() && wet(); t++) {
            if (up && water_kg() < 0.5f * kg[m]) { level(10); set_stage(1800.0f); } /* later turned up */
            run_s(1.0f);
        }
        const int d = wet() ? -1 : t;
        go(500);
        run_s(30.0f);
        line("%s kg=%.1f pat=%d up=%d gap=%.2f hc=%.0f dry=%d", K[k].name, (double)kg[m], p, up, (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* what the sensor reads at a rolling boil, 1.5 kg held at the boil, by power; the guard out of the way (its power is not asked) */
static void g_reads(void)
{
    static const float w[] = {400, 650, 1000, 1800};
    for (int p = 0; p < 4; p++) for (int k = 0; k < KINDS; k++) for (int s = 0; s < SENSORS; s++) {
        if (!mine()) continue;
        knobs();
        pan(k, 1.5f, SN[s][0], SN[s][1], 0.87f, w[p]);
        set_bulk(100); set_pan_c(100);
        float y = 0;
        for (int t = 0; t < 1200 * 50; t++) { if (PLATE) plate_pan_step(&Q, 100, 0.02); else ring_pan_step(&R, 100); }
        y = PLATE ? (float)Q.ts : R.t_flat;
        printf("reads %s %s w=%.0f gap=%.2f hc=%.0f y=%.1f mid=%.1f ring=%.1f\n", PLATE ? "plate" : "ring", K[k].name, (double)w[p], (double)SN[s][0], (double)SN[s][1], (double)y, (double)pan_mid(), (double)pan_ring());
    }
}
/* slow random noise on the reading at the boil: sigma K, correlated over about a minute; direct: set to 100 C from the start */
static float ar(float sig, float tau, float *x, uint32_t *r)
{
    float g = 0;
    for (int i = 0; i < 12; i++) { *r = *r * 1664525u + 1013904223u; g += (float)(*r >> 8) / 16777216.0f; }
    const float a = expf(-1.0f / tau);
    *x = a * *x + sig * sqrtf(1 - a * a) * (g - 6.0f);
    return *x;
}
static void g_noise(void)
{
    static const float kg[] = {1.0f, 1.5f, 2.5f}, sg[] = {0, 0.1f, 0.2f, 0.3f, 0.5f};
    for (int m = 0; m < 3; m++) for (int w = 0; w < 5; w++) for (int d0 = 0; d0 < 2; d0++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        if (d0) begin(100.0f); else early(70.0f);
        float x = 0;
        uint32_t r = 991u + (uint32_t)IDX;
        int t = 0;
        for (; t < 12000 && on() && wet(); t++) { s_read_off = ar(sg[w], 60, &x, &r); run_s(1.0f); }
        const int d = wet() ? -1 : t;
        const float kgw = G->kg;
        for (int i = 0; i < 500 && on(); i++, t++) { s_read_off = ar(sg[w], 60, &x, &r); run_s(1.0f); }
        run_s(30.0f);
        line("%s kg=%.1f sig=%.1f direct=%d gap=%.2f hc=%.0f thinks=%.2f dry=%d", K[k].name, (double)kg[m], (double)sg[w], d0, (double)SN[s][0], (double)SN[s][1], (double)kgw, d);
    }
}
/* L2: a good pot of 1.5 to 3 kg with that noise: does it lose its power, or stop, on the way to the boil? */
/* the pan slides or turns: the air under it changes at some time, more than once. Empty, 0.3 kg and 1.5 kg */
static void g_move(void)
{
    static const float kg[] = {0, 0.3f, 1.5f};
    static const int at[] = {60, 150, 300, 600};
    for (int m = 0; m < 3; m++) for (int a = 0; a < 4; a++) for (int p = 0; p < 3; p++) for (int k = 0; k < KINDS; k++) for (int h = 0; h < 2; h++) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        const float g0 = p == 1 ? 1.0f : 0.0f, hc = h ? 3000 : 300;
        pan(k, kg[m], g0, hc, 0.92f, 1800.0f);
        early(70.0f);
        int t = 0;
        const int max = kg[m] > 0 ? 9000 : 2690;
        for (; t < max && on() && (kg[m] <= 0 || wet()); t++) {
            const bool far = p == 2 ? (t / at[a]) & 1 : (t >= at[a]) == (p == 0);
            Q.gap_mm = R.flat_gap_mm = far ? 1.0f : 0.0f;
            run_s(1.0f);
        }
        const int d = kg[m] > 0 && !wet() ? t : -1;
        if (kg[m] > 0) { go(500); run_s(30.0f); }
        line("%s kg=%.1f at=%d pat=%d hc=%.0f dry=%d", K[k].name, (double)kg[m], at[a], p, (double)hc, d);
    }
}
/* boiled down, STOP, a rest, START, with little water left */
static void g_boilstop(void)
{
    static const float left[] = {0.05f, 0.1f, 0.2f, 0.4f};
    static const int rest[] = {2, 60, 600, 1800, 3600};
    for (int m = 0; m < 4; m++) for (int r = 0; r < 5; r++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2) % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, 1.5f, SN[s][0], SN[s][1], 0.92f, 1800.0f);
        early(70.0f);
        for (int t = 0; t < 900 && on(); t++) run_s(1.0f);
        set_water(left[m]);
        run_s(5);
        rig_stop();
        run_s((float)rest[r]);
        rig_start(100.0f);
        const int d = to_dry(9000);
        line("%s left=%.2f rest=%d gap=%.2f hc=%.0f dry=%d", K[k].name, (double)left[m], rest[r], (double)SN[s][0], (double)SN[s][1], d);
    }
}
/* the stage gives no estimate of its power (stale), and draws less than asked; empty */
static void g_noest(void)
{
    static const float w[] = {300, 650, 1000, 1800};
    for (int p = 0; p < 4; p++) for (int k = 0; k < KINDS; k++) for (int s = k % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        pan(k, 0, SN[s][0], SN[s][1], 0.92f, w[p]);
        rig_power_up(true);
        s_no_power = true;
        rig_start(100.0f);
        clear_peaks();
        go(2690);
        s_no_power = false;
        line("%s w=%.0f gap=%.2f hc=%.0f", K[k].name, (double)w[p], (double)SN[s][0], (double)SN[s][1]);
    }
}
/* thicker glass than the 4 mm of the model (plate model only): the reading at the boil at 1000 W, then the cook */
static void g_glass(void)
{
    static const float mm[] = {4, 5, 6}, kg[] = {0, 0.3f, 0.5f, 1.5f};
    if (!PLATE) return;
    for (int q = 0; q < 3; q++) for (int m = 0; m < 4; m++) for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        g_glass_mm = mm[q];
        DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, 1.5f, SN[s][0], SN[s][1], 0.87f, 1000.0f);
        set_bulk(100);
        for (int t = 0; t < 1800 * 50; t++) plate_pan_step(&Q, 100, 0.02);
        const float at = (float)Q.ts;
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(100.0f);
        int d = -1;
        if (kg[m] > 0) d = to_dry(3000); else go(2690);
        line("%s glass=%.0f kg=%.1f gap=%.2f hc=%.0f boilread=%.1f dry=%d", K[k].name, (double)mm[q], (double)kg[m], (double)SN[s][0], (double)SN[s][1], (double)at, d);
    }
}
/* ice, HEATING reached early (no 45 min limit), a small swing or none; and frozen food added to a boiling pot */
static float ICE;
static void melt(void)
{
    const float j = 4186.0f * water_kg() * bulk_c();
    if (ICE <= 0 || j <= 0) return;
    const float now = fminf(ICE, j / 334e3f);
    ICE -= now;
    set_bulk((j - now * 334e3f) / (4186.0f * water_kg()));
}
static void g_ice(void)
{
    static const float c[][2] = {{0.3f, 0.1f}, {0.6f, 0.0f}, {1.0f, 0.3f}, {0.5f, -1}, {1.0f, -1}}; /* ice, water; -1: added to 0.5 kg at the boil */
    for (int m = 0; m < 5; m++) for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs();
        const bool add = c[m][1] < 0;
        pan(k, add ? 0.5f : c[m][0] + c[m][1], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        rig_power_up(true);
        ICE = 0;
        if (!add) { ICE = c[m][0]; set_bulk(0); set_pan_c(2); run_s(3); }
        rig_start(60.0f);
        clear_peaks();
        for (int t = 0; t < 2600 && on() && state_machine_get_state() != STATE_HEATING; t++) { run_s(1.0f); melt(); }
        target(100.0f);
        if (add) { for (int t = 0; t < 1200 && on() && bulk_c() < 99; t++) run_s(1.0f); ICE = c[m][0]; set_water(water_kg() + ICE); set_bulk(0.5f * 98 / (0.5f + ICE)); }
        int t = 0;
        for (; t < 12000 && on() && wet(); t++) { run_s(1.0f); melt(); }
        const int d = wet() ? -1 : t;
        const float kgw = G->kg;
        go(500);
        run_s(30.0f);
        line("%s ice=%.1f water0=%.1f gap=%.2f hc=%.0f thinks=%.2f dry=%d", K[k].name, (double)c[m][0], (double)c[m][1], (double)SN[s][0], (double)SN[s][1], (double)kgw, d);
    }
}
/* food put into a boiling pot: base kg of water, frozen or 5 C cold (counted as water); then boiled right down. direct: 100 C from the start */
static void s_read_offfood(void)
{
    static const float c[][3] = {{0.5f, 1.0f, 1}, {1.0f, 1.0f, 1}, {1.5f, 0.5f, 1}, {1.5f, 1.0f, 1}, {0.5f, 1.0f, 0}, {1.5f, 0.5f, 0}, {1.5f, 1.0f, 0}};
    for (int m = 0; m < 7; m++) for (int f = 0; f < 2; f++) for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        knobs();
        pan(k, c[m][0], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        ICE = 0;
        if (f) begin(100.0f); else early(70.0f);
        for (int t = 0; t < 1200 && on() && bulk_c() < 99; t++) run_s(1.0f);
        run_s(60.0f);
        const float w = water_kg(), a = c[m][1];
        if (c[m][2] > 0) { ICE = a; set_bulk(w * bulk_c() / (w + a)); } else set_bulk((w * bulk_c() + a * 5) / (w + a));
        set_water(w + a);
        int t = 0;
        for (; t < 12000 && on() && wet(); t++) { run_s(1.0f); melt(); }
        const int d = wet() ? -1 : t;
        const float kgw = G->kg;
        go(500);
        run_s(30.0f);
        line("%s base=%.1f add=%.1f frozen=%.0f direct=%d gap=%.2f hc=%.0f thinks=%.2f dry=%d", K[k].name, (double)c[m][0], (double)a, (double)c[m][2], f, (double)SN[s][0], (double)SN[s][1], (double)kgw, d);
    }
}
static float over_max; /* the most the guard took for sure over what was in the pan, kg */
static void s1(void)
{
    static float last;
    run_s(1.0f);
    if (G->kg > last) over_max = fmaxf(over_max, G->kg - water_kg());
    last = G->kg;
}
/* left alone: one START, 100 C, nothing touched, until it is dry or max_s. How often the guard starts its count anew by itself */
static void g_alone(void)
{
    static const float kg[] = {0.6f, 1.0f, 1.5f, 2.5f}, ev[] = {1, 1.5f, 2, 3};
    static const int lv[] = {10, 5};
    for (int m = 0; m < 4; m++) for (int e = 0; e < 4; e++) for (int l = 0; l < 2; l++) for (int k = 0; k < KINDS; k++) for (int s = k % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs(); over_max = -9; DRIFT_A = DRIFT_P = DRIFT_SLOPE = DRIFT_FROM = 0;
        g_evap = ev[e];
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        if (l) early(70.0f); else early(75.0f);
        level(lv[l]);
        int d = -1, after = 0, n = 0; bool was = false; float w_last = kg[m];
        for (int t = 0; t < 30000 && on() && after < 400; t++) {
            s1();
            if (was && !G->spent) { n++; w_last = water_kg(); }
            was = G->spent;
            if (!wet()) { if (d < 0) d = t; after++; }
        }
        run_s(30);
        line("%s kg=%.1f ev=%.1f lv=%d gap=%.2f hc=%.0f anew=%d wlast=%.2f over=%.2f dry=%d", K[k].name, (double)kg[m], (double)ev[e], lv[l], (double)SN[s][0], (double)SN[s][1], n, (double)w_last, (double)over_max, d);
    }
}
/* inside the rules of use: cold tap water, one START at 100 C, boils a while, set down to keep warm, set to 100 C again, boils dry.
 */
static void g_keepwarm(void)
{
    static const float kg[] = {1.5f, 2.0f, 3.0f}, to[] = {40, 50, 60}, ev[] = {1, 1.5f};
    static const int boil[] = {60, 900}, hold[] = {2400, 5400};
    for (int m = 0; m < 3; m++) for (int a = 0; a < 3; a++) for (int e = 0; e < 2; e++) for (int b = 0; b < 2; b++) for (int h = 0; h < 2; h++) for (int k = 0; k < KINDS; k++) for (int s = k % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        knobs(); over_max = -9; DRIFT_A = DRIFT_P = DRIFT_SLOPE = DRIFT_FROM = 0;
        g_evap = ev[e];
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(100.0f);
        for (int t = 0; t < 2400 && on() && bulk_c() < 99; t++) s1();
        for (int t = 0; t < boil[b] && on(); t++) s1();
        target(to[a]);
        for (int t = 0; t < hold[h] && on(); t++) s1();
        target(100.0f);
        const float w1 = water_kg(), c1 = bulk_c();
        int d = -1, after = 0; float left = -1;
        for (int t = 0; t < 12000 && on() && after < 400; t++) { s1(); if (left < 0 && G->spent) left = water_kg(); if (!wet()) { if (d < 0) d = t; after++; } }
        run_s(30);
        line("%s kg=%.1f to=%.0f ev=%.1f boil=%d hold=%d gap=%.2f hc=%.0f now=%.2f bulk=%.0f over=%.2f left_at_spent=%.2f dry=%d", K[k].name, (double)kg[m], (double)to[a], (double)ev[e], boil[b], hold[h], (double)SN[s][0], (double)SN[s][1], (double)w1, (double)c1, (double)over_max, (double)left, d);
    }
}
int main(int argc, char **argv)
{
    static const struct { const char *n; void (*f)(void); } GS[] = {{"wander", g_wander}, {"cycle", g_cycle}, {"longempty", g_long_empty}, {"big", g_big}, {"contact", g_contact}, {"restart", g_restart},
        {"topup", g_topup}, {"hold", g_hold}, {"assume", g_assume}, {"volts", g_volts}, {"bead", g_bead}, {"early", g_early}, {"simmer", g_simmer}, {"trace", g_trace}, {"keep", g_keep}, {"swing", g_swing}, {"hard", g_hard}, {"altitude", g_altitude}, {"speed", g_speed}, {"reads", g_reads}, {"noise", g_noise}, {"addfood", s_read_offfood}, {"ice", g_ice}, {"glass", g_glass}, {"move", g_move}, {"boilstop", g_boilstop}, {"noest", g_noest}, {"alone", g_alone}, {"keepwarm", g_keepwarm}};
    if (argc < 5) return 2;
    GRP = argv[1];
    PLATE = strcmp(argv[2], "plate") == 0;
    SHARD = atoi(argv[3]);
    OF = atoi(argv[4]);
    for (int i = 0; i < 6 && i + 5 < argc; i++) TA[i] = (float)atof(argv[i + 5]);
    UnityBegin("rev");
    for (unsigned i = 0; i < sizeof GS / sizeof *GS; i++) if (strcmp(GS[i].n, GRP) == 0) UnityDefaultTestRun(GS[i].f, GRP, 0);
    return UnityEnd();
}
