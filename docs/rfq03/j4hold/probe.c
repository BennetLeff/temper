/* Host only. Keep the verified R8 binding and its standard fake HAL. */
#define main r8_binding_suite
#include "test_n21_binding.c"
#undef main
#include "controller_pins.h"
#include "platform_logic.h"
_Static_assert(CTRL_GPIO_BIAS_GOOD_RB == 35 && CTRL_GPIO_PERMIT_RB == 36,
               "Review the R8 readback pins");
#define CONFIG_TEMPER_POWER_HW_BINDING 1
enum { GPIO_MODE_INPUT=1, GPIO_PULLUP_DISABLE=0, GPIO_PULLDOWN_DISABLE=0,
       GPIO_INTR_DISABLE=0, ESP_OK=0 };
typedef int gpio_num_t;
typedef struct { uint64_t pin_bit_mask; int mode, pull_up_en, pull_down_en, intr_type; } gpio_config_t;
static int gpio_config(const gpio_config_t *in)
{
    assert(in->pin_bit_mask == ((1ULL << 35) | (1ULL << 36)));
    assert(in->mode == GPIO_MODE_INPUT && !in->pull_up_en && !in->pull_down_en);
    return ESP_OK;
}
static n21_binding_t *n21_hw_binding(void) { return &B; }
static int64_t esp_timer_get_time(void) { return (int64_t)F.now; }
static bool gpio35;
static int gpio_get_level(gpio_num_t pin)
{
    assert(pin == 35 || pin == 36);
    return pin == 35 ? gpio35 : permit_rb();
}
#include "adapter.inc"

static bool read_model(void *ctx, bool *high)
{
    assert(permit_rb() && !F.pads_live && F.now - F.gate_rise_us == 2000);
    float vbus_mv, ct_mv;
    uint16_t rms;
    assert(!F.bus_fault && f_adc1(ctx, &vbus_mv, &ct_mv) && ct_mv == 1650.0f);
    assert(f_ext(ctx, N21_MCP3202_CH_RMS, &rms) && rms == 0);
    bool ignored;
    assert(f_bias(ctx, &ignored)); /* preserve the fixture's read counter and C39 check */
    *high = gpio_get_level(35);
    return true;
}

static bool poll_bias(void)
{
    bool stuck, lost;
    power_bias_step(&stuck, &lost);
    assert(!stuck);
    return lost;
}

static bool level(double vdd, double pin)
{
    assert(pin >= 0 && pin <= vdd);
    assert(pin <= 0.25*vdd || pin >= 0.75*vdd); /* no invented receiver threshold */
    return pin >= 0.75*vdd;
}

int main(void)
{
    for (unsigned bridge = 0; bridge <= 1; bridge++) {
        char name[20];
        double vdd, pin[9][3];
        assert(scanf("%19s %lf", name, &vdd) == 2);
        assert(!strcmp(name, bridge ? "47k" : "intact") && vdd == 3.135);
        for (int i=0; i<9; i++)
            assert(scanf("%lf %lf %lf", &pin[i][0], &pin[i][1], &pin[i][2]) == 3);
        for (int scenario = 0; scenario < 3; scenario++) {
            fake_reset(true);
            F.ct_follow = true;
            if (scenario == 1) { F.tank_rms_on = 0; F.ct_zc_fail = true; }
            assert(n21_config_default().mode == N21_MODE_INHIBITED);
            assert(bind_commissioned(commissioned_cfg())); /* standard host fixture only */
            B.ops.read_bias_good = read_model;
            memset(&s_permit, 0, sizeof s_permit);
            platform_bias_idle_reset(&s_bias_idle);
            platform_bias_run_reset(&s_bias_run);
            gpio35 = false;
            for (int i=0; i<10; i++) {
                run_ms(10);
                assert(!permit_rb() && !poll_bias());
            }
            gpio35 = level(vdd, pin[0][scenario]);
            power_set_level(50);
            run_ms(10);
            const bool refuse = !bridge && scenario == 1;
            assert(tele().bias_refused == refuse && F.bias_reads == 1 && F.gate != refuse);
            assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
            unsigned first = 0;
            if (!refuse) {
                assert(permit_rb() && F.pads_live && !poll_bias());
                for (unsigned i = 1; i <= 8; i++) {
                    if (scenario == 2 && i == 2) { F.tank_rms_on = 0; F.ct_zc_fail = true; }
                    run_ms(10);
                    assert(permit_rb() && F.now - F.gate_rise_us == 2000 + 10000*i);
                    assert(tele().fault == N21_FAULT_NONE);
                    gpio35 = level(vdd, pin[i][scenario]);
                    if (poll_bias()) { first=i; break; }
                }
            }
            assert(first == ((!bridge && scenario == 2) ? 4u : 0u));
            printf("%s U40=%s: %s, first lost poll=%u\n", name,
                   scenario == 0 ? "high" : scenario == 1 ? "low" : "loss",
                   refuse ? "refused" : "accepted", first);
        }
    }
    assert(scanf(" %*c") == EOF);
}
