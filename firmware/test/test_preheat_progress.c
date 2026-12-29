/* The 45 min preheat limit, with TEMPER_BENCH_PREHEAT_BY_PROGRESS off (today) and on, on the ring pan. The flat sensor in the flat
 * build, C1 in the sprung one. Built three times (CMakeLists.txt). Model only. */
#include "sprung_cooker_rig.h"
#include "../components/control/bench_cooker.h"
#include "goals.h"

/* Cooks stopped before their setting today (goals.h): by the switch off, on, and on with the sprung sensor. Only a new one fails. */
#if !CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS
#define KNOWN_W "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define KNOWN_B "......x..." /* chance: 27 of 400 such cooks are stopped too early with the slow bursts, 24 without */
#define KNOWN_O "x..x..xx.xx.xxxxxxx..x..x..x.." /* 14 of them by the dry-pan guard, which takes oil for water (OPEN.md R13) */
#elif !CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
#define KNOWN_W ".......x...................x.....x..x..." /* chance: 3 by PROBE OPEN, 1 at 66 minutes. The first ten were not stopped */
#define KNOWN_B "......x..." /* chance: 27 of 400 such cooks are stopped too early with the slow bursts, 24 without */
#define KNOWN_O "x..x..xx.xx.xxxxxxx..x..x..x.." /* by the dry-pan guard, as above */
#else
#define KNOWN_W "x.x...xx...................x...xx...x..." /* chance, see show() */
#define KNOWN_B ""
#define KNOWN_O ""
#define KNOWN_H "....xx...."
#endif

void setUp(void) {}
void tearDown(void) {}

#define ON CONFIG_TEMPER_BENCH_PREHEAT_BY_PROGRESS
enum { LIMIT_S = 45 * 60 };

static void pan(int kind, float oil_kg, float water_kg, float stage_w, int variant)
{
    rig_new(kind, oil_kg, water_kg);
#if !CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    P.sensor = RP_FLAT;
    P.flat_gap_mm = variant & 1 ? 0.25f : 0.0f;
#endif
    P.rng = 11u + 7919u * (uint32_t)variant;
    P.bead_err_k = variant & 1 ? 5.0f : -5.0f;
    P.h_c = variant & 1 ? 888.0f : 6000.0f;
    P.stage_w = stage_w;
}

typedef struct { int n, stopped, reached; float off_s; goal_t goal; } sum_t; /* goal: gets to its setting */

/* Two hours, or until it stops. */
static void cook(sum_t *r, float target)
{
    rig_power_up();
    rig_start(target);
    float off = 0.0f;
    for (int s = 0; s < 7200 && heating_state(); s++) {
        run_s(1.0f);
        const bool pre = state_machine_get_state() == STATE_PREHEAT;
        off = pre && s > LIMIT_S && P.p_w <= 0.0f ? off + 1.0f : 0.0f;
        r->off_s = fmaxf(r->off_s, off);
        if (state_machine_get_state() == STATE_HEATING) break;
    }
    r->n++;
    r->stopped += !heating_state();
    goal_case(&r->goal, state_machine_get_state() == STATE_HEATING);
    if (!heating_state()) printf("  %s, water %.1f oil %.1f kg: fault %d at %.0f min, reading %.0f C, bead %.0f C\n", P.k->name, (double)P.water_kg, (double)P.oil_kg, (int)state_machine_get_fault(), (double)s_ms / 60000.0, (double)s_smp.t_c, (double)s_rim);
    r->reached += state_machine_get_state() == STATE_HEATING;
}

static void show(const char *what, const sum_t *r, const char *known)
{
    printf("%-44s: %d cooks of up to 2 h, stopped %d, reached its setting %d, longest pause %.0f s\n", what, r->n, r->stopped, r->reached, (double)r->off_s);
    /* no worse than now. Oil at 400 W with the flat sensor was within this until the dry-pan guard: 7 of 30 now, each on the list */
    if (ON && (CONFIG_TEMPER_BENCH_SPRUNG_MAX_C || strstr(what, "oil") == NULL)) TEST_ASSERT_TRUE(r->stopped * 100 <= r->n * (CONFIG_TEMPER_BENCH_SPRUNG_MAX_C && strstr(what, "650 W") != NULL ? 30 : 20));
    /* 30: of 300 such cooks with other seeds the sprung range stops 65 (68 before its holds were made quieter). Of 40, more than 12 are then stopped by chance
     * in about 6 %, and were it really 45 %, that would show in 96 %. Ten cooks said little: 1 of them was stopped, or 3 */
    goal_end(&r->goal, what, known);
}

