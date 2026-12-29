/* pan_heat_watch.c by itself, second by second: when "the pan is steady at this power" is believed, and what ends that. A wrong belief hides a reading that has stopped.
 * The reading here: level after a proof, 0.06 K/s down in the last seconds before the next break, so that no break starts from a standstill, and half a kelvin a
 * second down in the break. From proof to proof it moves by under 0.05 K/s. 500 W all the time. */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../components/control/pan_heat_watch.h"

#define W 500.0f
static pan_heat_watch_t w;
static float y, bead, bead_rate;
static bool bead_reads, falls; /* falls: in a break */
static int slides;             /* 1: it slides now, -1: never */

static void start(float at, float bead_c)
{
    pan_heat_watch_init(&w);
    y = at;
    bead = bead_c;
    bead_rate = 0.0f;
    slides = 0;
    bead_reads = falls = true;
}
static void second(void)
{
    const bool dip = w.state == PHW_DIP;
    if (dip && falls) y -= 0.5f;
    else if (dip || slides > 0 || (slides == 0 && w.could_be_c > 256.0f)) y -= 0.06f;
    bead += bead_rate;
    for (int i = 0; i < 10; i++) (void)pan_heat_watch_step(&w, true, y, bead_reads, bead, dip ? 0.0f : W, true);
}
/* To the end of the next break; how long until it began, -1: none in max s. */
static int to_proof(int max)
{
    int t = 0;
    while (w.state == PHW_RUN) {
        if (t++ >= max) return -1;
        second();
    }
    while (w.state == PHW_DIP) second();
    assert(w.state == PHW_RUN);
    return t;
}

/* Two proofs, no rise between: steady. Then no break for 10 minutes, and one after them. */
static void test_from_proof_to_proof(void)
{
    start(230.0f, 190.0f);
    assert(to_proof(120) > 0 && w.steady_w <= 0.0f);
    const int again = to_proof(120);
    assert(again > 30 && fabsf(w.steady_w - W) < 60.0f);
    slides = -1; /* level from here on */
    const int next = to_proof(900);
    printf("breaks: not steady after %d s, steady after %d s\n", again, next);
    assert(next >= 570 && next <= 640);
}
/* Contact lost between the two: the second pan may be another one. */
static void test_not_over_lost_contact(void)
{
    start(230.0f, 190.0f);
    (void)to_proof(120);
    for (int i = 0; i < 40; i++) second();
    pan_heat_watch_no_contact(&w);
    assert(to_proof(120) > 0 && w.steady_w <= 0.0f);
    assert(to_proof(120) > 0 && w.steady_w > 0.0f); /* the next round is whole again */
}
/* Doubt between the two (the bead went up, pan_bead_check.h). */
static void test_not_over_a_doubt(void)
{
    start(230.0f, 190.0f);
    (void)to_proof(120);
    for (int i = 0; i < 50; i++) {
        slides = i >= 39;
        second();
    }
    pan_heat_watch_doubt(&w);
    slides = 0;
    assert(to_proof(5) > 0 && w.steady_w <= 0.0f);
    assert(to_proof(120) > 0 && w.steady_w > 0.0f);
}
/* Under 130 C a break without a bend passes when the bead says that no pan is hot. That proves nothing about the power that holds the pan: a stopped reading gets it, too. */
static void test_not_from_the_beads_word(void)
{
    start(100.0f, 75.0f);
    falls = false;
    assert(to_proof(400) > 0 && w.dip_total_s >= PHW_DIP_S && w.steady_w <= 0.0f);
    falls = true;
    assert(to_proof(400) > 0 && w.steady_w <= 0.0f);
    assert(to_proof(400) > 0 && w.steady_w > 0.0f);
}
/* Steady, and the bead sets off though the reading stands still: the belief ends, and the reading is tested soon. Without a bead it is never believed. */
static void test_the_bead_ends_it(void)
{
    start(230.0f, 190.0f);
    (void)to_proof(120);
    (void)to_proof(120);
    assert(w.steady_w > 0.0f);
    slides = -1;
    for (int i = 0; i < 60; i++) second();
    assert(w.state == PHW_RUN && w.steady_w > 0.0f);
    bead_rate = 0.3f;
    const int next = to_proof(400);
    printf("bead rises 0.3 K/s: tested after %d s\n", next);
    assert(next > 0 && next <= 120);

    start(230.0f, 190.0f);
    bead_reads = false;
    for (int i = 0; i < 4; i++) assert(to_proof(120) > 0 && w.steady_w <= 0.0f);
}
/* A pan that does get hotter from proof to proof is not steady. */
static void test_a_rise_is_not_steady(void)
{
    start(200.0f, 170.0f);
    (void)to_proof(200);
    y += 15.0f; /* over some 100 s: 0.1 K/s */
    assert(to_proof(200) > 0 && w.steady_w <= 0.0f);
}

int main(void)
{
    test_from_proof_to_proof();
    test_not_over_lost_contact();
    test_not_over_a_doubt();
    test_not_from_the_beads_word();
    test_the_bead_ends_it();
    test_a_rise_is_not_steady();
    puts("pan heat watch: ok");
    return 0;
}
