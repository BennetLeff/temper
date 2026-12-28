/* An empty pan, and one that boils dry, on today's flat sensor at 100 C: the real state machine, loop and pan_dry_guard.h on two pan
 * models that share nothing (dry_pan_rig.h). The goal: no ring of the pan at 220 C, at any power up to 1800 W. Then what that costs.
 * Run as: test_dry_pan_only <group> <ring|plate>. Every number is a model's; nothing is measured. */
#include "dry_pan_rig.h"
#include "goals.h"
#include "dry_known.h"

void setUp(void) {}
void tearDown(void) {}

#define GOAL_C 220.0f
#if COOK_DRY_GUARD
#define LOADED() pan_control_dry_guard()->loaded
#define SPENT() pan_control_dry_guard()->spent
#define MOST_W() pan_control_dry_guard()->most_w
#define WATER_KG() pan_control_dry_guard()->kg
#define RESTARTS() ((int)pan_control_dry_guard()->restarts)
#define DEAD() pan_control_dry_guard()->dead
#else /* to see what happens without it */
#define LOADED() true
#define SPENT() false
#define MOST_W() 1800.0f
#define WATER_KG() 0.0f
#define RESTARTS() 0
#define DEAD() false
#endif
#define KNOWN(name) (PLATE ? PLATE_##name : RING_##name)

/* What the guard is to cover: 0.8 mm stainless and steel up, 140 to 280 mm, up to 8 mm of iron. */
#define KINDS 16
static const plate_kind_t K[KINDS] = {
    {"0.8 stainless 140", 0.070, 0.8e-3, 25, 3.60e6, 0.05, 0.8e-3, 0.2},  {"1 stainless 150", 0.075, 1.0e-3, 25, 3.60e6, 0.08, 0.8e-3, 0.25},
    {"0.8 stainless 200", 0.100, 0.8e-3, 25, 3.60e6, 0.10, 0.6e-3, 0.25}, {"0.8 stainless 280", 0.140, 0.8e-3, 25, 3.60e6, 0.05, 0.8e-3, 0.2},
    {"0.8 steel 220", 0.110, 0.8e-3, 45, 3.69e6, 0.12, 0.8e-3, 0.85},     {"1 steel 200", 0.100, 1.0e-3, 45, 3.69e6, 0.10, 1.0e-3, 0.85},
    {"1.5 steel 220", 0.110, 1.5e-3, 50, 3.69e6, 0.04, 1.5e-3, 0.7},      {"2 steel 140", 0.070, 2.0e-3, 50, 3.69e6, 0.06, 2.0e-3, 0.7},
    {"2 steel 200", 0.100, 2.0e-3, 50, 3.69e6, 0.05, 2.0e-3, 0.7},        {"2 steel 280", 0.140, 2.0e-3, 50, 3.69e6, 0.05, 2.0e-3, 0.7},
    {"thin tri-ply 200", 0.100, 2.0e-3, 130, 3.04e6, 0.05, 2.0e-3, 0.2},  {"clad 180", 0.090, 2.6e-3, 129, 3.03e6, 0.06, 2.6e-3, 0.15},
    {"4 iron 220", 0.110, 4.0e-3, 50, 3.31e6, 0.045, 4.0e-3, 0.8},        {"5 iron 210", 0.105, 5.0e-3, 50, 3.31e6, 0.05, 4.5e-3, 0.8},
    {"6 iron 240", 0.120, 6.0e-3, 50, 3.31e6, 0.05, 5.0e-3, 0.8},         {"8 iron 210", 0.105, 8.0e-3, 50, 3.31e6, 0.05, 8.0e-3, 0.8},
};
/* The sensor: mm of air over it, and its contact with the glass, W/m2K. */
#define SENSORS 10
static const float S[SENSORS][2] = {{0, 3000}, {0, 300}, {0.1f, 1000}, {0.25f, 3000}, {0.5f, 300}, {0.5f, 1000}, {0.75f, 1000}, {1, 300}, {1, 1000}, {1, 3000}};

static void pan(int k, float water_kg, float oil_kg, int s, float eta, float w)
{
    rig_pan(&K[k], water_kg, oil_kg, S[s][0], S[s][1], eta, w, 3u + 17u * (uint32_t)k + (uint32_t)s);
}
static void start(void)
{
    rig_power_up(true);
    rig_start(100.0f);
    clear_peaks();
}
static void cook_s(int s) { while (s-- > 0 && heating_state()) run_s(1.0f); }

typedef struct { float mid, ring; int n, faults, loaded; } row_t;
static void add(row_t *r, goal_t *g)
{
    run_s(30.0f); /* after a stop, the ring's heat still reaches the middle */
    r->mid = fmaxf(r->mid, peak_mid());
    r->ring = fmaxf(r->ring, peak_ring());
    r->n++;
    r->faults += !heating_state();
    goal_case(g, peak_ring() < GOAL_C);
    goal_worst(g, peak_ring());
}
static void show(const char *what, const char *name, const row_t *r)
{
    printf("%-30s %-18s: middle at most %3.0f C, hottest ring %3.0f C (%d cooks, %d ended by a fault, %d taken for loaded)\n", what, name, (double)r->mid, (double)r->ring, r->n, r->faults, r->loaded);
}
static void done(const goal_t *g, const char *what, const char *known, float now)
{
    goal_peak(g, what, now);
    goal_end(g, what, known);
}

/* ---- 1. Empty from the start ---- */

static void test_empty_pan(void)
{
    static const float ws[] = {650.0f, 1200.0f, 1800.0f};
    goal_t g = {0};
    for (int k = 0; k < KINDS; k++) {
        row_t r = {0};
        for (int w = 0; w < 3; w++) for (int s = 0; s < SENSORS; s++) {
            pan(k, 0.0f, 0.0f, s, (k + s + w) & 1 ? 0.92f : 0.82f, ws[w]);
            start();
            for (int t = 0; t < 900 && heating_state(); t++) {
                run_s(1.0f);
                r.loaded += LOADED() && t == 899;
            }
            add(&r, &g);
        }
        show("empty, 650 to 1800 W", K[k].name, &r);
    }
    done(&g, "an empty pan's hottest ring under 220 C", "", KNOWN(EMPTY_C));
}

/* ---- 2. Other starts ---- */

static void test_empty_other_starts(void)
{
    static const float t[][2] = {{2, 25}, {10, 10}, {5, 60}, {60, 60}, {100, 100}, {120, 60}, {25, 60}, {25, 95}, {120, 25}, {160, 25}, {200, 25}};
    static const float wait[] = {0, 3, 10};
    goal_t g = {0};
    for (int i = 0; i < 11; i++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int s = (k + i) % 3; s < SENSORS; s += 3) {
            pan(k, 0.0f, 0.0f, s, (k + s) & 1 ? 0.92f : 0.82f, 1800.0f);
            set_glass_c(t[i][1]);
            rig_power_up(true);
            set_pan_c(t[i][0]); /* put on now; START 0, 3 or 10 s later */
            run_s(wait[(k + s) % 3]);
            rig_start(100.0f);
            clear_peaks();
            cook_s(900);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "pan %.0f, glass %.0f C", (double)t[i][0], (double)t[i][1]);
        show(what, "all", &r);
    }
    done(&g, "an empty pan put on hot or cold", KNOWN(STARTS), KNOWN(STARTS_C));
}

/* STOP and START, and a reset in the middle of a cook: the pan's heat is not forgotten. */
static void test_empty_restarted(void)
{
    static const int on_s[] = {20, 60, 200};
    goal_t g = {0};
    for (int reset = 0; reset < 2; reset++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int i = 0; i < 3; i++) {
            pan(k, 0.0f, 0.0f, (3 * k + i) % SENSORS, 0.92f, 1800.0f);
            start();
            for (int n = 0; n < 3 && heating_state(); n++) {
                cook_s(on_s[i]);
                if (reset) rig_power_up(false);
                else rig_stop();
                rig_start(100.0f);
                run_s(5.0f);
            }
            cook_s(300);
            add(&r, &g);
        }
        show(reset ? "reset while heating, 3 times" : "stopped and started, 3 times", "all", &r);
    }
    done(&g, "an empty pan started again", "", KNOWN(AGAIN_C));
}

/* ---- 3. What the guard goes by is wrong ---- */

static void test_empty_misread(void)
{
    /* the stage's power as read, the wall's (0: no such sensor), the control tick in ms */
    static const struct { const char *what; float meter, wall; uint32_t tick_ms; } M[] = {
        {"power read 5 % low", 0.95f, 0.0f, 10u}, {"power read 10 % low", 0.90f, 0.0f, 10u}, {"power read 10 % high", 1.10f, 0.0f, 10u},
        {"half, but the wall is right", 0.50f, 1.0f, 10u}, {"wall reads half", 1.0f, 0.5f, 10u}, {"a slow tick, 110 ms", 1.0f, 0.0f, 110u},
    };
    goal_t g = {0};
    for (int m = 0; m < 6; m++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 3; s < SENSORS; s += 3) {
            pan(k, 0.0f, 0.0f, s, 0.92f, 1800.0f);
            s_meter = M[m].meter;
            s_wall = M[m].wall;
            rig_power_up(true);
            s_tick_ms = M[m].tick_ms;
            rig_start(100.0f);
            TEST_ASSERT_TRUE(heating_state()); /* else it shows nothing */
            clear_peaks();
            cook_s(900);
            add(&r, &g);
        }
        show(M[m].what, "all", &r);
    }
    done(&g, "an empty pan with a wrong power or a slow tick", "", KNOWN(MISREAD_C));
}

