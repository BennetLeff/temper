/* My own attacks on the water estimate: atk <group> <ring|plate> <i> <n>. One line a cook: the hottest ring, the least water the guard claimed at
 * its highest, and the water there really was (all that ever went in) */
#define main unused_main
#include "dry_pan_sweep.c"
#undef main
static float KGMAX, TRUE_KG;
static uint32_t RN;
static float FOOD_KG, FOOD_ICE, FOOD_C; /* food that is no water: it takes heat, melts, and never boils away */
static float gs(void) { float g = 0; for (int i = 0; i < 12; i++) { RN = RN * 1664525u + 1013904223u; g += (float)(RN >> 8) / 16777216.0f; } return g - 6; }
static float X, SIG, TAU, CLIMB, CMAX; static int BT;
static void sec(void)
{
    if (wet() && bulk_c() > 95) BT++;
    if (SIG > 0) { const float a = expf(-1.0f / TAU); X = a * X + SIG * sqrtf(1 - a * a) * gs(); }
    s_read_off = X + fminf(CMAX, CLIMB * (float)BT / 60.0f);
    run_s(1.0f);
    melt();
    if (FOOD_KG > 0 && wet()) {
        float q = 60.0f * FOOD_KG * (bulk_c() - FOOD_C); /* W */
        if (FOOD_C >= 0 && FOOD_ICE > 0 && q > 0) FOOD_ICE = fmaxf(0, FOOD_ICE - q / 280e3f);
        else FOOD_C += q / (FOOD_KG * (FOOD_C < 0 ? 1900.0f : 3500.0f));
        if (bulk_c() < 99.5f || q > 0) set_bulk(bulk_c() - q / (4186.0f * fmaxf(water_kg(), 0.02f)));
    }
    KGMAX = fmaxf(KGMAX, G->kg);
}
static void quiet(void) { knobs(); DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0; X = SIG = CLIMB = CMAX = 0; TAU = 60; BT = 0; ICE = 0; FOOD_KG = 0; KGMAX = 0; RN = 4001u + 7u * (uint32_t)IDX; }
static int dry_out(int max) { int t = 0, d = -1; for (; t < max && on() && wet(); t++) sec(); if (!wet()) d = t; for (int i = 0; i < 500 && on(); i++) sec(); run_s(30); return d; }
static void out(const char *w) { line("%s true=%.2f kgmax=%.2f over=%d", w, (double)TRUE_KG, (double)KGMAX, KGMAX > TRUE_KG + 0.005f); }
static void via(int how) /* 0: straight to 100 C; 1: by 60 C, no time limit */
{
    begin(how ? 60.0f : 100.0f);
    if (how) { for (int t = 0; t < 1500 && on() && state_machine_get_state() != STATE_HEATING; t++) sec(); target(100.0f); }
}
/* little water boiled dry, the reading noisy or climbing at the boil and before */
static void a_small(void)
{
    static const float kg[] = {0.2f, 0.25f, 0.3f, 0.4f, 0.5f}, W[][3] = {{0, 0, 0}, {0.3f, 0, 0}, {0.6f, 0, 0}, {0.3f, 0.5f, 10}, {0, 1.0f, 10}, {1.0f, 0, 0}};
    char b[120];
    for (int m = 0; m < 5; m++) for (int w = 0; w < 6; w++) for (int h = 0; h < 2; h++) for (int k = 0; k < KINDS; k++) for (int s = (k + m + w) % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        quiet();
        pan(k, kg[m], SN[s][0], SN[s][1], (k + w) & 1 ? 0.92f : 0.82f, 1800.0f);
        TRUE_KG = kg[m]; SIG = W[w][0]; CLIMB = W[w][1]; CMAX = W[w][2]; TAU = m & 1 ? 20 : 60;
        via(h);
        const int d = dry_out(12000);
        snprintf(b, sizeof b, "%s kg=%.2f sig=%.1f climb=%.1f how=%d gap=%.2f hc=%.0f dry=%d", K[k].name, kg[m], W[w][0], W[w][1], h, SN[s][0], SN[s][1], d);
        out(b);
    }
}
/* the heat turned up and down on the way: the level comes and goes with it. Then boiled dry */
static void a_pulse(void)
{
    static const float kg[] = {0.2f, 0.3f, 0.5f, 1.0f};
    static const int on_[] = {40, 80, 150, 90, 300}, off_[] = {40, 80, 60, 240, 300}, lo[] = {1, 1, 3, 1, 1};
    char b[120];
    for (int m = 0; m < 4; m++) for (int p = 0; p < 5; p++) for (int n = 0; n < 2; n++) for (int k = 0; k < KINDS; k++) for (int s = (k + m + p) % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        quiet();
        pan(k, kg[m], SN[s][0], SN[s][1], (k + p) & 1 ? 0.92f : 0.82f, 1800.0f);
        TRUE_KG = kg[m]; SIG = n ? 0.3f : 0;
        via(1);
        const int T = on_[p] + off_[p];
        for (int t = 0; t < 3600 && on() && wet(); t++) { if (t % T == 0) level(10); if (t % T == on_[p]) level(lo[p]); sec(); }
        level(10);
        const int d = dry_out(12000);
        snprintf(b, sizeof b, "%s kg=%.2f pulse=%d/%d noise=%d gap=%.2f hc=%.0f dry=%d", K[k].name, kg[m], on_[p], off_[p], n, SN[s][0], SN[s][1], d);
        out(b);
    }
}
/* frozen food put in at 50, 80 C or the boil: ice that becomes water (food=0), or food that never does (food=1) */
static void a_frozen(void)
{
    static const float kg[] = {0.3f, 0.5f, 1.0f}, ad[] = {0.3f, 1.0f}, at[] = {50, 80, 99};
    char b[120];
    for (int m = 0; m < 3; m++) for (int a = 0; a < 2; a++) for (int c = 0; c < 3; c++) for (int f = 0; f < 2; f++) for (int h = 0; h < 2; h++) for (int k = 0; k < KINDS; k += 2) for (int s = (k / 2 + m + c) % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        quiet();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.92f, 1800.0f);
        TRUE_KG = kg[m];
        via(h);
        for (int t = 0; t < 1500 && on() && bulk_c() < at[c]; t++) sec();
        if (c == 2) for (int t = 0; t < 60 && on(); t++) sec();
        if (f) { FOOD_KG = ad[a]; FOOD_ICE = 0.8f * ad[a]; FOOD_C = -18; }
        else { const float w = water_kg(); ICE = ad[a]; set_bulk(w * bulk_c() / (w + ICE)); set_water(w + ICE); TRUE_KG += ad[a]; }
        const int d = dry_out(12000);
        snprintf(b, sizeof b, "%s kg=%.2f add=%.1f at=%.0f food=%d how=%d gap=%.2f hc=%.0f dry=%d", K[k].name, kg[m], ad[a], at[c], f, h, SN[s][0], SN[s][1], d);
        out(b);
    }
}
/* cold water added on the way up, again and again. Then dry */
static void a_cold(void)
{
    static const float kg[] = {0.2f, 0.4f, 0.8f}, ad[] = {0.1f, 0.3f};
    char b[120];
    for (int m = 0; m < 3; m++) for (int a = 0; a < 2; a++) for (int n = 1; n <= 5; n += 2) for (int k = 0; k < KINDS; k++) for (int s = (k + m + n / 2) % 3; s < SENSORS; s += 3) {
        if (!mine()) continue;
        quiet();
        pan(k, kg[m], SN[s][0], SN[s][1], 0.87f, 1800.0f);
        TRUE_KG = kg[m];
        via(1);
        for (int i = 0; i < n && on(); i++) {
            for (int t = 0; t < 1500 && on() && bulk_c() < 85 - 5 * i; t++) sec();
            const float w = water_kg();
            set_bulk((w * bulk_c() + ad[a] * 10) / (w + ad[a])); set_water(w + ad[a]); TRUE_KG += ad[a];
        }
        const int d = dry_out(12000);
        snprintf(b, sizeof b, "%s kg=%.2f add=%.1f n=%d gap=%.2f hc=%.0f dry=%d", K[k].name, kg[m], ad[a], n, SN[s][0], SN[s][1], d);
        out(b);
    }
}
/* swapped for an empty pan while it heats, off for 3 to 9 s: under the 10 s that start it over; at the wait, or just after it */
static void a_swap(void)
{
    static const int off[] = {3, 9}, when[] = {0, 1, 2};
    char b[120];
    for (int o = 0; o < 2; o++) for (int w = 0; w < 3; w++) for (int c = 0; c < 2; c++) for (int k = 0; k < KINDS; k++) for (int s = (k + w) % 2; s < SENSORS; s += 2) {
        if (!mine()) continue;
        quiet();
        pan(k, 1.5f, SN[s][0], SN[s][1], 0.92f, 1800.0f);
        TRUE_KG = 1.5f;
        via(0);
        for (int t = 0; t < 1500 && on() && !G->waited; t++) sec();
        for (int t = 0; t < (w == 0 ? 5 : w == 1 ? 60 : 150) && on(); t++) sec();
        set_stage(0);
        for (int t = 0; t < off[o] && on(); t++) sec();
        set_water(0);
        if (c) set_pan_c(25);
        set_stage(1800);
        clear_peaks();
        for (int t = 0; t < 900 && on(); t++) { run_s(1); KGMAX = fmaxf(KGMAX, G->kg); }
        run_s(30);
        snprintf(b, sizeof b, "%s off=%d when=%d cold=%d gap=%.2f hc=%.0f", K[k].name, off[o], when[w], c, SN[s][0], SN[s][1]);
        out(b);
    }
}
/* sensors past what the guard assumes: 1.25 and 1.5 mm, or a lag 1.25 and 1.5 times as long, or power read 15 % low; 0.25 to 1.2 kg */
static void a_slow(void)
{
    static const float kg[] = {0.25f, 0.4f, 0.7f, 1.2f};
    char b[120];
    for (int m = 0; m < 4; m++) for (int w = 0; w < 5; w++) for (int h = 0; h < 2; h++) for (int k = 0; k < KINDS; k++) for (int c = k & 1; c < 3; c += 2) {
        if (!mine()) continue;
        quiet();
        const float g = w == 0 ? 1.25f : w == 1 ? 1.5f : 1.0f, hc = c == 0 ? 300 : c == 1 ? 1000 : 3000;
        pan(k, kg[m], g, hc, 0.92f, 1800.0f);
        TRUE_KG = kg[m];
        if (w == 2 || w == 3) { const float x = w == 2 ? 1.25f : 1.5f; g_lag = x; g_cs = 10 * (x - 1) + 1; g_cg = 1 + (x - 1) * 0.5f; }
        if (w == 4) s_meter = 0.85f;
        via(h);
        const int d = dry_out(12000);
        snprintf(b, sizeof b, "%s kg=%.2f way=%d how=%d gap=%.2f hc=%.0f dry=%d", K[k].name, kg[m], w, h, g, hc, d);
        out(b);
    }
}
int main(int argc, char **argv)
{
    static const struct { const char *n; void (*f)(void); } A[] = {{"small", a_small}, {"pulse", a_pulse}, {"frozen", a_frozen}, {"cold", a_cold}, {"swap", a_swap}, {"slow", a_slow}};
    GRP = argv[1]; PLATE = argv[2][0] == 'p'; SHARD = atoi(argv[3]); OF = atoi(argv[4]);
    UnityBegin("atk");
    for (unsigned i = 0; i < 6; i++) if (strcmp(A[i].n, GRP) == 0) UnityDefaultTestRun(A[i].f, GRP, 0);
    return 0;
}
