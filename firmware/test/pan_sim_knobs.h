/* Assumptions of the two pan models that dry_pan_sweep.c changes one at a time. As set here they change nothing. */
#ifndef PAN_SIM_KNOBS_H
#define PAN_SIM_KNOBS_H
static double g_wet = 1.0;                         /* how well the water takes the heat, times */
static double g_draft = 1.0;                       /* what an open face loses, times */
static double g_boil = 100.0;                      /* C */
static float g_lag = 1.0f;                         /* the ring model's sensor lag, times */
static double g_cs = 1.0, g_cg = 1.0;              /* the plate model's heat capacity of the sensor and of the glass, times */
static double g_glass_mm = 4.0, g_cavtau = 300.0;  /* its glass; how fast the box warms, s */
static double g_bead_hc = 0.0;                     /* the bead's contact, W/m2K; 0: the sensor's */
static double g_evap = 1.0;      /* evaporation below the boil, times this */
#endif