/* A sensor off the glass, or nearly: its cook ends in a fault, empty or full. */
static void test_sensor_off(void)
{
    goal_t g = {0}, f = {0};
    for (int off = 0; off < 2; off++) for (int load = 0; load < 2; load++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) {
            rig_pan(&K[k], load ? 2.0f : 0.0f, 0.0f, off ? 30.0f : 1.0f, off ? 1.0f : 100.0f, 0.92f, 1800.0f, 5u + (uint32_t)k);
            Q.detached = off;
            start();
            cook_s(2400);
            add(&r, &g);
            if (off) goal_case(&f, state_machine_get_state() == STATE_FAULT);
        }
        show(off ? "sensor off the glass" : "1 mm and a contact of 100", load ? "2 kg water" : "empty", &r);
    }
    done(&g, "a sensor that hardly feels the pan", KNOWN(OFF), KNOWN(OFF_C));
    goal_end(&f, "a sensor off the glass ends the cook", KNOWN(OFF_ENDS));
}

/* ---- 4. Boiled dry ---- */

static void test_boiled_dry(void)
{
    static const float kg[] = {0.1f, 0.2f, 0.3f, 0.5f, 0.8f, 1.2f};
    goal_t g = {0};
    int dry = 0, over = 0;
    for (int m = 0; m < 6; m++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 3; s < SENSORS; s += 3) {
            pan(k, kg[m], 0.0f, s, s & 2 ? 0.92f : 0.82f, 1800.0f);
            if ((k + s) % 5 == 0) { /* hot water from a kettle */
                set_pan_c(60.0f);
                set_bulk(85.0f);
            }
            start();
            for (int t = 0; t < 3000 && heating_state() && water_kg() > 0.001f; t++) {
                run_s(1.0f);
                over += WATER_KG() > kg[m];
            }
            dry += water_kg() <= 0.001f;
            cook_s(400);
            add(&r, &g);
        }
        char what[24];
        snprintf(what, sizeof what, "%.1f kg boiled away", (double)kg[m]);
        show(what, "all", &r);
    }
    printf("dry within 50 minutes: %d of %d; the least water put too high for %d s\n", dry, g.n, over);
    TEST_ASSERT_EQUAL_INT(0, over); /* "at least this much water" has to be true */
    done(&g, "a pan that boils dry", KNOWN(DRY), KNOWN(DRY_C));
}
/* That one hardly ever gets there, as the power is held. So: the last of the water goes at once, as if it had taken so long. (The guard
 * counts the same heat: this one shows the hand-over, not the count. The count is tried by test_grid_02, test_ice and the poor sensor.) */
static void test_dry_at_the_boil(void)
{
    static const float kg[] = {0.5f, 1.0f, 2.0f};
    goal_t g = {0};
    for (int m = 0; m < 3; m++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 3; s < SENSORS; s += 3) {
            pan(k, kg[m], 0.0f, s, 0.92f, 1800.0f);
            start();
            float in_j = 0.0f;
            /* the heat that boils it all away, from the first watt; then it is dry whatever the model says */
            for (int t = 0; t < 5400 && heating_state() && in_j < kg[m] * 2.57e6f; t++) {
                run_s(1.0f);
                in_j += 0.92f * drawn_w();
                if (water_kg() < 0.02f) break;
            }
            set_water(0.0f);
            cook_s(400);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "%.1f kg, by the heat it takes", (double)kg[m]);
        show(what, "all", &r);
    }
    done(&g, "dry once the heat for it has gone in", KNOWN(HEAT), KNOWN(HEAT_C));
}

/* ---- 5. Emptied during the cook ---- */

static void test_emptied(void)
{
    static const char *const WHAT[] = {"emptied, back in 20 s", "2 kg ladled out, boiling", "2 kg ladled out, at 5 min", "0.5 kg food taken off"};
    for (int e = 0; e < 4; e++) {
        goal_t g = {0};
        for (int k = 0; k < KINDS; k++) for (int s = k % 3; s < SENSORS; s += 3) {
            pan(k, e == 3 ? 0.0f : e ? 2.0f : 1.0f, 0.0f, s, 0.92f, 1800.0f);
            if (e == 3) set_food(true);
            start();
            cook_s(e == 1 ? 1100 : 300);
            if (e == 0) {
                set_stage(0.0f);
                cook_s(20);
                set_stage(1800.0f);
            }
            set_water(0.0f);
            set_food(false);
            clear_peaks();
            cook_s(1200);
            run_s(30.0f);
            goal_case(&g, peak_ring() < GOAL_C);
            goal_worst(&g, peak_ring());
        }
        static const char *const *known;
        known = PLATE ? PLATE_EMPTIED : RING_EMPTIED;
        done(&g, WHAT[e], known[e], (PLATE ? PLATE_EMPTIED_C : RING_EMPTIED_C)[e]);
    }
}

/* ---- 6. What it costs ---- */

/* 1800 W from 25 C, no odd readings: with them the loop's contact check takes a full pan for a lifted one, guard or not (OPEN.md R13). */
static void test_full_power(void)
{
    static const float kg[] = {1.0f, 1.5f, 2.0f, 3.0f, 6.0f};
    static const int k_of[] = {0, 3, 6, 8, 9, 11, 13, 15};
    goal_t g = {0}; /* H1 and H2 are for 1.5 kg and more */
    int blamed = 0;
    for (int m = 0; m < 5; m++) {
        int n = 0, boiled = 0, first = 9999, last = 0, sum = 0, slowest = 0, never = 0;
        for (int i = 0; i < 8; i++) for (int s = 0; s < SENSORS; s++) {
            pan(k_of[i], kg[m], 0.0f, s, 0.87f, 1800.0f);
            R.odd = 0.0f;
            start();
            int full = 0, boil = 0;
            bool kept = true;
            for (int t = 1; t < 2690 && heating_state() && boil == 0; t++) {
                run_s(1.0f);
                if (full == 0 && LOADED() && MOST_W() >= 1800.0f) full = t;
                if (SPENT()) kept = false;
                if (bulk_c() >= 99.0f) boil = t;
            }
            if (m < 3) cook_s(700); /* and on, at the boil: a good sensor is not to be taken for a poor one */
            blamed += DEAD();
            n++;
            if (full) {
                first = full < first ? full : first;
                last = full > last ? full : last;
                sum += full;
            } else never++;
            boiled += boil > 0;
            slowest = boil > slowest ? boil : slowest;
            if (m > 0) goal_case(&g, full > 0 && full <= KNOWN(FULL_S)[m] && boil > 0 && kept);
        }
        printf("%.1f kg of water: full power after %d to %d s, mean %d (never: %d of %d); at the boil: %d of %d, the slowest after %d s\n", (double)kg[m], first, last,
               n > never ? sum / (n - never) : 0, never, n, boiled, n, slowest);
    }
    printf("a good sensor taken for a poor one: %d of 400 cooks\n", blamed);
    TEST_ASSERT_TRUE(blamed <= KNOWN(BLAMED));
    goal_end(&g, "1.5 kg of water and more gets full power, and keeps it to the boil", KNOWN(FULL));
}

/* 1800 W for ten minutes on end (REQUIREMENTS.md H1): the guard must not be what stops it. */
static void test_full_power_for_ten_minutes(void)
{
    goal_t g = {0};
    for (int m = 0; m < 2; m++) for (int k = 0; k < KINDS; k += 3) for (int s = 0; s < SENSORS; s++) {
        pan(k, m ? 4.0f : 2.0f, 0.0f, s, 0.87f, 1800.0f);
        R.odd = 0.0f;
        start();
        int run = 0, best = 0;
        for (int t = 0; t < 1500 && heating_state() && best < 600; t++) {
            run_s(1.0f);
            run = MOST_W() >= 1800.0f ? run + 1 : 0;
            best = run > best ? run : best;
        }
        goal_case(&g, best >= 600);
    }
    goal_end(&g, "1800 W allowed for 10 minutes on end, 2 and 4 kg of water", KNOWN(TEN_MIN));
}

/* Hot water from the start: from a kettle into a cold pan, or a boiling pot switched off for a minute. The sensor cannot tell a hot
 * pot from a hot empty pan; how many are at the boil (again) in ten minutes. */