static void test_big_pans_go_on(void)
{
    sum_t w = {0}, b = {0}, o = {0};
    for (int k = 0; k < RP_KINDS; k++) for (int v = 0; v < 8; v++) {
        pan(k, 0.0f, 6.0f, 650.0f, v);
        P.rng += 7919u * (uint32_t)(8 * k); /* each its own noise: the readings alone stop some */
        cook(&w, 100.0f);
    }
    for (int k = 0; k < RP_KINDS; k++) for (int v = 0; v < 2; v++) {
        pan(k, 0.0f, 2.0f, 1750.0f, v);
        P.water_kg = 5.0f;
        cook(&b, 100.0f);
        for (int kg = 2; kg <= 4; kg++) {
            pan(k, (float)kg, 0.0f, 400.0f, v);
            cook(&o, 100.0f);
        }
    }
    show("6 kg of water at 650 W, set to 100 C", &w, KNOWN_W);
    show("5 kg of water at 1750 W, set to 100 C", &b, KNOWN_B);
    show("2 to 4 kg of oil at 400 W, set to 100 C", &o, KNOWN_O);
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    sum_t h = {0};
    for (int k = 0; k < RP_KINDS; k++) for (int v = 0; v < 2; v++) {
        pan(k, 0.0f, 5.0f, 1750.0f, v);
        cook(&h, 130.0f);
    }
    show("5 kg of water at 1750 W, set to 130 C", &h, KNOWN_H);
#endif
}

/* The reading stops (the bead goes on), or the pan stops taking heat: the last heat is at 45:00, whatever the switch says. */
static void test_no_answer_is_stopped_as_fast(void)
{
    static const int before[] = {1500, 300, 60, 20, 5};
    for (int dead = 0; dead < 2; dead++) {
        float last_heat = 0.0f, fault = 0.0f;
        int n = 0, went_on = 0;
        for (int k = 0; k < RP_KINDS; k++) for (int at = 0; at < 5; at++) for (int v = 0; v < 2; v++) {
            pan(k, 0.0f, 6.0f, 650.0f, v);
            rig_power_up();
            rig_start(100.0f);
            bool counts = true;
            float t = 0.0f, asked = 0.0f;
            for (; t < 5400.0f && heating_state(); t += 0.1f) {
                if (t >= (float)(LIMIT_S - before[at])) {
                    if (dead) P.stage_w = 0.0f;
                    else if (!P.stuck) {
                        P.stuck = true;
                        P.stuck_at = P.t_el;
                    }
                }
                run_s(0.1f);
                if (t < (float)LIMIT_S && state_machine_get_state() != STATE_PREHEAT) { /* at its setting: no limit, today either */
                    counts = false;
                    break;
                }
                if (mock_sm_get_power_level() > 0u) asked = t;
            }
            if (!counts) continue;
            n++;
            went_on += asked > (float)LIMIT_S + 1.5f;
            last_heat = fmaxf(last_heat, asked);
            fault = fmaxf(fault, t);
        }
        printf("%s 25 min to 5 s before the limit: %d cooks, power asked for after 45:00 in %d, last at %+.1f s, ended at %+.1f s\n", dead ? "pan stops taking heat" : "reading stops",
               n, went_on, (double)(last_heat - (float)LIMIT_S), (double)(fault - (float)LIMIT_S));
        TEST_ASSERT_EQUAL_INT(0, went_on);
    }
}

int main(void)
{
    UnityBegin("test_preheat_progress.c");
    printf("switch %s, setting up to %d C\n", ON ? "on" : "off", (int)COOK_MAX_TARGET_C);
    RUN_TEST(test_big_pans_go_on);
    RUN_TEST(test_no_answer_is_stopped_as_fast);
    return UnityEnd();
}
