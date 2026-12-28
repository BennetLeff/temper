/* The repository's two pan models (plate_pan_sim.h: glass solved in r and z; ring_pan_sim.h: study 08's lines) behind one interface for Python.
 * cc -O3 -march=native -ffast-math -shared -fPIC sim.c -o sim.so
 * Added here, plate model only: air under the glass follows the coil's current with a lag; spare probes in the glass: temperature at each depth
 * and radius; a guard heater on the underside (zero heat flux); heat made in the under-glass parts by the coil's field. */
#include "plate_pan_sim.h"
#include "ring_pan_sim.h"
#define NMAX 256
typedef struct { plate_pan_t P; ring_pan_t R; ring_pan_kind_t RKK; int M; double cav0, coilx, cavtau, lag;
  int zhf_on; double zhf_rg, zhf_h, zhf_c, zhf_tg, zhf_ts, zhf_pmax, zhf_err, zhf_ind, zhf_int, zhf_p; } pan_t;
static pan_t A[NMAX], *q_;
#define P q_->P
#define R q_->R
#define RKK q_->RKK
#define M q_->M
#define cav0 q_->cav0
#define coilx q_->coilx
#define cavtau q_->cavtau
#define zhf_on q_->zhf_on
#define zhf_rg q_->zhf_rg
#define zhf_h q_->zhf_h
#define zhf_c q_->zhf_c
#define zhf_tg q_->zhf_tg
#define zhf_ts q_->zhf_ts
#define zhf_pmax q_->zhf_pmax
#define zhf_err q_->zhf_err
#define zhf_ind q_->zhf_ind
#define zhf_int q_->zhf_int
#define zhf_p q_->zhf_p