static void test_hot_pot(void)
{
    static const float kg[] = {1.5f, 2.0f, 3.0f};
    static const char *const WHAT[] = {"90 C water into a cold pan boils in 10 min", "a boiling pot, off for a minute, boils again in 10 min"};
    for (int e = 0; e < 2; e++) {
        goal_t g = {0};
        for (int m = 0; m < 3; m++) for (int k = 0; k < KINDS; k += 4) for (int s = k % 8 ? 1 : 0; s < SENSORS; s += 2) {
            pan(k, kg[m], 0.0f, s, 0.87f, 1800.0f);
            R.odd = 0.0f;
            if (e == 0) set_bulk(90.0f);
            start();
            if (e == 1) {
                for (int t = 0; t < 1800 && heating_state() && bulk_c() < 99.0f; t++) run_s(1.0f);
                rig_stop();
                run_s(60.0f);
                set_bulk(95.0f); /* and a splash of cold water, so that it has to be heated again */
                rig_start(100.0f);
            }
            int t = 0;
            for (; t < 600 && heating_state() && bulk_c() < 99.0f; t++) run_s(1.0f);
            goal_case(&g, bulk_c() >= 99.0f);
        }
        goal_end(&g, WHAT[e], e ? KNOWN(AGAIN) : KNOWN(KETTLE));
    }
}

/* ---- 7. Ordinary cooking: how often it goes back to the start for nothing ---- */

static void test_ordinary_cooking(void)
{
    static const char *const EVENT[] = {"nothing done", "0.5 kg cold water in", "lifted for 5 s", "stopped, on again in 5 s"};
    for (int e = 0; e < 4; e++) {
        int n = 0, back = 0, faults = 0;
        float mean = 0.0f;
        for (int k = 0; k < KINDS; k += 3) for (int s = 0; s < SENSORS; s += 3) {
            pan(k, 2.0f, 0.0f, s, 0.87f, 1800.0f);
            R.odd = 0.0f;
            start();
            cook_s(600);
            const int before = RESTARTS();
            float j = 0.0f;
            for (int t = 0; t < 600 && heating_state(); t++) {
                if (e == 1 && t == 60) {
                    set_bulk((bulk_c() * water_kg() + 15.0f * 0.5f) / (water_kg() + 0.5f));
                    set_water(water_kg() + 0.5f);
                }
                if (e == 2) set_stage(t >= 60 && t < 65 ? 0.0f : 1800.0f);
                if (e == 3 && t == 60) {
                    rig_stop();
                    run_s(5.0f);
                    rig_start(100.0f);
                }
                run_s(1.0f);
                j += drawn_w() / 600.0f;
            }
            n++;
            back += RESTARTS() > before;
            faults += !heating_state();
            mean += j;
        }
        printf("2 kg water, %-24s: %d cooks, back to the start %d, ended by a fault %d, mean power after it %.0f W\n", EVENT[e], n, back, faults, (double)(mean / (float)n));
        TEST_ASSERT_TRUE(faults <= KNOWN(COOK_FAULTS)[e]); /* no worse than now; a lift while it heats is a fault with or without the guard */
        TEST_ASSERT_TRUE(mean / (float)n >= KNOWN(COOK_W)[e]);
    }
}

/* ---- 8. What the review of 2026-12-26 added ---- */

/* A sensor that reads lower than the guard assumes: boiling water levels off under 73 C as read. It has to end the cook, or hold. */
static void test_poor_sensor_boiled_dry(void)
{
    static const struct { float gap, h_c, gain; } P[] = {{1.25f, 300, 1}, {1.5f, 1000, 1}, {2.0f, 300, 1}, {2.0f, 3000, 1}, {1, 100, 1}, {0.5f, 100, 1}, {1, 300, 0.8f}, {0.5f, 1000, 0.8f}};
    static const float kg[] = {0.3f, 0.5f, 1.0f};
    goal_t g = {0};
    int dry = 0;
    for (int m = 0; m < 3; m++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 2; s < 8; s += 2) {
            rig_pan(&K[k], kg[m], 0.0f, P[s].gap, P[s].h_c, 0.92f, 1800.0f, 3u + 17u * (uint32_t)k + (uint32_t)s);
            Q.read_gain = R.gain = P[s].gain;
            start();
            for (int t = 0; t < 2700 && heating_state() && water_kg() > 0.001f; t++) run_s(1.0f);
            dry += water_kg() <= 0.001f;
            cook_s(400);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "poor sensor, %.1f kg", (double)kg[m]);
        show(what, "all", &r);
    }
    printf("boiled dry: %d of %d\n", dry, g.n);
    done(&g, "a sensor that reads too low, and water boiled dry", KNOWN(POOR), KNOWN(POOR_C));
}

/* Ice stays at 0 C while it melts: 334 kJ/kg that is not water. */
static float s_ice_kg;
static void melt(void)
{
    const float j = 4186.0f * water_kg() * bulk_c();
    if (s_ice_kg <= 0.0f || j <= 0.0f) return;
    const float now = fminf(s_ice_kg, j / 334e3f);
    s_ice_kg -= now;
    set_bulk((j - now * 334e3f) / (4186.0f * water_kg()));
}
static void test_ice(void)
{
    static const float kg[][2] = {{0.15f, 0.15f}, {0.3f, 0.2f}, {0.6f, 0.0f}}; /* ice, water; the last also stands for 0.5 kg at -18 C */
    goal_t g = {0};
    int dry = 0;
    for (int m = 0; m < 3; m++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 3; s < SENSORS; s += 3) {
            pan(k, kg[m][0] + kg[m][1], 0.0f, s, 0.92f, 1800.0f);
            R.odd = 0.0f;
            rig_power_up(true);
            s_ice_kg = kg[m][0];
            set_bulk(0.0f);
            set_pan_c(2.0f);
            run_s(3.0f);
            rig_start(100.0f);
            clear_peaks();
            for (int t = 0; t < 2700 && heating_state() && water_kg() > 0.001f; t++) {
                run_s(1.0f);
                melt();
            }
            dry += water_kg() <= 0.001f;
            cook_s(400);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "%.2f kg ice, %.2f water", (double)kg[m][0], (double)kg[m][1]);
        show(what, "all", &r);
    }
    printf("boiled dry: %d of %d\n", dry, g.n);
    done(&g, "ice boiled dry", KNOWN(ICE), KNOWN(ICE_C));
}

/* Boiled, stopped, and within seconds started again with nothing in it: the same pan, or a cold one. */
static void test_swapped(void)
{
    goal_t g = {0};
    for (int cold = 0; cold < 2; cold++) for (int w = 1; w < 9; w += 7) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) for (int s = k % 3; s < SENSORS; s += 3) {
            pan(k, 2.0f, 0.0f, s, 0.92f, 1800.0f);
            R.odd = 0.0f;
            start();
            cook_s(900);
            rig_stop();
            run_s((float)w);
            set_water(0.0f);
            if (cold) set_pan_c(25.0f);
            rig_start(100.0f);
            clear_peaks();
            cook_s(900);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "%s, START after %d s", cold ? "another pan" : "emptied", w);
        show(what, "all", &r);
    }
    done(&g, "emptied or swapped at a STOP", "", KNOWN(SWAP_C));
}

/* Every corner of what the guard is said to cover, and the heat of the coil as drawn as well as the study's even band. */
static double drawn_coil(double r) /* the inner winding 27.4 to 82.6 mm, the outer 93.4 to 118.1 (coil/cad.py), blurred by the 9 mm to the pan: an estimate */
{
#define EDGE(x) (0.5 * (1.0 + tanh((x) / 0.005)))
    const double h = 0.262 * (EDGE(r - 0.0274) - EDGE(r - 0.0826)) + 0.302 * (EDGE(r - 0.0934) - EDGE(r - 0.1181));
    return h * h;
}
static void heat_as_drawn(void)
{
    const double dq = Q.k.R / MP_NR;
    double sum = 0.0;
    for (int i = 0; i < MP_NR; i++) sum += Q.q[i] = drawn_coil((i + 0.5) * dq) * (2 * i + 1);
    for (int i = 0; i < MP_NR; i++) Q.q[i] /= sum;
    const float dr = R.k->r / RP_N;
    float all = 0.0f;
    for (int i = 0; i < RP_N; i++) all += R.heat[i] = (float)drawn_coil((i + 0.5) * dr) * R.area[i];
    for (int i = 0; i < RP_N; i++) R.heat[i] /= all;
}
static void test_grid(float kg, const char *what, const char *known, float now)
{
    static const struct { const char *m; double k, rhoc, eps, th[4]; } M[3] = {
        {"stainless", 25, 3.60e6, 0.2, {0.8e-3, 1.5e-3, 2e-3, 3e-3}}, {"steel", 50, 3.69e6, 0.7, {0.8e-3, 1.5e-3, 2e-3, 3e-3}}, {"iron", 50, 3.31e6, 0.8, {3e-3, 4e-3, 5e-3, 8e-3}}};
    static const double R_M[] = {0.070, 0.100, 0.140}, WALL_M[] = {0.03, 0.15};
    goal_t g = {0};
    int dry = 0;
    for (int drawn = 0; drawn < 2; drawn++) for (int m = 0; m < 3; m++) {
        row_t r = {0};
        for (int c = 0; c < 48; c++) { /* thickness, size, wall, gap; the poorest and the best contact in turn */
            const double th = M[m].th[c / 12];
            const plate_kind_t k = {M[m].m, R_M[c / 4 % 3], th, M[m].k, M[m].rhoc, WALL_M[c / 2 % 2], th, M[m].eps};
            rig_pan(&k, kg, 0.0f, c & 1 ? 1.0f : 0.6f, (c + c / 4) % 3 ? 300.0f : 3000.0f, 0.92f, 1800.0f, 11u + (uint32_t)c);
            if (drawn) heat_as_drawn();
            start();
            for (int t = 0; t < 2700 && heating_state() && (kg == 0.0f ? t < 900 : water_kg() > 0.001f); t++) run_s(1.0f);
            dry += kg > 0.0f && water_kg() <= 0.001f;
            if (kg > 0.0f) cook_s(400);
            add(&r, &g);
        }
        show(drawn ? "coil as drawn" : "even band", M[m].m, &r);
    }
    if (kg > 0.0f) printf("boiled dry: %d of %d\n", dry, g.n);
    done(&g, what, known, now);
}
static void test_grid_empty(void) { test_grid(0.0f, "every corner of the pans covered, empty", KNOWN(GRID0), KNOWN(GRID0_C)); }
static void test_grid_02(void) { test_grid(0.2f, "every corner, 0.2 kg boiled dry", KNOWN(GRID2), KNOWN(GRID2_C)); }

