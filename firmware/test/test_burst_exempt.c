/* The checks that time their own heat get the loop's wish, never a slow burst (slow_burst.h). pan_control.c is part of this file, so its state can be
 * asked at each call. One short cook: under 1 s. */
#include "../components/control/slow_burst.h"
static float spy_step(slow_burst_t *b, float dt, float ask, float most, float drew);
static void spy_follow(slow_burst_t *b, float ask);
#define slow_burst_step spy_step
#define slow_burst_follow spy_follow
#include "../main/pan_control.c"
#undef slow_burst_step
#undef slow_burst_follow
#define s_rim rig_rim /* pan_control.c has one too */
#include "sprung_cooker_rig.h"
#undef s_rim
void setUp(void) {}
void tearDown(void) {}
static int S_n, F_cc, F_soon, F_proof, W_cc, W_soon, W_proof, N_dip, W_dip, W_cap;

static bool cc(void) { return s_loop.cc.state != CC_NORMAL; }
static bool soon(void) { return pan_heat_watch_soon(&s_watch); }
static bool proving(void) { return s_proof.state == PROOF_CHECKING && s_proof.warm; }
static float spy_step(slow_burst_t *b, float dt, float ask, float most, float drew)
{
    S_n++; W_cc += cc(); W_soon += soon(); W_proof += proving();
    if (s_watch.state == PHW_DIP) { N_dip++; W_dip += most > 0.0f; } /* the test wants the pan without power */
    W_cap += most > proof_cap_w(pan_control_reading_c()) + 1.0f;      /* the unproven sensor's limit goes in as a limit */
    return slow_burst_step(b, dt, ask, most, drew);
}
static void spy_follow(slow_burst_t *b, float ask) { F_cc += cc(); F_soon += soon(); F_proof += proving(); slow_burst_follow(b, ask); }
static void test_checks_get_no_bursts(void)
{
    rig_new(1, 0.0f, 0.0f); /* empty, so it heats fast */
    P.h_c = 2000.0f; P.gap_mm = 0.0f; P.stage_w = 1750.0f; P.bead_err_k = 0.0f;
    rig_power_up();
    rig_start(200.0f);
    run_s(900.0f);
    P.h_c = 20.0f; P.gap_mm = 5.0f; /* the pan is lifted off the sensor: the contact check */
    run_s(120.0f);
    printf("bursts allowed %d times; kept out: contact %d, frozen reading %d, proof %d; let in by mistake: %d, %d, %d; in %d steps of the test %d with heat allowed, %d over the unproven limit\n", S_n, F_cc, F_soon, F_proof, W_cc, W_soon, W_proof, N_dip, W_dip, W_cap);
    TEST_ASSERT_TRUE(S_n > 100 && F_cc > 0 && F_soon > 0 && F_proof > 0 && N_dip > 0); /* each was there */
    TEST_ASSERT_EQUAL_INT(0, W_cc + W_soon + W_proof + W_dip + W_cap);
}
int main(void) { UnityBegin("test_burst_exempt.c"); RUN_TEST(test_checks_get_no_bursts); return UnityEnd(); }
