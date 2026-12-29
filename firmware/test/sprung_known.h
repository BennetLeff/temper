/* What test_sprung_cooker.c misses today, one letter a case in the order run (goals.h), and how many cases it cannot try. An x here is
 * an open problem of the locked range (hardware/cooker-set/PARITY.md Q5), not a pass. Take one out when it is solved; add none to get a pass.
 * With the slow bursts (slow_burst.h) single cases moved both ways. Four runs with other noise, before and after: false "must touch" 85 and 90 of
 * about 2,060, faults in ordinary cooking 6 and 9 of about 2,340, 5 to 50 % low: middle over 280 C 41 and 43 of 960, ring over 280 C in a hold 20 and 23, a
 * frozen reading: middle over 280 C 1 and 2, ring 95 and 101; setting not held 122 and 107; pan lifted: last heat late 2 and 1. */
#ifndef SPRUNG_KNOWN_H
#define SPRUNG_KNOWN_H
#define SKIPPED_FROZEN 0
#define SKIPPED_BOILING 0
#define SKIPPED_LIFTS 16
#define SKIPPED_COOKING 48
#define RING_FROZEN_C 340.0f
#define KNOWN_NOT_RECOGNISED \
    ".......................................x.xxx............................x.x.x.x."
#define KNOWN_FROZEN_RING \
    "........................................................................................................................" \
    "............................................................xx.xxx...xx.xxx...xx.xxx...xx.xxx......x........x........x.." \
    "......x................................................................................................................."
#define KNOWN_BOILING_MID \
    ".....x.................................."
#define KNOWN_BOILING_RING \
    "...x.x.x................................"
#define KNOWN_GAIN_MID \
    ".......................................................x.............................xx.....xxxx....xx.........x........" \
    "........................................................................................................................"
#define KNOWN_GAIN_RING \
    "xxxxxxxx................................xx..xxxx......xx...............x............xxx.....xxxx....xx.......x.x........" \
    ".......................................................................................x................................"
#define KNOWN_LATE ""
#define KNOWN_GAP_10 \
    "xxxxxxxxxxxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define KNOWN_GAP_25 \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define KNOWN_GAP_50 \
    "xxxxx.xxxxxxx.xxxxx.x.xxxxxxx.xxxxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define KNOWN_NOT_HELD \
    "....xx.............................x........xx.............................x........xx.............................x...." \
    "....xx.............................x........xx.............................x........xx.............................x...." \
    "....xx.............................x........xx.............................x...."
#define KNOWN_HOLD_RING \
    "........................................................................................................................" \
    "...........................................x.......................................x...................................." \
    "...x.......................................x...................................."
/* the one: noise 2, sensor 3 (test_the_ring_of_a_thin_pan), 1750 W: 312 C */
#define KNOWN_THIN_RING_310 \
    ".......................x........................"
#define KNOWN_FALSE_TOLD \
    "........................................................................................................................" \
    "....................x.x..................................x.....x...x...x............x.xx......x.x.xxxx.................." \
    "........................................................................................................................" \
    ".......................x..............x.......................x.............x.x..........x.x............................" \
    "......................................"
#define KNOWN_COOKING_FAULT \
    "........................................................................................................................" \
    "........................................................................................................................" \
    ".........................................x.............................................................................." \
    "........................................................................................................................" \
    "................................................................................................................"
#endif
