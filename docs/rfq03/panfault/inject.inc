// Appended to U399's host wrapper and checked pulse refusal.
#include "variant.h"
#include <string.h>
static int dummy;
static const char *source;
static bool missing, valid_absence;
static unsigned bad_reads, checks;
void select_input(const char *name)
{
    source = name;
    if (!strcmp(name, "refused") || !strcmp(name, "capture"))
        pan_detect_set_timer(&dummy);
    if (!strcmp(name, "refused")) assert(pan_detect_init(&dummy, NULL) == ESP_OK);
}

void inject_input(bool lost, bool absent)
{
    missing = lost;
    valid_absence = absent;
}

pan_status_t detect_pan_presence(void)
{
    ++checks;
    if (!missing) {
        if (valid_absence) return PAN_ABSENT;
        s_last_impedance = 5.0f; // Same fictitious pan on both sides of the interruption.
        return PAN_PRESENT;
    }
    ++bad_reads;
    if (!strcmp(source, "absent")) return PAN_ABSENT;
    float previous = get_pan_impedance();
    pan_status_t actual = native_presence();
    assert(previous == get_pan_impedance());
#if TRIAL
    assert(actual == PAN_UNAVAILABLE);
#else
    assert(actual == PAN_ABSENT);
#endif
    return actual;
}

unsigned checked_reads(void)
{
    if (!strcmp(source, "post")) assert(!checks);
    assert(pulses == (!strcmp(source, "refused") ? bad_reads : 0));
    assert(warnings == ((!strcmp(source, "timer") || !strcmp(source, "capture")) ? bad_reads : 0));
    return bad_reads;
}
