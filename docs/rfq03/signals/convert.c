// Bind the actual R8 diagnostic conversion. Keep the logic in rtd_convert.c.
#include "config.h"
#include "rtd_convert.h"
int decode(unsigned short code, float *temp) {
    rtd_convert_params_t p;
    rtd_convert_default_params(&p);
    p.loading_correction = true;
    *temp = rtd_convert_code_to_c(&p, code);
    float r = rtd_convert_code_to_ohm(&p, code);
    return r > RTD_SHORT_FAULT_OHM && r < RTD_OPEN_FAULT_OHM;
}
float reported_ohms(unsigned short code) {
    rtd_convert_params_t p;
    rtd_convert_default_params(&p);
    p.loading_correction = true;
    return rtd_convert_code_to_ohm(&p, code);
}
