/* 1.5 kg emptied, or swapped for a cold empty pan, off for o s, at a fixed time or water temperature: swap2 <ring|plate> */
#define main unused_main
#include "dry_pan_sweep.c"
#undef main
int main(int c, char **v)
{
    int at[40]; for (int i = 0; i < 40; i++) at[i] = 240 + 20 * i; static const int none = 0; static const int off[] = {0, 5, 9};
    PLATE = v[1][0] == 'p'; OF = 1; GRP = "swap3"; (void)none;
    for (int a = 0; a < 40; a++) for (int o = 0; o < 3; o++) for (int cold = 0; cold < 2; cold++) for (int k = (a + o) % 4; k < KINDS; k += 4) for (int s = (k + a) % 5; s < SENSORS; s += 5) {
        if (cold && !o) continue;
        IDX++; knobs(); DRIFT_A = DRIFT_P = DRIFT_SLOPE = 0;
        pan(k, 1.5f, SN[s][0], SN[s][1], 0.92f, 1800.0f);
        begin(100.0f);
        go(at[a]);
        if (o) { set_stage(0); go(off[o]); }
        set_water(0); if (cold) set_pan_c(25);
        set_stage(1800); clear_peaks();
        go(900); run_s(30);
        line("%s at=%d off=%d cold=%d gap=%.2f hc=%.0f", K[k].name, at[a], off[o], cold, SN[s][0], SN[s][1]);
    }
    return 0;
}