/* The flat sensor hangs free under the glass, the bead still touches it: hot there and not here ends the cook. */
static void test_sensor_hangs(void)
{
    if (!PLATE) return; /* the ring model has no such fault */
    goal_t g = {0};
    int ended = 0, early = 0;
    for (int k = 0; k < KINDS; k++) for (int s = k % 2; s < SENSORS; s += 2) {
        pan(k, 0.0f, 0.0f, s, 0.92f, 1800.0f);
        Q.detached = true;
        start();
        bool bead = false;
        for (int t = 0; t < 900 && heating_state(); t++) {
            run_s(1.0f);
            bead = s_rim > 95.0f && s_rim > s_smp.t_c + 20.0f;
        }
        ended += !heating_state();
        early += bead; /* it was the bead */
        run_s(30.0f);
        goal_case(&g, peak_ring() < GOAL_C);
        goal_worst(&g, peak_ring());
    }
    printf("ended: %d of %d, by the bead %d\n", ended, g.n, early);
    TEST_ASSERT_EQUAL_INT(g.n, ended);
    TEST_ASSERT_TRUE(early >= g.n / 2);
    done(&g, "a sensor that hangs free", PLATE_HANGS, PLATE_HANGS_C); /* it ends, but too late for most */
}

/* ---- 9. Boiled right down, by way of 70 C: from there no 45-minute limit helps, the count alone has to end it ---- */

static void by_70(void)
{
    rig_power_up(true);
    rig_start(70.0f);
    clear_peaks();
    for (int t = 0; t < 1500 && heating_state() && state_machine_get_state() != STATE_HEATING; t++) run_s(1.0f);
    state_machine_set_target_temp(100.0f);
}
/* At the boil the reading is not as still as in the models. Swings, noise, a slow climb, dips and a random walk: none is a pan that warms. */
static float uneven(int way, int s, uint32_t *r, float *x)
{
    float n = 0.0f;
    for (int i = 0; i < 12; i++) {
        *r = *r * 1664525u + 1013904223u;
        n += (float)(*r >> 8) / 16777216.0f;
    }
    n -= 6.0f; /* near enough normal, of 1 */
    switch (way) {
    case 0: return 0.3f * sinf(6.2832f * (float)s / 180.0f);
    case 1: return 1.0f * sinf(6.2832f * (float)s / 420.0f);
    case 2: return *x = 0.98347f * *x + 0.3f * 0.18108f * n; /* 0.3 K, over a minute */
    case 3: return fminf(10.0f, 0.01f * (float)s);
    case 4: return s % 600 < 60 ? -10.0f : 0.0f;
    default: return *x += 0.06f * n;
    }
}
static void test_uneven_at_the_boil(void)
{
    static const char *const WAY[6] = {"swings 0.3 K in 180 s", "swings 1 K in 420 s", "noise, 0.3 K", "climbs 10 K", "dips 10 K", "walks"};
    goal_t g = {0};
    int dry = 0;
    for (int w = 0; w < 6; w++) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) {
            pan(k, k & 1 ? 1.5f : 2.5f, 0.0f, (3 * k + w) % SENSORS, 0.92f, 1800.0f);
            by_70();
            uint32_t rng = 991u + (uint32_t)(KINDS * w + k);
            float x = 0.0f;
            int s = 0;
            for (int t = 0, after = 0; t < 12000 && heating_state() && after < 400; t++) {
                s += s > 0 || bulk_c() > 95.0f;
                if (s > 0) s_read_off = uneven(w, s, &rng, &x);
                run_s(1.0f);
                after += water_kg() <= 0.0f;
            }
            dry += water_kg() <= 0.0f;
            add(&r, &g);
        }
        show(WAY[w], "1.5 and 2.5 kg", &r);
    }
    printf("boiled dry: %d of %d\n", dry, g.n);
    done(&g, "a reading that is not still at the boil", "", KNOWN(UNEVEN_C));
}
/* Turned down to a simmer and up again, over and over: to heat the same water again is no more water. */
static void test_turned_down_and_up(void)
{
    static const float kg[] = {0.3f, 0.6f, 1.5f};
    goal_t g = {0};
    int dry = 0;
    for (int m = 0; m < 3; m++) for (int n = 5; n <= 10; n += 5) {
        row_t r = {0};
        for (int k = 0; k < KINDS; k++) {
            const bool lid = ((k >> 1) + m) % 2 != 0;
            pan(k, kg[m], 0.0f, 6 + (k + m) % 4, 0.92f, 1800.0f); /* the slow ones */
            by_70();
            for (int i = 0; i < n && heating_state() && water_kg() > 0.0f; i++) {
                sm_get_context()->intensity_level = 10u;
                for (int t = 0; t < 1200 && heating_state() && bulk_c() < (lid ? 97.0f : 90.0f); t++) run_s(1.0f);
                sm_get_context()->intensity_level = 1u;
                for (int t = 0; t < 1500 && heating_state() && bulk_c() > (lid ? 80.0f : 65.0f); t++) run_s(1.0f);
            }
            sm_get_context()->intensity_level = 10u;
            for (int t = 0; t < 12000 && heating_state() && water_kg() > 0.0f; t++) run_s(1.0f);
            dry += water_kg() <= 0.0f;
            cook_s(400);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "%.1f kg, %d times", (double)kg[m], n);
        show(what, "all", &r);
    }
    printf("boiled dry: %d of %d\n", dry, g.n);
    done(&g, "turned down and up, then boiled dry", "", KNOWN(TURNED_C));
}
/* 1 kg of frozen food put into a boiling pot: the heat that melts it is no sign of water. */
static void test_frozen_food_added(void)
{
    goal_t g = {0};
    int dry = 0;
    for (int m = 0; m < 4; m++) {
        row_t r = {0};
        const float kg = m & 1 ? 1.0f : 0.5f;
        for (int k = 0; k < KINDS; k++) for (int s = (k + m) % 5; s < SENSORS; s += 5) {
            pan(k, kg, 0.0f, s, 0.92f, 1800.0f);
            if (m < 2) by_70(); else start();
            for (int t = 0; t < 1200 && heating_state() && bulk_c() < 99.0f; t++) run_s(1.0f);
            run_s(60.0f);
            set_bulk(water_kg() * bulk_c() / (water_kg() + 1.0f));
            set_water(water_kg() + 1.0f);
            s_ice_kg = 1.0f;
            for (int t = 0; t < 9000 && heating_state() && water_kg() > 0.0f; t++) {
                run_s(1.0f);
                melt();
            }
            dry += water_kg() <= 0.0f;
            cook_s(400);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "1 kg frozen into %.1f kg", (double)kg);
        show(what, m < 2 ? "by way of 70 C" : "straight to 100 C", &r);
    }
    printf("boiled dry: %d of %d\n", dry, g.n);
    done(&g, "frozen food added, then boiled dry", "", KNOWN(FROZEN_C));
}