/* zero-heat-flux head: metal guard disc radius rg pressed on the underside through h_tim, heated to follow the sensor's face */
void s_init(int id, int model, const double *k, const double *a, unsigned seed)
{   q_ = &A[id]; /* k: R th k rhoc wall_h wall_th eps ; a: eta stage water oil gap dished h_c h_b h_foam g_back cav_rise prof t0 lagmul cavtau */
    plate_kind_t pk = {"x", k[0], k[1], k[2], k[3], k[4], k[5], k[6]}; M = model;
    q_->lag = a[13]; cavtau = a[14]; cav0 = a[10]; coilx = 0; g_cavtau = 1e9;
    plate_pan_init(&P, &pk, a[12]); P.eta = a[0]; P.stage_w = a[1]; P.water_kg = a[2]; P.oil_kg = a[3]; P.gap_mm = a[4]; P.dished = (int)a[5];
    P.h_c = a[6]; P.h_b = a[7]; P.h_foam = a[8]; P.g_back = a[9]; P.cav_rise = 0; P.prof = (int)a[11]; P.rng = seed; plate_pan_profile(&P);
    RKK = (ring_pan_kind_t){"x", (float)k[0], (float)(k[2]*k[1]), (float)(k[3]*k[1]), (float)k[6], (float)k[4], (float)(k[3]*k[5])};
    ring_pan_init(&R, &RKK, (float)a[12]); R.sensor = RP_FLAT; R.flat_gap_mm = (float)a[4]; R.gap_mm = fminf((float)a[4], 0.5f); R.coil_tau_s = 300.f;
    R.eta = (float)a[0]; R.stage_w = (float)a[1]; R.water_kg = (float)a[2]; R.oil_kg = (float)a[3]; R.rng = seed; zhf_on = 0;
}
void s_set(int id, int what, double v)
{   q_ = &A[id];
    if (what == 0) { P.gap_mm = v; R.flat_gap_mm = (float)v; R.gap_mm = fminf((float)v, .5f); }
    if (what == 1) { P.water_kg = v; R.water_kg = (float)v; }
    if (what == 2) { P.oil_kg = v; R.oil_kg = (float)v; }
    if (what == 3) { ring_pan_food(&R); P.food_c = R.food_c = (float)(v * 3500.0); P.t_food = R.t_food = 5.0; if (v <= 0) P.food_c = R.food_c = 0; }
    if (what == 4) { P.t_bulk = v; R.t_bulk = (float)v; }
    if (what == 5) { for (int i = 0; i < MP_NR; i++) P.tp[i] = v; for (int i = 0; i < MP_NW; i++) P.tw[i] = v; for (int i = 0; i < RP_N; i++) R.t[i] = (float)v; }
}
void s_zhf(int id, double rg_mm, double h, double c, double pmax, double err, double ind)
{ q_ = &A[id]; zhf_on = 1; zhf_rg = rg_mm * 1e-3; zhf_h = h; zhf_c = c; zhf_pmax = pmax; zhf_err = err; zhf_ind = ind; zhf_tg = zhf_ts = P.ts; zhf_int = 0; }
static void zhf_step(double dt)
{   /* called after the glass step: takes back what the foam/air took under the guard, and puts in what the guard gives */
    const double drg = 0.005, dz = 0.00025 * g_glass_mm, kg = 1.6, cg = 2.08e6 * g_cg, cav = 25.0 + P.cav_rise * (1.0 - exp(-P.t_s / g_cavtau));
    double qg = 0;
    for (int j = 0; j < MP_GR; j++) {
        const double lo = j * drg, r = (j + 0.5) * drg, a = MP_PI * ((j + 1.0) * (j + 1.0) - (double)j * j) * drg * drg;
        const double f = lo + drg <= zhf_rg ? 1.0 : (lo >= zhf_rg ? 0.0 : (zhf_rg * zhf_rg - lo * lo) / ((lo + drg) * (lo + drg) - lo * lo));
        if (f <= 0) continue;
        const double t = P.tg[MP_GZ - 1][j], hb = r < 0.015 ? P.h_foam : P.h_b, old = (t - cav) / (0.5 * dz / kg + 1.0 / hb), nw = (t - zhf_tg) / (0.5 * dz / kg + 1.0 / zhf_h);
        P.tg[MP_GZ - 1][j] = t + dt * f * a * (old - nw) / (cg * a * dz); qg += f * a * nw;
    }
    /* the sensor, 40 mJ/K, sits in the guard's middle: its face on the glass, its back and leads at the guard's temperature */
    const double gc = P.h_c * 20e-6, face = P.tg[MP_GZ - 1][0], gb = 4e-3, w = 1.0 / 0.04;
    const double ss = (gc * face + gb * zhf_tg + zhf_ind * 0.02 * P.p_w / 1800.0) / (gc + gb); zhf_ts = ss + (zhf_ts - ss) * exp(-dt * (gc + gb) * w);
    const double e = zhf_ts + zhf_err - zhf_tg; double p = 1.0 * e + zhf_int; zhf_int = fmin(fmax(zhf_int + dt * 0.05 * e, 0.0), zhf_pmax); p = fmin(fmax(p, 0.0), zhf_pmax); zhf_p = p;
    const double ag = MP_PI * zhf_rg * zhf_rg;
    zhf_tg += dt * (p + qg + zhf_ind * P.p_w / 1800.0 - 8.0 * ag * (zhf_tg - cav) + gb * (zhf_ts - zhf_tg)) / zhf_c;
}
static void step1(double pct, double secs)
{
    g_lag = (float)q_->lag;
    const double dt = 0.02; int n = (int)(secs / dt + 0.5);
    for (int i = 0; i < n; i++) {
        if (M == 0) {
            const double x = fmin(P.p_w / 1800.0, 1.0); coilx += dt * (sqrt(x) * cav0 - coilx) / cavtau; g_cavtau = 1e-9; P.cav_rise = coilx;
            plate_pan_step(&P, pct, dt); if (zhf_on) zhf_step(dt);
        } else ring_pan_step(&R, (float)pct);
    }
    if (P.water_kg > 0 && P.water_kg < .002) P.water_kg = 0; if (R.water_kg > 0 && R.water_kg < .002f) R.water_kg = 0;
}
/* out: middle, hottest, heat-weighted mean, area mean, bulk, flat sensor, bead, air/coil, watts into stage, water kg, zhf sensor, zhf guard W, middle glass top */
static void get1(double *o)
{
    if (M == 0) {
        double em = 0, am = 0, ar = 0; for (int i = 0; i < MP_NR; i++) { em += P.q[i] * P.tp[i]; am += (2*i+1) * P.tp[i]; ar += 2*i+1; }
        o[0]=P.tp[0]; o[1]=mp_hottest(&P); o[2]=em; o[3]=am/ar; o[4]=P.t_bulk; o[5]=P.ts; o[6]=P.tbead; o[7]=25+P.cav_rise; o[8]=P.p_w; o[9]=P.water_kg; o[10]=zhf_ts; o[11]=zhf_p; o[12]=P.tg[0][0];
    } else {
        double em = 0, am = 0, ar = 0; for (int i = 0; i < RP_N; i++) { em += R.heat[i] * R.t[i]; am += R.area[i] * R.t[i]; ar += R.area[i]; }
        o[0]=R.t[0]; o[1]=ring_pan_hottest(&R); o[2]=em; o[3]=am/ar; o[4]=R.t_bulk; o[5]=R.t_flat; o[6]=R.t_bead; o[7]=25+50*R.coil_x; o[8]=R.p_w; o[9]=R.water_kg; o[10]=o[11]=o[12]=0;
    }
}
double s_glass(int id, int z, int j) { q_ = &A[id]; return P.tg[z][j]; }
void s_run(int n, const double *pct, double secs, double *o) { for (int i = 0; i < n; i++) { q_ = &A[i]; step1(pct[i], secs); get1(o + 13 * i); } }
void s_read(int n, double *o) { for (int i = 0; i < n; i++) { q_ = &A[i]; get1(o + 13 * i); } }
