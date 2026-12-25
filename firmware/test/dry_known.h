/* What test_dry_pan.c gets today on each model: the worst temperature of each group (no worse than now), and the misses, one letter a case
 * (goals.h). An x is an open problem (hardware/cooker-set/OPEN.md R13), not a pass. Take one out when it is solved; add none to get a pass. */
#ifndef DRY_KNOWN_H
#define DRY_KNOWN_H

/* the ring model */
#define RING_EMPTY_C 185.0f
#define RING_STARTS_C 205.0f
#define RING_AGAIN_C 181.5f
#define RING_MISREAD_C 201.0f
#define RING_OFF_C 185.0f
#define RING_DRY_C 173.0f
#define RING_HEAT_C 173.0f
#define RING_STARTS ""
#define RING_OFF ""
#define RING_OFF_ENDS ""
#define RING_DRY ""
#define RING_HEAT ""
#define RING_FULL ""
#define RING_TEN_MIN \
    "xxxxxxx...xxxxxxx...xxxxxxx...xxxxxxx.....xxxxx....x..xx................................................................"
#define RING_KETTLE \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define RING_AGAIN \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define RING_EMPTIED_0 ""
#define RING_EMPTIED_1 \
    "......x......x..x.....xx..x..x...x..x......x..x......."
#define RING_EMPTIED_2 \
    "xxxxxxxxxxxxxxxxx.xx.xxxxxxxxx.xxx.xx.xx..xx..x......."
#define RING_EMPTIED_3 \
    "xxxxxxx.xxxxxx.xx.xx..xx.xx..x......x..x...x.........."
static const char *const RING_EMPTIED[4] = {RING_EMPTIED_0, RING_EMPTIED_1, RING_EMPTIED_2, RING_EMPTIED_3};
static const float RING_EMPTIED_C[4] = {133.0f, 755.0f, 1042.0f, 1116.5f};
static const int RING_FULL_S[5] = {0, 531, 484, 441, 387}; /* s to full power, 1.5 kg and up */
static const int RING_COOK_FAULTS[4] = {0, 0, 24, 0};
static const float RING_COOK_W[4] = {1378.0f, 1492.0f, 165.0f, 978.0f};

/* the plate model */
#define PLATE_EMPTY_C 205.0f
#define PLATE_STARTS_C 250.5f
#define PLATE_AGAIN_C 152.0f
#define PLATE_MISREAD_C 219.5f
#define PLATE_OFF_C 1210.0f
#define PLATE_DRY_C 435.0f
#define PLATE_HEAT_C 163.0f
#define PLATE_STARTS \
    "......................................................................................x................................." \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................x.................................................."
#define PLATE_OFF \
    ".........x......................xxxxxxxxxxxxxxxx................"
#define PLATE_OFF_ENDS \
    "xxxxxxxxxxxxxxxx...xx....x..x.xx"
#define PLATE_DRY \
    ".................................................x...x................................x.........x......................." \
    "........................................................................................................................" \
    "................................................................................"
#define PLATE_HEAT ""
#define PLATE_FULL ""
#define PLATE_TEN_MIN \
    "xxxx.x......xx........xx.........x.........x.........x.................................................................."
#define PLATE_KETTLE \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define PLATE_AGAIN \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define PLATE_EMPTIED_0 ""
#define PLATE_EMPTIED_1 \
    "..xx.xx.xx..xxxxx.xx..xx.xx.xx..xx.xx.xx..xx.xx..x...x"
#define PLATE_EMPTIED_2 \
    "xxxxxxxxxxxxxxxxxxxx.xxxxxxxxx.xxx.xx.xx..xx.xx..x..xx"
#define PLATE_EMPTIED_3 \
    "xxxxxxxxxx.xxx.xxxxx..xx.xx.xx..xx.xx.xx..xx.xx......."
static const char *const PLATE_EMPTIED[4] = {PLATE_EMPTIED_0, PLATE_EMPTIED_1, PLATE_EMPTIED_2, PLATE_EMPTIED_3};
static const float PLATE_EMPTIED_C[4] = {98.5f, 862.5f, 914.0f, 893.5f};
static const int PLATE_FULL_S[5] = {0, 392, 334, 272, 349}; /* s to full power, 1.5 kg and up */
static const int PLATE_COOK_FAULTS[4] = {0, 0, 24, 0};
static const float PLATE_COOK_W[4] = {1476.0f, 1551.0f, 175.0f, 1084.0f};
#endif