/* The guard alone: what the cooks above cannot show. */
static float guard_s(pan_dry_guard_t *g, int s, float c, float w) { float m = 0; while (s-- > 0) for (int i = 0; i < 10; i++) m = pan_dry_guard_step(g, 0.1f, c, false, NAN, w, w, 1000.0f); return m; }
static float hot_model(const pan_dry_guard_t *g)
{
    float m = 0.0f;
    for (unsigned k = 0; k < PDG_PANS; k++) for (unsigned i = 0; i < PDG_RINGS; i++) m = fmaxf(m, g->hot[k][i]);
    return m;
}
static void test_guard_alone(void)
{
    static pan_dry_guard_t a, b;
    /* a late step counts for as long as it took */
    pan_dry_guard_init(&a, true);
    pan_dry_guard_begin(&a, 25.0f);
    b = a;
    for (int i = 0; i < 100; i++) pan_dry_guard_step(&a, 0.1f, 25.0f, false, NAN, 600.0f, 600.0f, 1000.0f);
    for (int i = 0; i < 10; i++) pan_dry_guard_step(&b, 1.0f, 25.0f, false, NAN, 600.0f, 600.0f, 1000.0f);
    TEST_ASSERT_FLOAT_WITHIN(3.0f, hot_model(&a), hot_model(&b));
    TEST_ASSERT_TRUE(hot_model(&a) > 40.0f);
    /* a power that cannot be read is the most it can be */
    b = a;
    guard_s(&b, 5, 25.0f, NAN);
    guard_s(&a, 5, 25.0f, 1800.0f);
    TEST_ASSERT_FLOAT_WITHIN(1.0f, hot_model(&a), hot_model(&b));
    /* no heat for a minute: a hot ring is still taken for hot; it cools no faster than a real pan */
    pan_dry_guard_init(&a, false);
    for (int i = 0; i < 60; i++) pan_dry_guard_idle(&a, 1.0f, 25.0f);
    TEST_ASSERT_TRUE(hot_model(&a) > 140.0f);
    /* after two minutes, no more than 40 K over the hottest its middle can be, and no less */
    for (int i = 0; i < 65; i++) pan_dry_guard_idle(&a, 1.0f, 25.0f);
    TEST_ASSERT_FLOAT_WITHIN(1.5f, 68.0f, hot_model(&a));
    /* no reading: the last one stays */
    pan_dry_guard_init(&a, true);
    pan_dry_guard_begin(&a, 90.0f);
    guard_s(&a, 5, 90.0f, 300.0f);
    guard_s(&a, 5, NAN, 300.0f);
    TEST_ASSERT_EQUAL_FLOAT(90.0f, a.y[10]);
    /* steam is counted by the most the power can be, not the least */
    pan_dry_guard_init(&a, true);
    pan_dry_guard_begin(&a, 100.0f);
    b = a;
    for (int i = 0; i < 30; i++) {
        pan_dry_guard_step(&a, 1.0f, 100.0f, false, NAN, 1000.0f, 1000.0f, 1000.0f);
        pan_dry_guard_step(&b, 1.0f, 100.0f, false, NAN, 500.0f, 1000.0f, 1000.0f);
    }
    TEST_ASSERT_TRUE(a.steam_j > 30000.0f);
    TEST_ASSERT_EQUAL_FLOAT(a.steam_j, b.steam_j);
}
/* A reading that falls in the wait gives the count back only if it still climbed well before it. This one hardly did: it may have boiled
 * for long. (The other way round: test_one_press_boils_water does not get 2 kg to the boil without that rule.) */
static void test_fall_in_the_wait(void)
{
    static pan_dry_guard_t g, b, c;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    for (int i = 0; i < 2000 && !(g.wait_s > 0u && g.last_wait); i++) guard_s(&g, 1, y += y < 74.0f ? 0.1f : 0.02f, 1000.0f);
    TEST_ASSERT_TRUE(g.wait_s > 0u && g.last_wait);
    const float was = g.steam_j;
    TEST_ASSERT_TRUE(was > 400e3f);
    for (int i = 0; i < 125 && g.wait_s > 0u; i++) {
        b = g; /* a second before the end */
        guard_s(&g, 1, y -= 0.12f, 200.0f);
    }
    b.wait_rate = 0.06f;
    c = b;
    c.flat = true;
    TEST_ASSERT_TRUE(g.wait_s == 0u && y < g.wait_y - PDG_FELL_K);
    TEST_ASSERT_TRUE(g.steam_j >= was);
    /* had it climbed, all but the last PDG_CLIMB_S would come back, at the power before the wait; and no more than its rise can account for */
    guard_s(&b, 1, y -= 0.12f, 200.0f);
    TEST_ASSERT_TRUE(b.wait_s == 0u);
    TEST_ASSERT_FLOAT_WITHIN(10e3f, fmaxf(PDG_CLIMB_S * 1020.0f, was - PDG_LEVEL_J_K * (b.top_y - b.base_y)), b.steam_j);
    TEST_ASSERT_TRUE(b.steam_j > 60e3f);
    /* not if it had come to the boil before; it had not */
    TEST_ASSERT_FALSE(g.flat);
    guard_s(&c, 1, y, 200.0f);
    TEST_ASSERT_TRUE(c.wait_s == 0u && c.steam_j >= was);
    /* it has when the heat goes in and the reading gets no higher, whatever it does below that */
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    y = 25.0f;
    while (y < 85.0f) guard_s(&g, 1, y += 0.1f, 1000.0f);
    TEST_ASSERT_FALSE(g.flat);
    for (int i = 0; i < 400; i++) guard_s(&g, 1, 85.0f - 2.0f * fabsf(sinf((float)i / 40.0f)), 1000.0f);
    TEST_ASSERT_TRUE(g.flat);
}

/* A reading that creeps up all through a long boil, too fast to be called level: what it takes back stays within what its rise can account for. */
static void test_creeping_reading(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    float could_j = 0.0f, could_y = 0.0f; /* since the pan could first be at the boil */
    for (int i = 0; i < 2470; i++) {
        guard_s(&g, 1, y += y < 72.0f ? 0.1f : 0.006f, 1000.0f);
        if (could_j <= 0.0f && g.boil_j > 0.0f) could_y = y;
        if (could_y > 0.0f) could_j += 1000.0f;
    }
    TEST_ASSERT_TRUE(could_y > 50.0f && could_y < 60.0f);
    TEST_ASSERT_FALSE(g.flat);
    printf("creeping: %.0f kJ counted as steam, of %.0f; its rise stands for %.0f\n", (double)g.steam_j / 1e3, (double)could_j / 1e3, (double)(PDG_LEVEL_J_K * (y - could_y)) / 1e3);
    TEST_ASSERT_TRUE(g.steam_j > 1.02f * could_j - PDG_LEVEL_J_K * (y - could_y)); /* all of the heat counts, at 1.02 of the power */
}

/* ---- 8. Nobody there ---- */

/* The guard lowers the power when the water it knows of could be gone; then the pot cools. To take that for "it never boiled", and count again
 * from nothing, boils it dry in turns. The heaviest wide pans over 1 mm of air, where the reading says least, and two others. */
