/* What test_dry_pan.c gets today on each model: the worst temperature of each group (no worse than now), and the misses, one letter a case
 * (goals.h). An x is an open problem (hardware/cooker-set/OPEN.md R13), not a pass. Take one out when it is solved; add none to get a pass. */
#ifndef DRY_KNOWN_H
#define DRY_KNOWN_H

/* the ring model */
#define RING_UNEVEN_C 173.0f
#define RING_TURNED_C 170.5f
#define RING_FROZEN_C 173.0f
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
#define RING_FULL \
    ".............................................................................................x...................x......" \
    "...x..............................x.......................................................xxx..................x........" \
    "....................................................x..........................."
#define RING_TEN_MIN \
    "xxxxxxx...xxxxxxx...xxxxxxx...xxxxxxx...xxxxxxx...xx..xx.......................................................x........"
#define RING_KETTLE \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define RING_AGAIN \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define RING_EMPTIED_0 ""
#define RING_EMPTIED_1 \
    "......x......x..x......x.....x...x..x......x..x......."
#define RING_EMPTIED_2 \
    "xxxxxxxxxxxxxxxxxxxx.xxx.xxxxx.xxx.xx.xx..xx..x......."
#define RING_EMPTIED_3 \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxx..x..x...x..x...x.........."
static const char *const RING_EMPTIED[4] = {RING_EMPTIED_0, RING_EMPTIED_1, RING_EMPTIED_2, RING_EMPTIED_3};
static const float RING_EMPTIED_C[4] = {124.0f, 805.5f, 1070.5f, 1116.5f};
static const int RING_FULL_S[5] = {0, 558, 503, 456, 416}; /* s to full power, 1.5 kg and up */
static const int RING_COOK_FAULTS[4] = {0, 0, 24, 0};
static const float RING_COOK_W[4] = {1051.0f, 1062.0f, 116.0f, 204.0f};

/* the plate model */
#define PLATE_UNEVEN_C 119.0f
#define PLATE_TURNED_C 179.0f
#define PLATE_FROZEN_C 119.0f
#define PLATE_EMPTY_C 195.0f
#define PLATE_STARTS_C 250.5f
#define PLATE_AGAIN_C 152.0f
#define PLATE_MISREAD_C 212.5f
#define PLATE_OFF_C 1215.0f
#define PLATE_DRY_C 252.5f
#define PLATE_HEAT_C 161.5f
#define PLATE_STARTS \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................................................................................" \
    "........................................................x.................................................."
#define PLATE_OFF \
    "................................xxxxxxxxxxxxxxxx................"
#define PLATE_OFF_ENDS \
    "xxxx.xxxxxxxxxxx...xx....x..x.xx"
#define PLATE_DRY \
    ".................................................x...x.................................................................." \
    "........................................................................................................................" \
    "................................................................................"
#define PLATE_HEAT ""
#define PLATE_FULL \
    "........................................x.x.....................................................................x......." \
    "............x..........................................................................................................." \
    "................................................................................"
#define PLATE_TEN_MIN \
    "xxxx.x.......x......x.xx.x.......x.........x.........x.................................................................."
#define PLATE_KETTLE \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define PLATE_AGAIN \
    "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
#define PLATE_EMPTIED_0 ""
#define PLATE_EMPTIED_1 \
    "..xxxxx..x..xxxxx.xx..xxxxx..x..xx.xx..x..xx.xx..x...x"
#define PLATE_EMPTIED_2 \
    "xxxxxxxxxxxxxxxxxxxx.xxxxxxxxx.xxx.xx.xx..xx.xx..x...x"
#define PLATE_EMPTIED_3 \
    "xxxxxxxxxxxxxx.xxxxx..xxxxx.xx..xx.xx.xx..xx.xx......."
static const char *const PLATE_EMPTIED[4] = {PLATE_EMPTIED_0, PLATE_EMPTIED_1, PLATE_EMPTIED_2, PLATE_EMPTIED_3};
static const float PLATE_EMPTIED_C[4] = {88.0f, 862.5f, 901.5f, 893.5f};
static const int PLATE_FULL_S[5] = {0, 410, 354, 285, 349}; /* s to full power, 1.5 kg and up */
static const int PLATE_COOK_FAULTS[4] = {0, 0, 24, 0};
static const float PLATE_COOK_W[4] = {1429.0f, 1417.0f, 172.0f, 254.0f};
#define RING_BLAMED 1
#define PLATE_BLAMED 0
#define RING_POOR \
    ".................................................................x...x.......x...x...x...x...x...x...x.......x...x......" \
    "........................................................................"
#define RING_POOR_C 1027.0f
#define RING_ICE ""
#define RING_ICE_C 173.0f
#define RING_GRID0 ""
#define RING_GRID0_C 200.5f
#define RING_GRID2 ""
#define RING_GRID2_C 152.0f
#define PLATE_POOR \
    ".....x......x........................................x..x...............x...................................x..........." \
    "........................................................................"
#define PLATE_POOR_C 709.5f
#define PLATE_ICE ""
#define PLATE_ICE_C 119.0f
#define PLATE_GRID0 ""
#define PLATE_GRID0_C 200.0f
#define PLATE_GRID2 \
    ".........x.x.........x...................................x.x............................................................" \
    ".................................x.x.............................................x......................................" \
    "................................................"
#define PLATE_GRID2_C 417.0f
#define RING_SWAP_C 199.0f
#define PLATE_SWAP_C 189.5f
#define PLATE_HANGS \
    "xxxxxxxxxxxxxxxxxxxx.xxxxxxxxx..xxx.xxxx..xxx.xxxx..xxx..xxx..xxx.xxxx..xxx..xxx"

#define PLATE_HANGS_C 668.0f
#endif
