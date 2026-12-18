// Feed the actual edge classifier. No invocation of the pulse path.
extern unsigned sample_edges(void);

pan_status_t detect_pan_presence(void)
{
    assert(!pulses && !warnings && !s_timer_handle && !s_initialized);
    unsigned edges = sample_edges();
    pan_result_t result = analyze_edges(edges);
    if (result == PAN_DETECT_ERROR) return PAN_UNAVAILABLE;
    s_last_impedance = 1000.0f / (float)edges;
    return result == PAN_DETECT_FERROUS ? PAN_PRESENT : PAN_ABSENT;
}