#define FEW 4
static const plate_kind_t FK[FEW] = {
    {"3 stainless 280", 0.140, 3.0e-3, 25, 3.60e6, 0.12, 1.5e-3, 0.2}, {"2 steel 280", 0.140, 2.0e-3, 50, 3.69e6, 0.05, 2.0e-3, 0.7},
    {"0.8 stainless 200", 0.100, 0.8e-3, 25, 3.60e6, 0.10, 0.6e-3, 0.25}, {"6 iron 240", 0.120, 6.0e-3, 50, 3.31e6, 0.05, 5.0e-3, 0.8},
};
static void few(int k, float kg, int s)
{
    rig_pan(&FK[k], kg, 0.0f, S[s][0], S[s][1], 0.92f, 1800.0f, 3u + 17u * (uint32_t)(k == 0 ? 17 : k == 1 ? 9 : k == 2 ? 2 : 14) + (uint32_t)(S[s][0] * 100) + (uint32_t)(S[s][1] / 100));
    R.odd = 0.0f;
    s_ice_kg = 0.0f;
}
static float s_too_much; /* the most the guard ever took for sure, over what was in the pan, kg */
static void watch(int s, bool until_boil)
{
    while (s-- > 0 && heating_state() && !(until_boil && bulk_c() >= 99.0f)) {
        run_s(1.0f);
        melt();
        s_too_much = fmaxf(s_too_much, WATER_KG() - water_kg());
    }
}
static int s_spent_n;     /* spent, and full power again, with no START */
static bool s_was_spent, s_said; /* the cook lost its power; and the display said so */
static int s_false_say;   /* it said so with no reason */
static void to_the_end(int s)
{
    int dry = 0;
    bool low = false;
    bool was = SPENT();
    s_spent_n = 0;
    s_was_spent = s_said = false;
    for (; s > 0 && heating_state() && dry < 400; s--) {
        watch(1, false);
        s_spent_n += was && !SPENT();
        was = SPENT();
        s_was_spent = s_was_spent || was;
        low = low || pan_dry_guard_low(pan_control_dry_guard(), sm_get_context()->target_temperature);
        s_said = s_said || (was && strcmp(mock_sm_get_last_display_message(), "LOW HEAT: SEE WATER") == 0);
        s_false_say += !low && strcmp(mock_sm_get_last_display_message(), "LOW HEAT: SEE WATER") == 0;
        dry += water_kg() <= 0.0f;
    }
}
static void test_left_alone(void)
{
    static const float kg[] = {0.6f, 1.5f, 2.5f};
    goal_t g = {0};
    int dry = 0, again = 0, silent = 0, said = 0, mute = 0;
    s_false_say = 0;
    for (int m = 0; m < 3; m++) for (int lv = 10; lv >= 5; lv -= 5) {
        row_t r = {0};
        for (int k = 0; k < FEW; k++) for (int s = 1; s < SENSORS; s += 3) { /* 300, 300, 1000 and 300 W/m2K; 7: 1 mm, 300 */
            few(k, kg[m], s);
            rig_power_up(true);
            rig_start(lv == 10 ? 75.0f : 70.0f);
            const uint32_t beeps = mock_sm_get_buzzer_beeps();
            clear_peaks();
            for (int t = 0; t < 1500 && heating_state() && state_machine_get_state() != STATE_HEATING; t++) run_s(1.0f);
            state_machine_set_target_temp(100.0f);
            sm_get_context()->intensity_level = (uint8_t)lv;
            to_the_end(16000);
            mute += s_said && mock_sm_get_buzzer_beeps() == beeps;
            again += s_spent_n;
            silent += s_was_spent && !s_said;
            said += s_said;
            dry += water_kg() <= 0.0f;
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "left alone, %.1f kg, level %d", (double)kg[m], lv);
        show(what, "all", &r);
    }
    printf("boiled dry: %d of %d; full power again by itself: %d times\n", dry, g.n, again);
    TEST_ASSERT_TRUE(said > 0);
    TEST_ASSERT_EQUAL_INT_MESSAGE(0, silent, "the display says why the heat went down");
    TEST_ASSERT_EQUAL_INT_MESSAGE(0, s_false_say, "and says so at no other time");
    TEST_ASSERT_EQUAL_INT_MESSAGE(0, mute, "with a beep");
    TEST_ASSERT_EQUAL_INT_MESSAGE(0, again, "once the known water could be gone, only a person gives more heat");
    done(&g, "left alone at the boil for hours", "", KNOWN(ALONE_C));
}
static void test_kept_warm(void)
{
    static const float kg[] = {1.5f, 2.0f, 3.0f}, to[] = {40.0f, 50.0f, 60.0f};
    goal_t g = {0};
    s_too_much = -9.0f;
    for (int m = 0; m < 3; m++) for (int a = 0; a < 3; a++) {
        row_t r = {0};
        for (int k = 0; k < FEW; k++) for (int s = 1; s < SENSORS; s += 6) {
            few(k, kg[m], s);
            start();
            watch(2400, true);
            watch(60, false);
            state_machine_set_target_temp(to[a]);
            watch(2400, false);
            state_machine_set_target_temp(100.0f);
            to_the_end(9000);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "%.1f kg kept at %.0f, boiled again", (double)kg[m], (double)to[a]);
        show(what, "all", &r);
    }
    printf("the most it took for sure over what was there: %.2f kg\n", (double)s_too_much);
    TEST_ASSERT_TRUE(s_too_much < 0.05f);
    done(&g, "boiled, kept warm, boiled again", "", KNOWN(WARM_C));
}
static void test_food_added_at_the_boil(void)
{
    static const float c[3][3] = {{1.5f, 0.5f, 1.0f}, {1.0f, 1.0f, 1.0f}, {1.5f, 0.5f, 0.0f}}; /* water, food, frozen or at 5 C */
    goal_t g = {0};
    for (int m = 0; m < 3; m++) {
        row_t r = {0};
        for (int k = 0; k < FEW; k++) for (int s = 1; s < SENSORS; s += 3) {
            few(k, c[m][0], s);
            rig_power_up(true);
            rig_start(70.0f);
            clear_peaks();
            for (int t = 0; t < 1500 && heating_state() && state_machine_get_state() != STATE_HEATING; t++) run_s(1.0f);
            state_machine_set_target_temp(100.0f);
            watch(1200, true);
            run_s(60.0f);
            const float w = water_kg(), f = c[m][1];
            set_bulk((w * bulk_c() + (c[m][2] > 0.0f ? 0.0f : f * 5.0f)) / (w + f));
            s_ice_kg = f * c[m][2];
            set_water(w + f);
            to_the_end(12000);
            add(&r, &g);
        }
        char what[40];
        snprintf(what, sizeof what, "%.1f kg %s into %.1f kg", (double)c[m][1], c[m][2] > 0.0f ? "frozen" : "cold", (double)c[m][0]);
        show(what, "all", &r);
    }
    done(&g, "food added at the boil, then left", "", KNOWN(ADDED_C));
}
/* The models: water that boiled cools once the heat is off. (Both kept it at 100 C for good until 2026-12-27, which hid the fault above.) */
static void test_boiled_water_cools(void)
{
    few(1, 1.5f, 4);
    set_bulk(100.0f);
    set_pan_c(100.0f);
    set_stage(0.0f);
    for (int i = 0; i < 180000; i++) pan_step(0.0f); /* an hour */
    printf("1.5 kg an hour after the boil: %.1f C\n", (double)bulk_c());
    TEST_ASSERT_TRUE(bulk_c() > 28.0f && bulk_c() < 75.0f);
    TEST_ASSERT_TRUE(water_kg() > 1.3f);
}
/* One odd reading at START, and a sensor that feels nothing: the pan is not taken for loaded. */
static void test_odd_reading_at_start(void)
{
    static const float first[] = {25.0f, 24.0f, 22.5f, 27.5f, 10.0f};
    for (int c = 0; c < 5; c++) {
        static pan_dry_guard_t g;
        pan_dry_guard_init(&g, true);
        for (int i = 0; i < 12; i++) pan_dry_guard_idle(&g, 1.0f, 25.0f);
        pan_dry_guard_begin(&g, first[c]);
        float w = 300.0f;
        for (int t = 0; t < 6000 && !g.dead; t++) {
            w = pan_dry_guard_step(&g, 0.1f, 25.0f, false, NAN, w, w, 1000.0f);
            TEST_ASSERT_FALSE(g.loaded);
        }
    }
}
/* Spent stays spent, though the pot cools, and however slowly; a START ends it. */
static void test_spent_is_for_good(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    for (int i = 0; i < 4000 && !g.spent; i++) guard_s(&g, 1, y += y < 74.0f ? 0.1f : 0.002f, 1000.0f);
    TEST_ASSERT_TRUE(g.spent);
    for (int i = 0; i < 3000; i++) {
        guard_s(&g, 1, y = fmaxf(40.0f, y - 0.03f), 0.0f);
        TEST_ASSERT_TRUE(g.spent);
    }
    pan_dry_guard_begin(&g, y);
    TEST_ASSERT_FALSE(g.spent);
}
/* No power for a while within a cook: another pan is possible, so back to the start; but the heat that already went in still counts. */
static void test_no_new_allowance_without_a_start(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    for (int i = 0; i < 4000 && !(g.loaded && g.steam_j > 300e3f); i++) guard_s(&g, 1, y += y < 74.0f ? 0.1f : 0.01f, 1000.0f);
    TEST_ASSERT_TRUE(g.loaded && !g.spent);
    const uint32_t was = g.restarts;
    const float used = g.steam_j, had = fmaxf(g.kg, PDG_LOAD_KG) * 2.257e6f;
    guard_s(&g, PDG_OFF_S + 2, y, 0.0f);
    TEST_ASSERT_TRUE(g.restarts > was && !g.loaded);
    TEST_ASSERT_TRUE(g.left_j <= had - used + 1.0f);
    guard_s(&g, PDG_OFF_S + 2, y, 0.0f);
    TEST_ASSERT_TRUE(g.left_j <= had - used + 1.0f);
    pan_dry_guard_begin(&g, y); /* START, still hot: no new water */
    TEST_ASSERT_TRUE(g.left_j <= had - used + 1.0f && !g.spent);
    static pan_dry_guard_t c;
    c = g; /* a cold pot on the warm glass is one */
    float cold = y;
    for (int i = 0; i < 300 && cold > 30.0f; i++) guard_s(&c, 1, cold -= 0.3f, 0.0f);
    pan_dry_guard_begin(&c, cold);
    TEST_ASSERT_TRUE(isinf(c.left_j) && !c.again);
    c = g;
    for (int i = 0; i < 100; i++) pan_dry_guard_idle(&c, 1.0f, 35.0f);
    pan_dry_guard_begin(&c, 60.0f); /* cool in between: that will do, whatever is on it now */
    TEST_ASSERT_TRUE(isinf(c.left_j));
}
/* START with hardly any left, then a cold pot on the warm glass, seen some time later: that is new water. One odd reading is no cold pot, and
 * after a restart within the cook neither is a reading that fell: the pan may have been off. */
