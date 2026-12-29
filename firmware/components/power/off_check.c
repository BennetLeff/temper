#include "off_check.h"
#include <math.h>
static void count(uint8_t *n, bool power) { *n = !power ? 0 : *n < OFF_FAULT_HALVES ? *n + 1u : *n; }
bool off_check_half(off_check_t *o, bool off, float wall_a, float bus_min_v, float bus_max_v)
{
    if (!off) { o->off = 0; return false; }
    if (o->off < OFF_SETTLE_HALVES) { o->off++; return false; }
    if (isfinite(wall_a)) count(&o->wall, wall_a > OFF_WALL_A);
    if (isfinite(bus_min_v) && bus_max_v >= OFF_BUS_LEAST_V) count(&o->bus, bus_min_v < OFF_BUS_DEEP * bus_max_v);
    return o->wall >= OFF_FAULT_HALVES || o->bus >= OFF_FAULT_HALVES;
}
