#include <stdio.h>
// Compile the unchanged pan detector against host-only SDK stand-ins.
// The real unbound power service must refuse all pulse calls. Fail on any delay.
#include <assert.h>
#include <stddef.h>
#include "../components/control/pan_detect.h"
#include "../components/power/include/power_service.h"
#define IRAM_ATTR
typedef int portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(ptr) do {assert(!*(ptr)); ++*(ptr);} while(0)
#define portEXIT_CRITICAL(ptr) do {assert(*(ptr)==1); --*(ptr);} while(0)
typedef int mcpwm_capture_event_data_t;
typedef struct {
    bool (*on_cap)(mcpwm_cap_channel_handle_t, const mcpwm_capture_event_data_t *, void *);
} mcpwm_capture_event_callbacks_t;
#define ESP_LOGE(tag,...) ((void)(tag))
#define ESP_LOGI ESP_LOGE
#define ESP_LOGD ESP_LOGE
#define ESP_LOGW(tag,...) do { (void)(tag); warnings++; } while(0)
#define esp_rom_delay_us(us) assert(0)
#define vTaskDelay(ticks) assert(0)
static unsigned pulses, warnings;
static int mcpwm_capture_channel_register_event_callbacks(void *chan,
                  const mcpwm_capture_event_callbacks_t *hooks, void *arg)
{
    assert(chan && hooks->on_cap && !arg);
    return ESP_OK;
}
static int mcpwm_capture_channel_enable(void *chan)
{
    assert(chan);
    return ESP_OK;
}
static bool log_pulse(uint32_t duration)
{
    ++pulses;
    bool ok = power_service_pan_pulse(duration);
    assert(!ok);
    return ok;
}

#define power_service_pan_pulse log_pulse
#define detect_pan_presence native_presence
#include "../components/control/pan_detect.c"
#undef detect_pan_presence
#undef power_service_pan_pulse

extern pan_status_t mock_presence(void);
extern void mock_sm_set_pan_status(pan_status_t);
static bool use_mock;
static int dummy;
unsigned checks;

void choose_pan(unsigned mode)
{
    // Even the native cases leave the old stub at PRESENT as a sentinel.
    mock_sm_set_pan_status(PAN_PRESENT);
    assert(mock_presence() == PAN_PRESENT && !s_timer_handle && !s_initialized);
    use_mock = mode == 1;
    if (mode >= 3) pan_detect_set_timer(&dummy);
    if (mode == 4) assert(pan_detect_init(&dummy, NULL) == ESP_OK);
    // Exercise the classifier separately from the application wrapper.
    assert(analyze_edges(2) == PAN_DETECT_NON_FERROUS);
    assert(analyze_edges(3) == PAN_DETECT_FERROUS);
    assert(analyze_edges(7) == PAN_DETECT_FERROUS);
    assert(analyze_edges(8) == PAN_DETECT_NONE);
}

pan_status_t detect_pan_presence(void)
{
    ++checks;
    if (use_mock) return mock_presence();
    pan_status_t result = native_presence();
    assert(result == PAN_ABSENT);
    return result;
}

void verify_pan(unsigned mode)
{
    assert(pulses == (mode == 4 ? checks : 0));
    assert(warnings == ((mode == 2 || mode == 3) ? checks : 0));
    assert(!edge_count_spinlock && !get_pan_impedance());
    printf("\t%u\t%u\t%u\n", checks, warnings, pulses);
}