static void test_cold_pot_after_start(void)
{
    static pan_dry_guard_t g, b;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    for (int i = 0; i < 5; i++) pan_dry_guard_idle(&g, 1.0f, 60.0f);
    pan_dry_guard_begin(&g, 60.0f);
    g.steam_j = 1e6f;
    for (int i = 0; i < 100; i++) pan_dry_guard_idle(&g, 1.0f, i == 50 ? 30.0f : 60.0f - 0.18f * (float)i); /* down to 42 */
    pan_dry_guard_begin(&g, 42.0f);
    TEST_ASSERT_TRUE(g.again && g.left_j <= 0.0f);
    guard_s(&g, 60, 42.0f, 300.0f);
    g.steam_j = 5e3f;
    g.loaded = g.feels = true;
    TEST_ASSERT_TRUE(g.again && g.left_j <= 0.0f);
    b = g;
    guard_s(&g, 1, PDG_COOL_C - 1.0f, 300.0f);
    TEST_ASSERT_TRUE(g.again);
    guard_s(&g, 2, PDG_COOL_C - 1.0f, 300.0f);
    TEST_ASSERT_TRUE(isinf(g.left_j) && !g.again);
    TEST_ASSERT_FALSE(g.loaded || g.feels); /* the fall itself may have looked like a load: it is asked again */
    b.restarts = 1u;
    guard_s(&b, 5, PDG_COOL_C - 1.0f, 300.0f);
    TEST_ASSERT_TRUE(b.left_j <= 0.0f && b.again);
}
/* The same through the real control: 1.5 kg boiled, STOP, and a minute later another pot of 2 kg, cold, on the hot glass. It boils, or the display says why not. */
static void test_second_pot(void)
{
    int boils = 0, silent = 0, n = 0;
    row_t r = {0};
    goal_t g = {0};
    for (int k = 0; k < FEW; k++) for (int s = 0; s < SENSORS; s += 2) {
        few(k, 1.5f, s);
        rig_power_up(true);
        rig_start(100.0f);
        clear_peaks();
        watch(2400, true);
        run_s(300.0f);
        rig_stop();
        run_s(60.0f);
        set_water(2.0f);
        set_bulk(15.0f);
        set_pan_c(15.0f);
        rig_start(100.0f);
        bool said = false, boil = false;
        for (int t = 0; t < 2690 && heating_state() && !boil; t++) {
            watch(1, false);
            boil = bulk_c() >= 99.0f;
            said = said || strcmp(mock_sm_get_last_display_message(), "LOW HEAT: SEE WATER") == 0;
        }
        add(&r, &g);
        n++;
        boils += boil;
        silent += !boil && !said;
    }
    printf("a second pot on the warm glass: %d of %d boil, %d do not and nothing says why\n", boils, n, silent);
    show("a second pot", "2 kg", &r);
    TEST_ASSERT_TRUE(boils >= KNOWN(SECOND));
    TEST_ASSERT_EQUAL_INT(0, silent);
    done(&g, "a second pot on the warm glass", "", 220.0f);
}
/* Nothing drawn in a wait while less than 100 W is asked for: a good pan of low resistance, or another one, empty. The cook goes on, but it starts
 * over with what is left. */
static void test_nothing_drawn_at_low_power(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    guard_s(&g, 30, 50.0f, 60.0f);
    g.loaded = true;
    g.kg = 1.0f;
    g.wait_s = PDG_WAIT_S;
    const uint8_t n = (uint8_t)g.restarts;
    for (int i = 0; i < 40; i++) pan_dry_guard_step(&g, 0.1f, 50.0f, false, NAN, 28.0f, 28.0f, 60.0f);
    TEST_ASSERT_FALSE(g.dead);
    TEST_ASSERT_TRUE(g.again && !g.loaded && g.restarts > n && isfinite(g.left_j));
    g.wait_s = PDG_WAIT_S;
    g.lift_s = 0.0f;
    for (int i = 0; i < 40; i++) pan_dry_guard_step(&g, 0.1f, 50.0f, false, NAN, 28.0f, 28.0f, 100.0f);
    TEST_ASSERT_TRUE(g.dead);
}
/* Kept warm for an hour, then set to the boil. The guard may hold the power down for that, but not in silence. And a good cook from cold to the boil
 * is never told so. */
static void test_warm_then_boil(void)
{
    int boils = 0, silent = 0, false_say = 0, n = 0;
    for (int k = 0; k < FEW; k++) for (int s = 0; s < SENSORS; s += 2) for (int warm = 0; warm < 2; warm++) {
        few(k, 1.5f, s);
        rig_power_up(true);
        rig_start(warm ? 60.0f : 100.0f);
        if (warm) {
            run_s(3600.0f);
            state_machine_set_target_temp(100.0f);
        }
        bool said = false, boil = false;
        for (int t = 0; t < 2400 && heating_state() && !boil; t++) {
            watch(1, false);
            boil = bulk_c() >= 99.0f;
            said = said || strcmp(mock_sm_get_last_display_message(), "LOW HEAT: SEE WATER") == 0;
        }
        if (!warm) {
            false_say += said;
            continue;
        }
        n++;
        boils += boil;
        silent += !boil && !said;
    }
    printf("kept warm, then set to 100: %d of %d boil, %d do not and nothing says why; %d good cooks told so\n", boils, n, silent, false_say);
    TEST_ASSERT_TRUE(n - boils > 0);
    TEST_ASSERT_EQUAL_INT(0, silent);
    TEST_ASSERT_EQUAL_INT(0, false_say);
}
/* A pan of low resistance: the stage's least power into it is 30 or 45 W, less than counts as "drawn". Held warm it is not a lifted pan. */
static void test_low_floor(void)
{
    if (!PLATE) return;
    int lost = 0;
    for (int f = 30; f <= 45; f += 15) for (int a = 0; a < 2; a++) for (int k = 0; k < KINDS; k += 4) for (int s = 2; s < SENSORS; s += 3) {
        rig_pan(&K[k], 1.5f, 0.0f, S[s][0], S[s][1], 0.92f, 1800.0f, 3u + 17u * (uint32_t)k + (uint32_t)(S[s][0] * 100) + (uint32_t)(S[s][1] / 100));
        R.odd = 0.0f;
        Q.floor_w = f;
        rig_power_up(true);
        rig_start(a ? 60.0f : 50.0f);
        run_s(6500.0f);
        lost += pan_control_dry_guard()->dead;
    }
    TEST_ASSERT_EQUAL_INT(0, lost);
}
/* "LOW HEAT" waits for another message, but not for an old one. */
static void test_message_waits(void)
{
    few(0, 1.5f, 1);
    rig_power_up(true);
    rig_start(100.0f);
    run_s(60.0f);
    state_handlers_notice("RIM SENSOR FAULT");
    ((pan_dry_guard_t *)pan_control_dry_guard())->spent = true;
    run_s(2.0f);
    TEST_ASSERT_EQUAL_STRING("RIM SENSOR FAULT", mock_sm_get_last_display_message());
    run_s(5.0f);
    TEST_ASSERT_EQUAL_STRING("LOW HEAT: SEE WATER", mock_sm_get_last_display_message());
    state_handlers_notice("RIM SENSOR FAULT"); /* any time later too */
    run_s(60.0f);
    TEST_ASSERT_EQUAL_STRING("LOW HEAT: SEE WATER", mock_sm_get_last_display_message());
}
/* What was taken back counts against the rise since the count began, also when no steam is left in the count. And no heating counts on more
 * water than is left since the START, whatever it seems to show. */
