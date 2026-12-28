/* sim.c unchanged, plus: each cook's glass has its own thickness and heat capacity (so the estimator's glass is not the simulator's), and the mean pan temperature in a 12 mm radius spot. */
#include "sim.c"
static double mmA[NMAX], cgA[NMAX];
void s_props(int id, double mm, double cg) { mmA[id] = mm; cgA[id] = cg; }
void s_run2(int n, const double *pct, double secs, double *o) { for (int i = 0; i < n; i++) { q_ = &A[i]; if (mmA[i] > 0) { g_glass_mm = mmA[i]; g_cg = cgA[i]; } step1(pct[i], secs); get1(o + 13 * i); } }
#undef R
double s_spot(int id) { q_ = &A[id]; double s = 0, a = 0; const double dr = P.k.R / MP_NR; for (int i = 0; i < MP_NR && (i + .5) * dr < .012; i++) { s += (2 * i + 1) * P.tp[i]; a += 2 * i + 1; } return s / a; }
