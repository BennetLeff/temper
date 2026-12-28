#include <stdlib.h>
/* The 640 full-power cooks of test_full_power(), one line each: diag <ring|plate> */
#define main unused_main
#include "test_dry_pan.c"
#undef main
int main(int argc, char **argv)
{
    static const float kg[] = {1.5f, 2.0f, 3.0f, 6.0f};
    static const int k_of[] = {0, 3, 6, 8, 9, 11, 13, 15};
    PLATE = argc > 1 && argv[1][0] == 'p';
    for (int m = 0; m < 4; m++) for (int i = 0; i < 8; i++) for (int s = 0; s < SENSORS; s++) {
        pan(k_of[i], kg[m], 0.0f, s, 0.87f, 1800.0f);
        R.odd = 0.0f;
        { unsigned z = (unsigned)atoi(getenv("SEED")); Q.rng += 1000u * z; R.rng += 1000u * z; } start();
        int full = 0, boil = 0, spent = 0, waits = 0, t;
        float spent_bulk = 0, spent_kg = 0, spent_dry = 0, spent_flat = 0, spent_j = 0, spent_back = 0, j = 0, spent_in = 0, spent_y = 0, w0 = 0;
        for (t = 1; t < 2690 && heating_state() && boil == 0; t++) {
            run_s(1.0f);
            j += drawn_w();
            const pan_dry_guard_t *g = pan_control_dry_guard();
            if (full == 0 && LOADED() && MOST_W() >= 1800.0f) full = t;
            if (g->wait_s > 0 && w0 == 0) waits++;
            w0 = g->wait_s;
            if (SPENT() && !spent) { spent = t; spent_bulk = bulk_c(); spent_kg = g->kg; spent_flat = g->flat; spent_j = g->steam_j; spent_back = g->back_j; spent_in = j; spent_y = g->y[10];
                spent_dry = fmaxf(g->kg, PDG_LOAD_KG) * 2.257e6f; }
            if (bulk_c() >= 99.0f) boil = t;
        }
        const pan_dry_guard_t *g = pan_control_dry_guard();
        const bool ok = full > 0 && full <= KNOWN(FULL_S)[m + 1] && boil > 0 && !spent;
        printf("%s %s | %-18s kg=%.1f gap=%.2f hc=%4.0f | full=%d boil=%d end=%d state=%d dead=%d restarts=%d waits=%d | spent=%d bulk=%.1f read=%.1f known_kg=%.3f flat=%.0f steam=%.0fkJ of %.0f back=%.0fkJ heat_in=%.0fkJ | end_bulk=%.1f most=%.0f\n",
            ok ? "ok  " : "MISS", PLATE ? "plate" : "ring", K[k_of[i]].name, (double)kg[m], (double)S[s][0], (double)S[s][1], full, boil, t, (int)state_machine_get_state(), DEAD(), RESTARTS(), waits,
            spent, (double)spent_bulk, (double)spent_y, (double)spent_kg, (double)spent_flat, (double)spent_j / 1e3, (double)spent_dry / 1e3, (double)spent_back / 1e3, (double)spent_in / 1e3, (double)bulk_c(), (double)g->most_w);
    }
    return 0;
}