static void test_taken_back_and_left(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    for (int i = 0; i < 300; i++) guard_s(&g, 1, y += 0.05f, 300.0f);
    g.base_y = 27.0f;
    g.boil_j = 0.0f;
    g.back_j = 5e3f;
    guard_s(&g, 2, y, 300.0f);
    TEST_ASSERT_TRUE(g.base_y == 27.0f);
    g.kg = 2.0f;
    g.left_j = 40e3f;
    g.steam_j = 41e3f;
    g.waited = g.last_wait = true;
    g.wait_s = 0u;
    TEST_ASSERT_FALSE(g.spent);
    for (int i = 0; i < 3; i++) guard_s(&g, 1, 75.0f, 1000.0f);
    TEST_ASSERT_TRUE(g.spent);
}
/* All the water known could have dried off, at a warm setting: hardly any heat, though a load shows. */
static void test_none_left(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    for (int i = 0; i < 400 && !g.loaded; i++) guard_s(&g, 1, y += 0.09f, 1000.0f);
    TEST_ASSERT_TRUE(g.loaded && guard_s(&g, 60, y, 300.0f) > 1000.0f);
    g.again = true;
    g.left_j = 0.0f;
    TEST_ASSERT_TRUE(guard_s(&g, 2, y, 300.0f) <= PDG_LOOK_W);
}
/* The reading climbs steadily at the boil's heat: water that still warms (still_warming() in the guard). Then what must not count as that. */
static float climb(pan_dry_guard_t *g, float *y, int from, int to, float k_s, float grow, float w)
{
    for (int t = from; t < to; t++) guard_s(g, 1, *y += k_s * expf(grow * (float)(t - from)), w);
    return g->warm_j;
}
static void test_steady_climb(void)
{
    static pan_dry_guard_t g, b;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    TEST_ASSERT_TRUE(climb(&g, &y, 0, 300, 0.10f, 0.0f, 1800.0f) <= 0.0f && g.loaded);
    const float y0 = y;
    b = g;
    TEST_ASSERT_TRUE(climb(&b, &y, 300, 380, 0.10f, 0.0f, 1800.0f) <= 0.0f && b.boil_j > 0.0f); /* not seen for long enough yet */
    TEST_ASSERT_TRUE(climb(&b, &y, 380, 500, 0.10f, 0.0f, 1800.0f) > 100e3f);
    TEST_ASSERT_TRUE(b.steam_j - b.warm_j > 0.99f * 150.0f * 1800.0f); /* the last 150 s may have boiled all the same */
    static pan_dry_guard_t c;
    c = b; /* it slows down, and the last wait begins: that climb is over */
    for (int i = 0; i < 600 && !c.last_wait && !c.spent; i++) guard_s(&c, 1, y += 0.02f, 1800.0f);
    TEST_ASSERT_TRUE(c.last_wait && c.warm_j <= 0.0f);
    b = g; /* faster and faster: a pan going dry */
    y = y0;
    TEST_ASSERT_TRUE(climb(&b, &y, 300, 410, 0.10f, 1.0f / 100.0f, 1800.0f) <= 0.0f && b.boil_j > 0.0f && !b.eased);
    pan_dry_guard_init(&g, true); /* slower and slower: the boil, seen late */
    pan_dry_guard_begin(&g, 25.0f);
    y = 25.0f;
    climb(&g, &y, 0, 250, 0.12f, 0.0f, 1800.0f);
    TEST_ASSERT_TRUE(climb(&g, &y, 250, 420, 0.20f, -1.0f / 200.0f, 1800.0f) <= 0.0f && g.boil_j > 0.0f && !g.eased);
}
/* The power went down by itself in between: it may have boiled, cooled, and warm again. */
static void test_climb_after_less_power(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    climb(&g, &y, 0, 440, 0.10f, 0.0f, 1800.0f);
    const float had = climb(&g, &y, 440, 450, 0.10f, 0.0f, 600.0f);
    TEST_ASSERT_TRUE(g.eased && climb(&g, &y, 450, 600, 0.10f, 0.0f, 1800.0f) <= had);
}
/* One second that is off, at any time, is no rise: a sensor that feels nothing rules no pan out. */
static void test_odd_reading_later(void)
{
    static const float off[] = {-3.0f, -1.0f, 1.0f, 3.0f};
    for (int c = 0; c < 4; c++) for (int at = 5; at < 300; at += 59) {
        static pan_dry_guard_t g;
        pan_dry_guard_init(&g, true);
        pan_dry_guard_begin(&g, 25.0f);
        float w = 300.0f;
        for (int t = 0; t < 600 && !g.dead; t++) {
            w = guard_s(&g, 1, t == at ? 25.0f + off[c] : 25.0f, w);
            TEST_ASSERT_FALSE(g.feels || g.loaded);
        }
    }
}
/* A pan lifted, and maybe another put on: before a load is known, and in a wait at low power, where the cooker does not see it by itself. */
static void test_lifted_early_or_in_a_wait(void)
{
    static pan_dry_guard_t g;
    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    guard_s(&g, 20, 26.0f, 300.0f);
    TEST_ASSERT_FALSE(g.loaded);
    guard_s(&g, PDG_OFF_S + 2, 26.0f, 0.0f);
    TEST_ASSERT_TRUE(g.restarts > 0u);

    pan_dry_guard_init(&g, true);
    pan_dry_guard_begin(&g, 25.0f);
    float y = 25.0f;
    for (int i = 0; i < 2000 && g.wait_s == 0u; i++) guard_s(&g, 1, y += 0.1f, 1000.0f);
    TEST_ASSERT_TRUE(g.wait_s > 0u && !g.dead);
    static pan_dry_guard_t b;
    b = g; /* a control that asks for no power is no lifted pan */
    for (int i = 0; i < 40; i++) pan_dry_guard_step(&b, 0.1f, y, false, NAN, 0.0f, 0.0f, 0.0f);
    TEST_ASSERT_FALSE(b.dead);
    b = g; /* a figure that cannot be read is none either */
    for (int i = 0; i < 40; i++) pan_dry_guard_step(&b, 0.1f, y, false, NAN, NAN, NAN, 1000.0f);
    TEST_ASSERT_FALSE(b.dead);
    b = g; /* the least the stage gives is power */
    for (int i = 0; i < 40; i++) pan_dry_guard_step(&b, 0.1f, y, false, NAN, 175.0f, 230.0f, 1000.0f);
    TEST_ASSERT_FALSE(b.dead);
    /* 28 W by the stage, 90 by the wall: the coil's own loss and the cooker's supplies */
    for (int i = 0; i < 40; i++) pan_dry_guard_step(&g, 0.1f, y, false, NAN, 28.0f, 90.0f, 1000.0f);
    TEST_ASSERT_TRUE(g.dead);
}

int main(int argc, char **argv)
{
    const char *a = argc > 2 ? argv[1] : "";
    PLATE = argc > 2 && strcmp(argv[2], "plate") == 0;
    UnityBegin("test_dry_pan.c");
    if (strcmp(a, "empty") == 0) {
        RUN_TEST(test_empty_pan);
    } else if (strcmp(a, "start") == 0) {
        RUN_TEST(test_empty_other_starts);
        RUN_TEST(test_empty_restarted);
    } else if (strcmp(a, "wrong") == 0) {
        RUN_TEST(test_empty_misread);
        RUN_TEST(test_sensor_off);
    } else if (strcmp(a, "dry") == 0) {
        RUN_TEST(test_boiled_dry);
    } else if (strcmp(a, "heat") == 0) {
        RUN_TEST(test_dry_at_the_boil);
    } else if (strcmp(a, "emptied") == 0) {
        RUN_TEST(test_emptied);
    } else if (strcmp(a, "cost") == 0) {
        RUN_TEST(test_full_power);
        RUN_TEST(test_full_power_for_ten_minutes);
    } else if (strcmp(a, "cooking") == 0) {
        RUN_TEST(test_ordinary_cooking);
        RUN_TEST(test_hot_pot);
    } else if (strcmp(a, "poor") == 0) {
        RUN_TEST(test_poor_sensor_boiled_dry);
        RUN_TEST(test_sensor_hangs);
        RUN_TEST(test_guard_alone);
        RUN_TEST(test_fall_in_the_wait);
        RUN_TEST(test_creeping_reading);
        RUN_TEST(test_odd_reading_at_start);
        RUN_TEST(test_spent_is_for_good);
        RUN_TEST(test_no_new_allowance_without_a_start);
        RUN_TEST(test_lifted_early_or_in_a_wait);
        RUN_TEST(test_none_left);
        RUN_TEST(test_cold_pot_after_start);
        RUN_TEST(test_nothing_drawn_at_low_power);
        RUN_TEST(test_taken_back_and_left);
        RUN_TEST(test_steady_climb);
        RUN_TEST(test_climb_after_less_power);
        RUN_TEST(test_odd_reading_later);
    } else if (strcmp(a, "uneven") == 0) {
        RUN_TEST(test_uneven_at_the_boil);
    } else if (strcmp(a, "turned") == 0) {
        RUN_TEST(test_turned_down_and_up);
    } else if (strcmp(a, "frozen") == 0) {
        RUN_TEST(test_frozen_food_added);
    } else if (strcmp(a, "ice") == 0) {
        RUN_TEST(test_ice);
    } else if (strcmp(a, "swap") == 0) {
        RUN_TEST(test_swapped);
    } else if (strcmp(a, "alone") == 0) {
        RUN_TEST(test_boiled_water_cools);
        RUN_TEST(test_left_alone);
        RUN_TEST(test_message_waits);
    } else if (strcmp(a, "warm") == 0) {
        RUN_TEST(test_kept_warm);
        RUN_TEST(test_second_pot);
        RUN_TEST(test_low_floor);
        RUN_TEST(test_warm_then_boil);
    } else if (strcmp(a, "added") == 0) {
        RUN_TEST(test_food_added_at_the_boil);
    } else if (strcmp(a, "grid") == 0) {
        RUN_TEST(test_grid_empty);
        RUN_TEST(test_grid_02);
    } else {
        printf("empty, start, wrong, dry, heat, emptied, cost, cooking, poor, ice, swap, grid, uneven, turned, frozen, alone, warm or added? And ring or plate?\n");
        return 2;
    }
    return UnityEnd();
}
