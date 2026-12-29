#ifndef TEMPER_OFF_CHECK_H
#define TEMPER_OFF_CHECK_H
/*
 * Is power still flowing with the bridge switched off? Pure functions, no HAL. Once per line half.
 *
 * Every other check for this uses the coil current or the pan's temperature. If the coil reading is wrong as well, a stage
 * that ignores its off command goes unnoticed. Two signals do not pass through the coil's transformer:
 *   the wall sensor (T2, power board s59, J14): the board draws 0.24 A with the bridge off;
 *   the bus voltage (J4.11/12): 18 to 22 uF of film hold the line's peak while nothing draws, and fall towards zero twice a
 *   line cycle as soon as something does. Lowest over highest sample in a half: 0.93 or more off, 0.55 or less at 60 W.
 * Figures: a model of the bus, nothing measured. Either signal is enough. Both, and the coil's CT_MON, come through ADC1.
 */
#include <stdbool.h>
#include <stdint.h>

#define OFF_SETTLE_HALVES 5u     /* the wall figure covers two halves, the bus refills at the next line peak */
#define OFF_FAULT_HALVES  12u    /* 100 ms of one signal */
#define OFF_WALL_A        3.0f   /* 8 mV rms of noise on the pin reads 1.0 A with no current (tank/wall_wave.txt part 4), 24 mV about 3 */
#define OFF_BUS_DEEP      0.6f
#define OFF_BUS_LEAST_V   60.0f  /* below this the bus says nothing */

typedef struct { uint8_t off, wall, bus; } off_check_t; /* zero-initialise */

/* off: the drivers' enable was low for the whole half while the pads toggled. NAN: no reading, which counts neither way.
 * A count is kept over a spell of heating and cleared only by a quiet half: short off spells add up. true: stop for good. */
bool off_check_half(off_check_t *, bool off, float wall_a, float bus_min_v, float bus_max_v);
#endif
