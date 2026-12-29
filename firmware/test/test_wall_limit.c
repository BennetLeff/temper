/* The person's limit of the wall current (n21_set_wall_cap) on the real binding and the modelled board s59. */
#define main binding_tests_main
#include "test_n21_binding.c"
#undef main

/* The most the plug sees in 6 s of asking for everything: the bridge's side by the model, and the 24 V supply. */
static double most_a(n21_config_t c, double ohm, double volts, float cap, bool set, n21_telemetry_t *t)
{
    fake_reset(true);
    s59_pan(ohm);
    F.vbus_peak = (float)(volts * 1.41421356);
    assert(bind_commissioned(c));
    const n21_config_t was = B.cfg; /* before the limit is set, or a limit written into it would go unseen */
    if (set) n21_set_wall_cap(&B, cap);
    run_ms(200);
    power_set_level(100);
    run_ms(6000);
    n21_telemetry(&B, t);
    assert(!memcmp(&was, &B.cfg, sizeof was)); /* no trip and no other limit moved */
    return F.wall_max + ADAPTER_W / volts;
}
static void test_it_holds(void)
{
    static const double OHM[] = {2.0, 3.6, 5.0, 7.0}, V[] = {108, 120, 127};
    static const float CAP[] = {12, 10, 8};
    n21_telemetry_t t;
    for (int v = 0; v < 3; v++) for (int k = 0; k < 4; k++) {
        const double free_a = most_a(s59_cfg(), OHM[k], V[v], 0, false, &t);
        assert(F.gate && t.fault == N21_FAULT_NONE);
        printf("%3.0f V, %.1f ohm: %.2f A without;", V[v], OHM[k], free_a);
        for (int i = 0; i < 3; i++) {
            const double a = most_a(s59_cfg(), OHM[k], V[v], CAP[i], true, &t);
            printf(" %.0f A: %.2f (%.0f W)", (double)CAP[i], a, (double)t.last_half.est.p_inv_w);
            assert(F.gate && t.fault == N21_FAULT_NONE && a <= CAP[i] && a <= free_a + 0.02);
            if (free_a > CAP[i] + 0.5) assert(a > 0.88 * CAP[i]); /* and gives nearly all of it */
        }
        printf("\n");
    }
}
static void test_it_never_raises(void)
{
    n21_telemetry_t t;
    const double was = most_a(s59_cfg(), 3.6, 120, 0, false, &t);
    assert(NEAR(most_a(s59_cfg(), 3.6, 120, 15, true, &t), was, 0.02));
    assert(NEAR(most_a(s59_cfg(), 3.6, 120, 40, true, &t), was, 0.02));
    assert(NEAR(most_a(s59_cfg(), 3.6, 120, INFINITY, true, &t), was, 0.02));
    static const float BAD[] = {NAN, -1, 0, 1, -INFINITY};
    for (int k = 0; k < 5; k++) assert(most_a(s59_cfg(), 3.6, 120, BAD[k], true, &t) <= N21_WALL_CAP_MIN_A && F.gate);
    n21_config_t c = commissioned_cfg(); /* the board as it first sees mains: 13.5 A */
    c.freq.f_max_hz = 60000;
    n21_config_power_s59(&c);
    const double old = most_a(c, 3.6, 120, 0, false, &t);
    assert(old < 14.1 && NEAR(most_a(c, 3.6, 120, 15, true, &t), old, 0.02));
}
/* Turned down under a running stage it is held too, and a new start of the board begins without one. */
static void test_while_it_runs(void)
{
    n21_telemetry_t t;
    (void)most_a(s59_cfg(), 3.6, 120, 0, false, &t);
    n21_set_wall_cap(&B, 8);
    run_ms(2000);
    F.wall_max = 0;
    run_ms(3000);
    n21_telemetry(&B, &t);
    assert(F.gate && t.fault == N21_FAULT_NONE && F.wall_max > 6 && F.wall_max + ADAPTER_W / 120 <= 8);
    assert(bind_commissioned(s59_cfg()) && !isfinite(B.wall_cap_a));
}
int main(void)
{
    test_it_holds();
    test_it_never_raises();
    test_while_it_runs();
    printf("wall limit: ok\n");
    return 0;
}
