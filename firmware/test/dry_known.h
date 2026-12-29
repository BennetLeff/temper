/* What test_dry_pan.c gets today on each model: the worst temperature of each group (no worse than now), and the misses, one letter a case
 * (goals.h). An x is an open problem (hardware/cooker-set/OPEN.md R13), not a pass. Take one out when it is solved; add none to get a pass.
 * The slow bursts (slow_burst.h) moved single runs both ways: 300 to 407 C here for "ladled out, boiling" is one cook (the reviewer, 12 other seeds: 555 C before this change and 557 after, so the old 300 was luck), and two more pass 220 C in that group (5 of 54). Ten runs with other
 * noise, 30,600 cooks before and 30,600 after, over 280 C 1,930 and 1,937: the worst of each group within 5 K of before or better, the
 * group's mean moved by -2.1 to +1.8 K. The largest rise that is more than the noise: 1.6 +- 0.6 K, 2 kg ladled out at 5 min, ring model. */
#ifndef DRY_KNOWN_H
#define DRY_KNOWN_H

/* the ring model */
#define RING_SECOND 6
#define RING_ALONE_C 135.0f
#define RING_WARM_C 135.0f
#define RING_ADDED_C 135.0f
#define RING_UNEVEN_C 173.0f
#define RING_TURNED_C 168.0f
#define RING_FROZEN_C 173.0f
#define RING_EMPTY_C 185.0f
#define RING_STARTS_C 207.5f
#define RING_AGAIN_C 181.5f
#define RING_MISREAD_C 201.0f
#define RING_OFF_C 185.0f
#define RING_DRY_C 206.0f
#define RING_HEAT_C 173.0f
#define RING_STARTS ""
#define RING_OFF ""
#define RING_OFF_ENDS ""
#define RING_DRY ""
#define RING_HEAT ""
#define RING_FULL \
    "........................................................................................................................" \
    "...........................................................................................x............................" \
    "...................................................x............................"
#define RING_TEN_MIN \
    "xxxxxxx..xxxxxxxxxx.xxxxxxx...xxxx.xx...xxxx..x......x..x..............................................................."
#define RING_KETTLE \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define RING_AGAIN \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define RING_EMPTIED_0 ""
#define RING_EMPTIED_1 \
    "................x......x..x...................x..x...."
#define RING_EMPTIED_2 \
    "xxxxxxxxxxxxxxxxxxxx.xxx.xxxxx.xxx..x..x.............."
#define RING_EMPTIED_3 \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxx..x...x..x..x......x......."
static const char *const RING_EMPTIED[4] = {RING_EMPTIED_0, RING_EMPTIED_1, RING_EMPTIED_2, RING_EMPTIED_3};
static const float RING_EMPTIED_C[4] = {123.5f, 407.5f, 1073.0f, 1114.5f};
static const int RING_FULL_S[5] = {0, 440, 393, 338, 289}; /* s to full power, 1.5 kg and up */
static const int RING_COOK_FAULTS[4] = {0, 0, 24, 0};
static const float RING_COOK_W[4] = {1051.0f, 1062.0f, 116.0f, 204.0f};

/* the plate model */
#define PLATE_SECOND 12
#define PLATE_ALONE_C 110.5f
#define PLATE_WARM_C 110.5f
#define PLATE_ADDED_C 110.5f
#define PLATE_UNEVEN_C 119.0f
#define PLATE_TURNED_C 179.0f
#define PLATE_FROZEN_C 119.0f
#define PLATE_EMPTY_C 195.5f
#define PLATE_STARTS_C 250.5f
#define PLATE_AGAIN_C 152.0f
#define PLATE_MISREAD_C 212.5f
#define PLATE_OFF_C 1239.5f
#define PLATE_DRY_C 254.5f
#define PLATE_HEAT_C 160.5f
#define PLATE_STARTS \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................x.................................................."
#define PLATE_OFF \
    "................................xxxxxxxxxxxxxxxx................"
#define PLATE_OFF_ENDS \
    "xxxx.xxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define PLATE_DRY \
    ".................................................x...x.................................................................." \
    "........................................................................................................................" \
    "................................................................................"
#define PLATE_HEAT ""
#define PLATE_FULL \
    "....................x.........x........................................................................................." \
    "..........x..............................................x.............................................................." \
    ".................x.............................................................."
#define PLATE_TEN_MIN \
    "xxxx.x....x.........xxx..x................xx.x.........................................................................."
#define PLATE_KETTLE \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define PLATE_AGAIN \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define PLATE_EMPTIED_0 ""
#define PLATE_EMPTIED_1 \
    "..xx.xx..x..xx.xx..x..xx..x..x.xxx.xx..x..xx.xx..x...x"
#define PLATE_EMPTIED_2 \
    "xxxxxxxxxxxxxxxxxxxx.xxxxxx.xx.xxx.xx.xx..xx..x......."
#define PLATE_EMPTIED_3 \
    "xxxxxxxxxxxxxx.xxxxx..xxxxx.xx..xx.xx.xx..xx.xx......."
static const char *const PLATE_EMPTIED[4] = {PLATE_EMPTIED_0, PLATE_EMPTIED_1, PLATE_EMPTIED_2, PLATE_EMPTIED_3};
static const float PLATE_EMPTIED_C[4] = {87.5f, 862.5f, 874.5f, 894.0f};
static const int PLATE_FULL_S[5] = {0, 410, 355, 296, 430}; /* s to full power, 1.5 kg and up */
static const int PLATE_COOK_FAULTS[4] = {0, 0, 24, 0};
static const float PLATE_COOK_W[4] = {1429.0f, 1417.0f, 172.0f, 254.0f};
#define RING_BLAMED 1
#define PLATE_BLAMED 0
#define RING_POOR \
    ".................................................................x...x.......x.......x...x...x...x...x...x.......x...x.." \
    ".x......................................................................"
#define RING_POOR_C 1024.0f
#define RING_ICE ""
#define RING_ICE_C 173.0f
#define RING_GRID0 ""
#define RING_GRID0_C 200.5f
#define RING_GRID2 ""
#define RING_GRID2_C 152.5f
#define PLATE_POOR \
    ".............................................x.........................................................................." \
    "........................................................................"
#define PLATE_POOR_C 231.0f
#define PLATE_ICE ""
#define PLATE_ICE_C 119.0f
#define PLATE_GRID0 ""
#define PLATE_GRID0_C 200.0f
#define PLATE_GRID2 \
    ".........x.x...........x...........x.........x...........x.x............................................................" \
    ".................................x.x...........x...........x.........x...........x.x...................................." \
    "................................................"
#define PLATE_GRID2_C 616.0f
#define RING_SWAP_C 197.5f
#define PLATE_SWAP_C 190.0f
#define PLATE_HANGS \
    "xxxxxxxxxxxxxxxxxxxx.xxxxxxxxx..xxx.xxxx..xxx.xxxx..xxx..xxx..xxx.xxxx..xxx..xxx"
#define PLATE_HANGS_C 673.5f
#endif
