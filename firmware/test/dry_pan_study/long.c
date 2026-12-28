#define main unused_main
#include "test_dry_pan.c"
#undef main
int main(int argc, char **argv)
{
    static const float kg[] = {1.5f, 2.0f, 3.0f, 4.0f, 6.0f};
    PLATE = argc > 1 && argv[1][0] == 'p';
    for (int m = 0; m < 5; m++) for (int k = 0; k < KINDS; k += 3) for (int s = 0; s < SENSORS; s++) {
        pan(k, kg[m], 0.0f, s, 0.87f, 1800.0f); R.odd = 0.0f; start();
        int boil = 0, t, hi = 0, h90 = 0, n = 0; float lo = 200, e = 0;
        for (t = 1; t < 6000 && heating_state(); t++) { run_s(1.0f);
            if (!boil && bulk_c() >= 99.0f) boil = t;
            if (boil && t <= boil + 1800) { n++; hi += bulk_c() >= 98.0f; h90 += bulk_c() >= 90.0f; lo = fminf(lo, bulk_c()); e += drawn_w(); }
            if (boil && t > boil + 1800) break; }
        printf("L %.1f boil=%d ran=%d hi98=%d hi90=%d lo=%.1f w=%.0f left=%.2f st=%d\n", (double)kg[m], boil, n, hi, h90, (double)lo, n ? (double)(e / n) : 0.0, (double)water_kg(), heating_state());
    }
    return 0;
}
