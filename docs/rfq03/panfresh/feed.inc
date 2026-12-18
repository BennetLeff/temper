#include <string.h>
extern const char *injection(void);
extern void lag(unsigned us);
extern unsigned next_edges(void);

void configure_detector(const char *name, bool replacement)
{
    // Sequence wraps at the third observation of the challenged phase.
    completed_id = UINT32_MAX - (replacement ? 6u : 2u);
    if (!strcmp(name, "refused")) {
        static int dummy;
        pan_detect_set_timer(&dummy);
        assert(pan_detect_init(&dummy, NULL) == ESP_OK);
    }
}

pan_status_t detect_pan_presence(void)
{
    unsigned edges = next_edges();
    const char *fault = injection();
    assert(!pulses && !warnings);
    if (!strcmp(fault, "refused")) {
        uint32_t old_id = completed_id;
        pan_status_t status = native_presence();
        assert(status == PAN_UNAVAILABLE && pulses == 1 && completed_id == old_id);
        return status;
    }
    if (!strcmp(fault, "missing")) return PAN_PRESENT;
    if (!strcmp(fault, "invalid")) edges = 0;
    if (!strcmp(fault, "disagreement")) edges = 8;
    if (!strcmp(fault, "same_raw")) edges = completed_edges;
    pan_result_t result = complete_window(edges);
    if (!strcmp(fault, "duplicate")) --completed_id;
    if (!strcmp(fault, "rewind")) completed_id -= 2;
    if (!strcmp(fault, "gap")) ++completed_id;
    if (!strcmp(fault, "old")) --completed_us;
    if (!strcmp(fault, "future")) ++completed_us;
    if (!strcmp(fault, "delayed")) lag(9999);
    if (!strcmp(fault, "boundary")) lag(10000);
    if (!strcmp(fault, "disagreement")) {
        s_last_impedance = 200.0f;
        return PAN_PRESENT;
    }
    if (!strcmp(fault, "fresh")) assert(completed_id == 0);
    if (result == PAN_DETECT_ERROR) return PAN_UNAVAILABLE;
    return result == PAN_DETECT_FERROUS ? PAN_PRESENT : PAN_ABSENT;
}
