/**
 * @file test_max31865.c
 * @brief Host contract tests for MAX31865 threshold programming and faults.
 */

#include <math.h>
#include <stdio.h>
#include <string.h>

#include "unity/unity.h"

#include "../components/hal/include/hal.h"
#include "../components/hal/include/controller_pins.h"
#include "../components/sensors/include/max31865.h"
#include "../components/sensors/include/rtd_convert.h"
#include "../components/sensors/include/rtd_cal.h"
#include "../components/sensors/include/rtd_service.h"
#include "../config.h"
#include "../main/state_machine.h"

extern void mock_spi_reset(void);
extern void mock_spi_set_register(hal_spi_device_t device, uint8_t reg,
                                  uint8_t value);
extern uint8_t mock_spi_get_register(hal_spi_device_t device, uint8_t reg);
extern void mock_spi_fail_next_read(hal_status_t status);
extern void mock_spi_fail_next_write(hal_status_t status);
extern uint8_t mock_spi_previous_write(void);
extern bool mock_gpio_is_initialized(hal_pin_t pin);
extern void mock_timer_set_time(hal_time_us_t time_us);
extern void mock_timer_advance(hal_time_us_t delta_us);
extern void mock_sm_reset(void);
extern void mock_sm_set_pan_temperature(float temp);
extern void mock_sm_set_pan_sensor_failure(rtd_sensor_fail_t failure);
extern uint32_t mock_sm_get_trigger_shutdown_count(void);

static max31865_device_t sensor;

/* Fake expander DRDY (P07) level source. release_on_read models the MAX31865: reading the RTD
 * data word returns DRDY high, which the service sees on its refresh sample. */
static struct {
    bool available;
    bool low;
    bool release_on_read;
    unsigned polls;
    unsigned refreshes;
} drdy;

static bool fake_drdy_level(void *context, bool refresh, bool *drdy_low)
{
    (void)context;
    drdy.polls++;
    if (refresh) {
        drdy.refreshes++;
        if (drdy.release_on_read) drdy.low = false;
    }
    *drdy_low = drdy.low;
    return drdy.available;
}

static hal_spi_device_t create_max31865_device(void)
{
    const hal_spi_config_t config = {
        .clock_hz = 500000u,
        .mode = CTRL_RTD_SPI_MODE,
        .pin_mosi = CTRL_GPIO_RTD_SDI,
        .pin_miso = CTRL_GPIO_RTD_SDO,
        .pin_sclk = CTRL_GPIO_RTD_SCK,
        .pin_cs = CTRL_GPIO_RTD_CS_N,
        .cs_active_high = false,
    };
    hal_spi_device_t ignored_device;
    hal_spi_device_t device;

    TEST_ASSERT_EQUAL(HAL_OK, hal_spi->bus_init(0, &config));

    /* Mock SPI represents slot zero as NULL. Reserve it so the test exercises
     * the same non-null device-handle contract as the production HAL. */
    TEST_ASSERT_EQUAL(HAL_OK, hal_spi->device_add(0, &config, &ignored_device));
    TEST_ASSERT_EQUAL(HAL_OK, hal_spi->device_add(0, &config, &device));
    return device;
}

void setUp(void)
{
    hal_deinit();
    mock_spi_reset();
    TEST_ASSERT_EQUAL(HAL_OK, hal_init_mock());
    mock_sm_reset();
    state_machine_init();
    drdy.available = true;
    drdy.low = false;
    drdy.release_on_read = true;
    drdy.polls = 0u;
    drdy.refreshes = 0u;
    mock_timer_set_time(1000u);
    rtd_service_set_drdy_source(fake_drdy_level, NULL);
    /* CR-2: no store (gain 1.0, STORE_ERROR) and no permit unless a test installs them. */
    rtd_service_set_cal_store(NULL);
    rtd_service_set_cal_permit_off(NULL, NULL);
}

void tearDown(void)
{
    (void)hal_deinit();
}

void test_max31865_init_writes_c46_threshold_words_and_bias_only(void)
{
    hal_spi_device_t spi_device = create_max31865_device();

    TEST_ASSERT_EQUAL(HAL_OK, max31865_initialize(&sensor, spi_device));

    TEST_ASSERT_EQUAL_HEX8(0x8A,
                           mock_spi_get_register(spi_device,
                                                 MAX31865_REG_HIGH_THRESHOLD_MSB));
    TEST_ASSERT_EQUAL_HEX8(0xD8,
                           mock_spi_get_register(spi_device,
                                                 MAX31865_REG_HIGH_THRESHOLD_MSB + 1u));
    TEST_ASSERT_EQUAL_HEX8(0x32,
                           mock_spi_get_register(spi_device,
                                                 MAX31865_REG_LOW_THRESHOLD_MSB));
    TEST_ASSERT_EQUAL_HEX8(0x2C,
                           mock_spi_get_register(spi_device,
                                                 MAX31865_REG_LOW_THRESHOLD_MSB + 1u));
    TEST_ASSERT_EQUAL_UINT16(35544u, MAX31865_HIGH_THRESHOLD_WORD);
    TEST_ASSERT_EQUAL_UINT16(12844u, MAX31865_LOW_THRESHOLD_WORD);
    /* VBIAS on, conversions off, no fault cycle and no fault clear (D1). */
    TEST_ASSERT_EQUAL_HEX8(0x80u,
                           mock_spi_get_register(spi_device,
                                                 MAX31865_REG_CONFIG));
}

void test_max31865_high_threshold_fault_reaches_terminal_open_path(void)
{
    hal_spi_device_t spi_device = create_max31865_device();
    TEST_ASSERT_EQUAL(HAL_OK, max31865_initialize(&sensor, spi_device));
    mock_spi_set_register(spi_device, MAX31865_REG_FAULT_STATUS,
                          MAX31865_FAULT_HIGH_THRESHOLD);

    TEST_ASSERT_EQUAL(HAL_OK, max31865_check_fault_status(&sensor, state_machine_report_rtd_device_fault, NULL, NULL));

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

void test_max31865_low_threshold_fault_reaches_terminal_short_path(void)
{
    hal_spi_device_t spi_device = create_max31865_device();
    TEST_ASSERT_EQUAL(HAL_OK, max31865_initialize(&sensor, spi_device));
    mock_spi_set_register(spi_device, MAX31865_REG_FAULT_STATUS,
                          MAX31865_FAULT_LOW_THRESHOLD);

    TEST_ASSERT_EQUAL(HAL_OK, max31865_check_fault_status(&sensor, state_machine_report_rtd_device_fault, NULL, NULL));

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_SHORT, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

void test_max31865_non_threshold_fault_fails_closed_as_probe_open(void)
{
    hal_spi_device_t spi_device = create_max31865_device();
    TEST_ASSERT_EQUAL(HAL_OK, max31865_initialize(&sensor, spi_device));
    mock_spi_set_register(spi_device, MAX31865_REG_FAULT_STATUS, 0x04u);

    TEST_ASSERT_EQUAL(HAL_OK, max31865_check_fault_status(&sensor, state_machine_report_rtd_device_fault, NULL, NULL));

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

/* Data sheet manual cycle: 100X100Xb (step 1), then 100X110Xb (step 2). Writing step 2's code without
 * step 1 would run the automatic cycle, which is invalid behind the CR-1 filter (controller C37). */
void test_max31865_manual_cycle_config_words(void)
{
    hal_spi_device_t d = create_max31865_device();
    TEST_ASSERT_EQUAL(HAL_OK, max31865_initialize(&sensor, d));
    TEST_ASSERT_EQUAL(HAL_OK, max31865_manual_fault_step1(&sensor));
    TEST_ASSERT_EQUAL_HEX8(0x88u, mock_spi_get_register(d, MAX31865_REG_CONFIG));
    TEST_ASSERT_EQUAL(HAL_OK, max31865_manual_fault_step2(&sensor));
    TEST_ASSERT_EQUAL_HEX8(0x8Cu, mock_spi_get_register(d, MAX31865_REG_CONFIG));
}

void test_max31865_status_read_failure_fails_closed_as_probe_open(void)
{
    hal_spi_device_t spi_device = create_max31865_device();
    TEST_ASSERT_EQUAL(HAL_OK, max31865_initialize(&sensor, spi_device));
    mock_spi_fail_next_read(HAL_ERROR);

    TEST_ASSERT_EQUAL(HAL_ERROR, max31865_check_fault_status(&sensor, state_machine_report_rtd_device_fault, NULL, NULL));

    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

void test_rtd_service_bootstrap_failure_fails_closed_from_control_task(void)
{
    (void)hal_deinit();
    TEST_ASSERT_EQUAL(HAL_ERROR_NOT_READY, rtd_service_bootstrap());
    TEST_ASSERT_FALSE(rtd_service_is_ready());
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());

    rtd_service_control_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
}

void test_rtd_service_requires_drdy_source(void)
{
    rtd_service_set_drdy_source(NULL, NULL);
    TEST_ASSERT_EQUAL(HAL_ERROR_NOT_READY, rtd_service_bootstrap());
    TEST_ASSERT_FALSE(rtd_service_is_ready());
    rtd_service_control_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

/* ---------------------------------------------------------------- manual fault cycle, conversions */
#define RTD_DEV ((hal_spi_device_t)0)
#define CFG_BIAS  0x80u
#define CFG_STEP1 0x88u
#define CFG_STEP2 0x8Cu

static uint8_t config_reg(void) { return mock_spi_get_register(RTD_DEV, MAX31865_REG_CONFIG); }

static void tick_after(uint32_t us)
{
    mock_timer_advance(us);
    rtd_service_control_tick();
}
static void tick(void) { tick_after(10000u); }

/* The MAX31865 clears CONFIG D3:D2 once step 2 has finished. */
static void mock_fault_cycle_finishes(void)
{
    mock_spi_set_register(RTD_DEV, MAX31865_REG_CONFIG,
                          (uint8_t)(config_reg() & (uint8_t)~MAX31865_CONFIG_FAULT_CYCLE_MASK));
}

static void set_rtd_word(uint16_t w)
{
    mock_spi_set_register(RTD_DEV, MAX31865_REG_RTD_MSB, (uint8_t)(w >> 8));
    mock_spi_set_register(RTD_DEV, MAX31865_REG_RTD_MSB + 1u, (uint8_t)w);
}

static void bootstrap_to_step2(void)
{
    TEST_ASSERT_EQUAL(HAL_OK, rtd_service_bootstrap());
    TEST_ASSERT_EQUAL_HEX8(CFG_BIAS, config_reg());
    tick();
    TEST_ASSERT_EQUAL_HEX8(CFG_STEP1, config_reg());
    tick();
    TEST_ASSERT_EQUAL_HEX8(CFG_STEP2, config_reg());
}

static void bootstrap_to_converting(void)
{
    bootstrap_to_step2();
    mock_fault_cycle_finishes();
    tick(); /* 07h read; restart wait running (12.5 ms from step 2) */
    TEST_ASSERT_FALSE(rtd_service_converting());
    tick();
    TEST_ASSERT_TRUE(rtd_service_converting());
    TEST_ASSERT_EQUAL_HEX8(MAX31865_CONFIG_CONVERTING, config_reg());
}

/* One conversion: DRDY falls, the service reads the word on this tick. */
static void conversion(uint16_t w)
{
    set_rtd_word(w);
    drdy.low = true;
    tick();
}

void test_rtd_config_words_are_4wire_60hz(void)
{
    TEST_ASSERT_EQUAL_HEX8(0x80u, MAX31865_CONFIG_BIAS_ON);
    TEST_ASSERT_EQUAL_HEX8(0x88u, MAX31865_CONFIG_MANUAL_STEP1);
    TEST_ASSERT_EQUAL_HEX8(0x8Cu, MAX31865_CONFIG_MANUAL_STEP2);
    TEST_ASSERT_EQUAL_HEX8(0xC0u, MAX31865_CONFIG_CONVERTING);
    TEST_ASSERT_EQUAL_HEX8(0u, MAX31865_CONFIG_CONVERTING & (MAX31865_CONFIG_3WIRE | MAX31865_CONFIG_FILTER_50HZ));
    /* sensor-r3 fault-cycle.json: tau_max 1009.9 us, worst 15-bit settle 5533 us. */
    TEST_ASSERT_TRUE(RTD_FAULT_CYCLE_STEP_US >= 5u * 1010u);
    TEST_ASSERT_TRUE(RTD_FAULT_CYCLE_RESTART_US >= 1000u + 2u * 5533u + 400u);
}

/* Every wait is measured on the microsecond clock: short ticks (jitter, a late first tick) never
 * advance the cycle early. */
void test_rtd_service_manual_cycle_waits_are_timed_not_counted(void)
{
    unsigned i;
    TEST_ASSERT_EQUAL(HAL_OK, rtd_service_bootstrap());
    tick_after(5000u);
    TEST_ASSERT_EQUAL_HEX8(CFG_BIAS, config_reg());
    tick_after(500u);                                   /* 5.5 ms since VBIAS */
    TEST_ASSERT_EQUAL_HEX8(CFG_STEP1, config_reg());
    tick_after(5000u);
    TEST_ASSERT_EQUAL_HEX8(CFG_STEP1, config_reg());
    tick_after(500u);                                   /* 5.5 ms since step 1 */
    TEST_ASSERT_EQUAL_HEX8(CFG_STEP2, config_reg());
    mock_fault_cycle_finishes();
    for (i = 0u; i < 6u; i++) {                         /* 12 ms since step 2 */
        tick_after(2000u);
        TEST_ASSERT_FALSE(rtd_service_converting());
    }
    tick_after(500u);                                   /* 12.5 ms */
    TEST_ASSERT_TRUE(rtd_service_converting());
}

void test_rtd_service_startup_cycle_then_conversions(void)
{
    bootstrap_to_step2();
    drdy.low = true; /* a DRDY low during the cycle is not a conversion */
    tick();          /* still busy */
    TEST_ASSERT_FALSE(rtd_service_converting());
    TEST_ASSERT_FALSE(rtd_service_latest_word(NULL, NULL));
    mock_fault_cycle_finishes();
    tick();
    TEST_ASSERT_TRUE(rtd_service_converting()); /* step 2 was > 12.5 ms ago */
    TEST_ASSERT_FALSE(drdy.low);                /* released by the discard read */
    TEST_ASSERT_FALSE(rtd_service_latest_word(NULL, NULL));
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
}

void test_rtd_service_startup_fault_cycle_reports_fault(void)
{
    bootstrap_to_step2();
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0x28u); /* element open (D-FCYC) */
    mock_fault_cycle_finishes();
    tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_FALSE(rtd_service_is_ready());
    TEST_ASSERT_FALSE(rtd_service_converting());
    TEST_ASSERT_FALSE(rtd_service_latest_word(NULL, NULL));
}

void test_rtd_service_fault_cycle_never_finishing_fails_closed(void)
{
    uint8_t n;
    bootstrap_to_step2();
    for (n = 0u; n < RTD_DRDY_TIMEOUT_CONTROL_TICKS - 1u; n++) {
        tick();
        TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    }
    tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
    TEST_ASSERT_FALSE(rtd_service_is_ready());
}

/* A stopped clock must not leave the sensor unmonitored. */
void test_rtd_service_stopped_clock_fails_closed(void)
{
    uint8_t n;
    TEST_ASSERT_EQUAL(HAL_OK, rtd_service_bootstrap());
    for (n = 0u; n < RTD_DRDY_TIMEOUT_CONTROL_TICKS; n++) tick_after(0u);
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_FALSE(rtd_service_is_ready());
}

/* A failed step-1 write must not be followed by step 2's code (it would run the automatic cycle). */
void test_rtd_service_failed_step_write_aborts(void)
{
    TEST_ASSERT_EQUAL(HAL_OK, rtd_service_bootstrap());
    mock_spi_fail_next_write(HAL_ERROR);
    tick();
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    tick();
    tick();
    TEST_ASSERT_EQUAL_HEX8(CFG_BIAS, config_reg());
}

void test_rtd_service_restart_write_failure_fails_closed(void)
{
    bootstrap_to_step2();
    mock_fault_cycle_finishes();
    tick();
    mock_spi_fail_next_write(HAL_ERROR);
    tick();
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_FALSE(rtd_service_converting());
}

/* No fault cycle runs while converting: it cannot fit the 100 ms word age (rtd_service.h). */
void test_rtd_service_no_cycle_while_converting(void)
{
    unsigned n;
    bootstrap_to_converting();
    for (n = 0u; n < 400u; n++) {
        if (n % 2u == 0u) { set_rtd_word((uint16_t)(0x4000u + (n << 1))); drdy.low = true; }
        tick();
        TEST_ASSERT_TRUE(rtd_service_converting());
        TEST_ASSERT_EQUAL_HEX8(MAX31865_CONFIG_CONVERTING, config_reg());
    }
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
}

/* ---------------------------------------------------------------- startup before the control task */
/* The runaway boundary check latches on any tick without a pan temperature, so main.c runs the
 * service to its first reading before the control task starts. */
static struct { unsigned steps, word_at, fault_at; } boot;

static void boot_step(void *context)
{
    (void)context;
    boot.steps++;
    mock_timer_advance(10000u);
    if (config_reg() == CFG_STEP2) {
        mock_fault_cycle_finishes();
        if (boot.fault_at) mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0x28u);
    }
    if (rtd_service_converting() && boot.word_at && boot.steps >= boot.word_at) {
        set_rtd_word(0x4000u);
        drdy.low = true;
    } else {
        drdy.low = false;
    }
}

void test_rtd_startup_runs_to_first_word(void)
{
    boot.steps = 0u; boot.word_at = 10u; boot.fault_at = 0u;
    TEST_ASSERT_EQUAL(HAL_OK, rtd_service_bootstrap());
    TEST_ASSERT_TRUE(rtd_service_startup(boot_step, NULL));
    TEST_ASSERT_TRUE(rtd_service_latest_word(NULL, NULL));
    TEST_ASSERT_EQUAL_UINT32(10u, boot.steps);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
}

/* Why startup exists: a state-machine tick without a reading is a latched probe fault. */
void test_state_machine_tick_without_reading_is_a_probe_fault(void)
{
    mock_sm_set_pan_temperature(NAN);
    mock_sm_set_pan_sensor_failure(RTD_SENSOR_FAIL_OPEN);
    state_machine_update();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    state_machine_update(); /* and it does not escalate */
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

void test_rtd_startup_reports_power_up_fault(void)
{
    boot.steps = 0u; boot.word_at = 10u; boot.fault_at = 1u;
    TEST_ASSERT_EQUAL(HAL_OK, rtd_service_bootstrap());
    TEST_ASSERT_FALSE(rtd_service_startup(boot_step, NULL));
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

void test_rtd_startup_silent_converter_is_bounded(void)
{
    boot.steps = 0u; boot.word_at = 0u; boot.fault_at = 0u;
    TEST_ASSERT_EQUAL(HAL_OK, rtd_service_bootstrap());
    TEST_ASSERT_FALSE(rtd_service_startup(boot_step, NULL));
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
    TEST_ASSERT_TRUE(boot.steps <= RTD_STARTUP_MAX_TICKS);
    TEST_ASSERT_TRUE(RTD_STARTUP_MAX_TICKS * 10u < 900u); /* RTD step budget alone vs TPS3823A minimum */
}

void test_rtd_startup_failed_bootstrap_reports(void)
{
    boot.steps = 0u; boot.word_at = 0u; boot.fault_at = 0u;
    rtd_service_set_drdy_source(NULL, NULL);
    TEST_ASSERT_EQUAL(HAL_ERROR_NOT_READY, rtd_service_bootstrap());
    TEST_ASSERT_FALSE(rtd_service_startup(boot_step, NULL));
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

void test_rtd_service_conversion_reads_word_and_releases_drdy(void)
{
    uint16_t word = 0u;
    uint8_t age = 0xFFu;

    bootstrap_to_converting();
    /* A stale expander snapshot reporting low is not a conversion. */
    set_rtd_word(0x2A3Cu);
    drdy.available = false;
    drdy.low = true;
    rtd_service_control_tick();
    TEST_ASSERT_FALSE(rtd_service_latest_word(&word, &age));
    drdy.available = true;
    rtd_service_control_tick();
    TEST_ASSERT_TRUE(rtd_service_latest_word(&word, &age));
    TEST_ASSERT_EQUAL_HEX16(0x2A3Cu, word);
    TEST_ASSERT_EQUAL_UINT8(0u, age);
    TEST_ASSERT_FALSE(drdy.low); /* the data read released DRDY */
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
}

void test_rtd_service_real_time_age(void)
{
    bootstrap_to_converting();
    conversion(0x2A3Cu);
    rtd_sample_t sample;
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&sample));
    mock_timer_advance(RTD_WORD_MAX_AGE_US + 1u);
    TEST_ASSERT_FALSE(rtd_service_latest_sample(&sample));
    TEST_ASSERT_FALSE(rtd_service_latest_word(NULL, NULL));
}

/* Staleness: conversions stop. The word stays usable for RTD_DRDY_TIMEOUT_CONTROL_TICKS - 1 more
 * ticks, then the service fails closed and the word is gone (readers: +inf / NaN). */
void test_rtd_service_word_ages_out_when_conversions_stop(void)
{
    uint8_t tick, age = 0xFFu;

    bootstrap_to_converting();
    conversion(0x2A3Cu);
    TEST_ASSERT_TRUE(rtd_service_latest_word(NULL, &age));
    for (tick = 1u; tick < RTD_DRDY_TIMEOUT_CONTROL_TICKS; tick++) {
        rtd_service_control_tick();
        TEST_ASSERT_TRUE(rtd_service_latest_word(NULL, &age));
        TEST_ASSERT_EQUAL_UINT8(tick, age);
    }
    rtd_service_control_tick();
    TEST_ASSERT_FALSE(rtd_service_is_ready());
    TEST_ASSERT_FALSE(rtd_service_latest_word(NULL, &age));
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

/* A threshold fault during a conversion is reported (short preferred) and the converter keeps
 * running, so a reset can verify the probe. The latched code stays the first one. */
void test_rtd_service_fault_mid_conversion_reports_and_keeps_converting(void)
{
    bootstrap_to_converting();
    conversion(0x4000u);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, MAX31865_FAULT_LOW_THRESHOLD);
    conversion((uint16_t)(0x0010u | MAX31865_RTD_WORD_FAULT));
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_SHORT, state_machine_get_fault());
    TEST_ASSERT_TRUE(rtd_service_is_ready());
    TEST_ASSERT_EQUAL_UINT32(1, mock_sm_get_trigger_shutdown_count());
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, MAX31865_FAULT_HIGH_THRESHOLD);
    conversion((uint16_t)(0xFFFEu | MAX31865_RTD_WORD_FAULT));
    TEST_ASSERT_EQUAL(FAULT_PROBE_SHORT, state_machine_get_fault());
    TEST_ASSERT_EQUAL_UINT32(2, mock_sm_get_trigger_shutdown_count()); /* the cut is re-asserted */
}

/* Short bits: RTD low, REFIN- low and RTDIN- low (sensor-r3 D-SM). */
void test_rtd_service_input_low_bits_are_short(void)
{
    bootstrap_to_converting();
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0x08u);
    conversion((uint16_t)(0x4000u | MAX31865_RTD_WORD_FAULT));
    TEST_ASSERT_EQUAL(FAULT_PROBE_SHORT, state_machine_get_fault());
}

/* ---------------------------------------------------------------- samples */
void test_rtd_service_sample_is_converted_with_cr7(void)
{
    rtd_sample_t s;
    bootstrap_to_converting();
    TEST_ASSERT_FALSE(rtd_service_latest_sample(&s));
    conversion(0x4000u);  /* code 8192 = 107.5 ohm measured */
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_UINT16(8192u, s.code);
    TEST_ASSERT_FLOAT_WITHIN(0.002f, 107.4486f, s.r_ohm); /* - (7.86e-4 x 107.5 - 0.0331) */
    TEST_ASSERT_FLOAT_WITHIN(0.02f, 19.11f - 0.061f, s.t_c);
    TEST_ASSERT_EQUAL_UINT32(1u, s.seq);
    TEST_ASSERT_TRUE(s.spi_ok);
    TEST_ASSERT_EQUAL_HEX8(0u, s.fault_status);
    conversion(0x4002u);
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_UINT32(2u, s.seq);
}

/* The flagged sample keeps its code and status: a real over-temperature above 360 degC must stay a
 * temperature (D-OPEN), while an open element (full scale) is a failure. */
void test_rtd_service_flagged_sample_keeps_code_and_status(void)
{
    rtd_sample_t s;
    bootstrap_to_converting();
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, MAX31865_FAULT_HIGH_THRESHOLD);
    conversion((uint16_t)((18200u << 1) | MAX31865_RTD_WORD_FAULT)); /* about 375 degC */
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_UINT16(18200u, s.code);
    TEST_ASSERT_EQUAL_HEX8(MAX31865_FAULT_HIGH_THRESHOLD, s.fault_status);
    TEST_ASSERT_TRUE(s.t_c > 360.0f && s.t_c < 390.0f);
    TEST_ASSERT_EQUAL(RTD_SENSOR_OK, rtd_convert_classify_failure(s.code, s.fault_status));
    conversion((uint16_t)((32767u << 1) | MAX31865_RTD_WORD_FAULT));
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL(RTD_SENSOR_FAIL_OPEN, rtd_convert_classify_failure(s.code, s.fault_status));
}

void test_rtd_service_frozen_code_is_adc_stuck(void)
{
    unsigned n;
    bootstrap_to_converting();
    for (n = 1u; n < RTD_FROZEN_CONVERSIONS; n++) {
        conversion(0x4000u);
        TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    }
    conversion(0x4000u);
    TEST_ASSERT_EQUAL(FAULT_ADC_STUCK, state_machine_get_fault());
    TEST_ASSERT_FALSE(rtd_service_is_ready());
}

/* ---------------------------------------------------------------- reset verification (D-RESET) */
static void flag_and_heal(void)
{
    bootstrap_to_converting();
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, MAX31865_FAULT_HIGH_THRESHOLD);
    conversion((uint16_t)((32767u << 1) | MAX31865_RTD_WORD_FAULT));
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0u);
    conversion(0x4000u);
}

/* From the request to the restart: 0x82 (clears 07h), step 1, step 2, 07h, 0xC0. */
static void run_verification(uint8_t cycle_status)
{
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean());
    tick();
    TEST_ASSERT_EQUAL_HEX8(CFG_STEP1, config_reg());
    TEST_ASSERT_EQUAL_HEX8(0x82u, mock_spi_previous_write()); /* 07h cleared, conversions off */
    tick();
    TEST_ASSERT_EQUAL_HEX8(CFG_STEP2, config_reg());
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, cycle_status);
    mock_fault_cycle_finishes();
    tick();
    tick();
    TEST_ASSERT_TRUE(rtd_service_converting());
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean()); /* no conversion since the cycle */
}

void test_rtd_reset_needs_a_clean_cycle_and_a_clean_conversion(void)
{
    flag_and_heal();
    run_verification(0u);
    conversion(0x4002u);
    TEST_ASSERT_TRUE(rtd_service_fault_status_clean());
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean()); /* used once */
}

/* RTDIN- shorted to ground converts inside the window: only the cycle sees it. */
void test_rtd_reset_refused_by_a_flagged_cycle(void)
{
    flag_and_heal();
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean());
    tick();
    tick();
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0x08u);
    mock_fault_cycle_finishes();
    tick();
    tick();
    TEST_ASSERT_TRUE(rtd_service_converting()); /* not terminal after power-up */
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0u);
    conversion(0x4002u);
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault()); /* first code kept */
}

void test_rtd_reset_refused_by_a_flagged_conversion_after_the_cycle(void)
{
    flag_and_heal();
    run_verification(0u);
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, MAX31865_FAULT_LOW_THRESHOLD);
    conversion((uint16_t)(0x0010u | MAX31865_RTD_WORD_FAULT));
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0u);
    conversion(0x4002u);
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean());
}

void test_rtd_reset_refused_after_a_power_up_fault(void)
{
    bootstrap_to_step2();
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0x28u);
    mock_fault_cycle_finishes();
    tick();
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, 0u);
    tick();
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean());
    tick();
    TEST_ASSERT_FALSE(rtd_service_fault_status_clean());
}

void test_rtd_service_fault_bit_with_clean_status_fails_closed_open(void)
{
    bootstrap_to_converting();
    conversion((uint16_t)(0x4000u | MAX31865_RTD_WORD_FAULT));
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

void test_rtd_service_drdy_stuck_low_is_one_conversion(void)
{
    uint8_t tick;

    bootstrap_to_converting();
    drdy.release_on_read = false; /* DRDY never returns high */
    conversion(0x4000u);
    TEST_ASSERT_TRUE(rtd_service_latest_word(NULL, NULL));
    for (tick = 1u; tick < RTD_DRDY_TIMEOUT_CONTROL_TICKS; tick++) {
        rtd_service_control_tick();
        TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    }
    rtd_service_control_tick();
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_PROBE_OPEN, state_machine_get_fault());
}

void test_rtd_service_failed_data_read_invalidates_word(void)
{
    bootstrap_to_converting();
    conversion(0x4000u);
    TEST_ASSERT_TRUE(rtd_service_latest_word(NULL, NULL));
    mock_spi_fail_next_read(HAL_ERROR);
    conversion(0x4002u);
    TEST_ASSERT_FALSE(rtd_service_latest_word(NULL, NULL));
    TEST_ASSERT_TRUE(rtd_service_is_ready());
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
}

void test_max31865_rref_matches_threshold_words(void)
{
    const float lsb = MAX31865_RREF_OHM / 32768.0f;

    TEST_ASSERT_FLOAT_WITHIN(lsb, RTD_SHORT_FAULT_OHM,
        max31865_rtd_word_to_ohm(MAX31865_LOW_THRESHOLD_WORD, MAX31865_RREF_OHM));
    TEST_ASSERT_FLOAT_WITHIN(lsb, RTD_OPEN_FAULT_OHM,
        max31865_rtd_word_to_ohm(MAX31865_HIGH_THRESHOLD_WORD, MAX31865_RREF_OHM));
}

/* ---------------------------------------------------------------- CR-2 gain calibration (rtd_cal.h) */
typedef struct {
    uint8_t blob[RTD_CAL_CHANNELS][64];
    size_t len[RTD_CAL_CHANNELS];
    bool present[RTD_CAL_CHANNELS];
    int fail_load, fail_save, corrupt_save;
    unsigned saves, erases;
} cal_store_t;
static cal_store_t CS;
static bool permit_off;

static rtd_cal_load_t cs_load(void *c, uint8_t ch, uint8_t *buf, size_t cap, size_t *len)
{
    (void)c;
    *len = 0;
    if (CS.fail_load) { CS.fail_load--; return RTD_CAL_LOAD_ERROR; }
    if (!CS.present[ch]) return RTD_CAL_LOAD_NOT_FOUND;
    if (CS.len[ch] > cap) return RTD_CAL_LOAD_OK;
    memcpy(buf, CS.blob[ch], CS.len[ch]);
    *len = CS.len[ch];
    return RTD_CAL_LOAD_OK;
}
static bool cs_save(void *c, uint8_t ch, const uint8_t *buf, size_t len)
{
    (void)c;
    CS.saves++;
    if (CS.fail_save) { CS.fail_save--; return false; }
    memcpy(CS.blob[ch], buf, len);
    if (CS.corrupt_save) { CS.corrupt_save--; CS.blob[ch][13] ^= 0x01u; }
    CS.len[ch] = len;
    CS.present[ch] = true;
    return true;
}
static bool cs_erase(void *c, uint8_t ch)
{
    (void)c;
    CS.erases++;
    CS.present[ch] = false;
    return true;
}
static const rtd_cal_store_t CAL_STORE = {.load = cs_load, .save = cs_save, .erase = cs_erase, .ctx = NULL};
static bool fake_permit_off(void *c) { (void)c; return permit_off; }

static void cal_setup(void)
{
    memset(&CS, 0, sizeof CS);
    permit_off = true;
    rtd_service_set_cal_store(&CAL_STORE);
    rtd_service_set_cal_permit_off(fake_permit_off, NULL);
}

/* The simulated board: R39 +0.1 % and 253 mOhm of copper inside the reference measurement. */
#define BOARD_RREF_OHM (430.0 * 1.001 + 0.253)
static double cvd_r(double t) { return 100.0 * (1.0 + RTD_CVD_A * t + RTD_CVD_B * t * t); }
static rtd_convert_params_t service_params(void)
{
    rtd_convert_params_t p;
    rtd_convert_default_params(&p);
    p.loading_correction = true; /* as rtd_service */
    return p;
}
static double board_code_exact(double r_true)
{
    const rtd_convert_params_t p = service_params();
    const double r_meas = (r_true + (double)p.loading_k0_ohm) / (1.0 - (double)p.loading_k1);
    return r_meas / BOARD_RREF_OHM * 32768.0;
}
/* Truth for integer code c on the board: what an exact reference would read for it. */
static double board_truth_c(uint16_t c)
{
    const rtd_convert_params_t p = service_params();
    const double r_meas = (double)c / 32768.0 * BOARD_RREF_OHM;
    const double r_true = r_meas - ((double)p.loading_k1 * r_meas + (double)p.loading_k0_ohm);
    return (double)rtd_convert_ohm_to_c((float)r_true, 100.0f) - (double)p.self_heating_k;
}
static uint16_t word_of(uint16_t code) { return (uint16_t)(code << 1); }
/* Conversion k of n of the calibration resistor: the exact code plus an even 4 LSB-wide dither (sigma
 * 1.15 LSB, inside what N = 240 resolves), rounded as the converter does. */
static uint16_t dithered_code(double exact, unsigned k, unsigned n)
{
    return (uint16_t)lround(exact + ((k + 0.5) / n) * 4.0 - 2.0);
}
static void feed_cal_resistor(double r_ohm, unsigned n)
{
    const double exact = board_code_exact(r_ohm);
    for (unsigned k = 0; k < n; k++) conversion(word_of(dithered_code(exact, k, n)));
}
static float read_t(uint16_t code)
{
    rtd_sample_t s;
    conversion(word_of(code));
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    return s.t_c;
}
/* A power cycle of the board's RTD side: fresh MAX31865 model and HAL, the service bootstrapped again (the
 * store and its contents, and the state machine, are kept). */
static void restart_service(void)
{
    (void)hal_deinit();
    mock_spi_reset();
    TEST_ASSERT_EQUAL(HAL_OK, hal_init_mock());
    drdy.available = true;
    drdy.low = false;
    drdy.release_on_read = true;
    mock_timer_set_time(1000u);
    bootstrap_to_converting();
}

static void store_valid_record(float *gain_out)
{
    rtd_convert_params_t p = service_params();
    rtd_cal_record_t r = {.version = RTD_CAL_RECORD_VERSION, .channel = RTD_CAL_CH_PAN, .n = 240,
                          .r_cal_ohm = (float)cvd_r(200.0), .code_sigma = 1.0f, .board_temp_c = NAN};
    r.code_mean = (float)board_code_exact(r.r_cal_ohm);
    TEST_ASSERT_EQUAL_INT(RTD_GAIN_CAL_OK, rtd_convert_gain_cal(&p, r.code_mean, r.r_cal_ohm, &r.gain));
    rtd_cal_encode(&r, CS.blob[RTD_CAL_CH_PAN]);
    CS.len[RTD_CAL_CH_PAN] = RTD_CAL_RECORD_BYTES;
    CS.present[RTD_CAL_CH_PAN] = true;
    if (gain_out) *gain_out = r.gain;
}

void test_rtd_cal_load_states_at_bootstrap(void)
{
    rtd_sample_t s;
    float g = 0.0f, stored = 0.0f;
    rtd_cal_reject_t why;
    const uint16_t c250 = (uint16_t)lround(board_code_exact(cvd_r(250.0)));
    cal_setup();
    /* Missing: 1.0 and UNCALIBRATED, carried in every sample. */
    bootstrap_to_converting();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_UNCALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == 1.0f);
    const float t_uncal = read_t(c250);
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_UNCALIBRATED, s.cal_state);
    TEST_ASSERT_TRUE(fabs((double)t_uncal - board_truth_c(c250)) > 0.8); /* the 0.85 K this fixes */
    /* Valid: applied, the reading is corrected. */
    store_valid_record(&stored);
    restart_service();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == stored);
    TEST_ASSERT_TRUE(fabs((double)read_t(c250) - board_truth_c(c250)) < 0.01);
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, s.cal_state);
    /* Bad CRC: 1.0 and REJECTED (crc), the uncalibrated reading exactly. */
    CS.blob[RTD_CAL_CH_PAN][9] ^= 0x01u;
    restart_service();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECTED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, &why));
    TEST_ASSERT_TRUE(g == 1.0f);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECT_CRC, why);
    TEST_ASSERT_TRUE(read_t(c250) == t_uncal);
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECTED, s.cal_state);
    /* Bad version (valid CRC). */
    store_valid_record(NULL);
    CS.blob[RTD_CAL_CH_PAN][0] = 9u;
    {
        uint8_t *b = CS.blob[RTD_CAL_CH_PAN];
        const uint32_t crc = rtd_cal_crc32(b, 24);
        for (int i = 0; i < 4; i++) b[24 + i] = (uint8_t)(crc >> (8 * i));
    }
    restart_service();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECTED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, &why));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECT_VERSION, why);
    TEST_ASSERT_TRUE(g == 1.0f);
    /* NaN gain and an out-of-bound gain, each with a valid CRC. */
    {
        rtd_cal_record_t r;
        store_valid_record(NULL);
        TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECT_NONE, rtd_cal_decode(CS.blob[0], RTD_CAL_RECORD_BYTES, &r));
        r.gain = NAN;
        rtd_cal_encode(&r, CS.blob[0]);
        restart_service();
        TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECTED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, &why));
        TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECT_FIELDS, why);
        TEST_ASSERT_TRUE(g == 1.0f);
        r.gain = 1.006f * (float)(BOARD_RREF_OHM / 430.0);
        r.r_cal_ohm *= 1.006f;
        rtd_cal_encode(&r, CS.blob[0]);
        restart_service();
        TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECTED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, &why));
        TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECT_FACTOR, why);
        TEST_ASSERT_TRUE(g == 1.0f);
    }
    /* A store read error: 1.0 and its own state, never the record's factor. */
    store_valid_record(NULL);
    CS.fail_load = 1;
    restart_service();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_STORE_ERROR, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == 1.0f);
    TEST_ASSERT_TRUE(read_t(c250) == t_uncal);
}

void test_rtd_cal_refused_unless_power_stage_provably_off(void)
{
    cal_setup();
    bootstrap_to_converting();
    const float r200 = (float)cvd_r(200.0);
    /* INIT is not a safe state. */
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_REFUSED_NOT_SAFE, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    /* IDLE, but RUN_EN not provably low. */
    state_machine_force_state(STATE_IDLE);
    permit_off = false;
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_REFUSED_NOT_SAFE, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_REFUSED_NOT_SAFE, rtd_service_cal_clear(RTD_CAL_CH_PAN));
    /* No predicate installed: not provable either. */
    permit_off = true;
    rtd_service_set_cal_permit_off(NULL, NULL);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_REFUSED_NOT_SAFE, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    rtd_service_set_cal_permit_off(fake_permit_off, NULL);
    /* A heating state. */
    state_machine_force_state(STATE_PREHEAT);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_REFUSED_NOT_SAFE, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    /* Arguments and channel. */
    state_machine_force_state(STATE_IDLE);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_BAD_ARGS, rtd_service_cal_start(RTD_CAL_CH_FOOD, r200, 240, NAN));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_BAD_ARGS, rtd_service_cal_start(RTD_CAL_CH_PAN, NAN, 240, NAN));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_BAD_ARGS, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 0, NAN));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_BAD_ARGS, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, RTD_CAL_N_MAX + 1u, NAN));
    /* Accepted in IDLE with RUN_EN low; leaving IDLE mid-run aborts it and writes nothing. */
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_REFUSED_BUSY, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    feed_cal_resistor(r200, 100);
    state_machine_force_state(STATE_PAN_DET);
    feed_cal_resistor(r200, 1);
    rtd_cal_report_t rep;
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_ABORTED, rep.result);
    TEST_ASSERT_EQUAL_UINT(0u, CS.saves);
    TEST_ASSERT_FALSE(rtd_service_cal_busy());
    /* RUN_EN rising mid-run aborts too. */
    state_machine_force_state(STATE_IDLE);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    feed_cal_resistor(r200, 10);
    permit_off = false;
    feed_cal_resistor(r200, 1);
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_ABORTED, rep.result);
    TEST_ASSERT_EQUAL_UINT(0u, CS.saves);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_UNCALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, NULL, NULL));
}

void test_rtd_cal_fault_bit_during_sampling_writes_nothing(void)
{
    cal_setup();
    bootstrap_to_converting();
    state_machine_force_state(STATE_IDLE);
    const float r200 = (float)cvd_r(200.0);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, 240, NAN));
    feed_cal_resistor(r200, 120);
    mock_spi_set_register(RTD_DEV, MAX31865_REG_FAULT_STATUS, MAX31865_FAULT_HIGH_THRESHOLD);
    conversion((uint16_t)(word_of((uint16_t)lround(board_code_exact(r200))) | MAX31865_RTD_WORD_FAULT));
    rtd_cal_report_t rep;
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_FAULT, rep.result);
    TEST_ASSERT_EQUAL_HEX8(MAX31865_FAULT_HIGH_THRESHOLD, rep.fault_status);
    TEST_ASSERT_EQUAL_UINT(0u, CS.saves);
    float g = 0.0f;
    TEST_ASSERT_EQUAL_INT(RTD_CAL_UNCALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == 1.0f);
}

void test_rtd_cal_out_of_bound_result_keeps_the_old_factor(void)
{
    float stored = 0.0f, g = 0.0f;
    cal_setup();
    store_valid_record(&stored);
    uint8_t before[RTD_CAL_RECORD_BYTES];
    memcpy(before, CS.blob[RTD_CAL_CH_PAN], sizeof before);
    bootstrap_to_converting();
    state_machine_force_state(STATE_IDLE);
    const float r200 = (float)cvd_r(200.0);
    /* The resistor typed in is 1 % off the one fitted. */
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200 * 1.01f, 240, NAN));
    feed_cal_resistor(r200, 240);
    rtd_cal_report_t rep;
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_BAD_FACTOR, rep.result);
    TEST_ASSERT_EQUAL_INT(RTD_GAIN_CAL_OUT_OF_BOUND, rep.factor_status);
    TEST_ASSERT_EQUAL_UINT(0u, CS.saves);
    TEST_ASSERT_EQUAL_MEMORY(before, CS.blob[RTD_CAL_CH_PAN], sizeof before);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == stored && rep.gain == stored);
}

/* A noiseless resistor sits on the input until one conversion short of the frozen-code stop, then a run at
 * N = RTD_CAL_N_MAX (> the stop) finishes without tripping it; afterwards the stop is back with a full window. */
void test_rtd_cal_holds_off_frozen_stop_during_run(void)
{
    unsigned k;
    cal_setup();
    bootstrap_to_converting();
    state_machine_force_state(STATE_IDLE);
    const uint16_t c200 = (uint16_t)lround(board_code_exact(cvd_r(200.0)));
    for (k = 1u; k < RTD_FROZEN_CONVERSIONS; k++) conversion(word_of(c200)); /* operator delay before Enter */
    TEST_ASSERT_TRUE(rtd_service_is_ready());
    TEST_ASSERT_TRUE(RTD_CAL_N_MAX > RTD_FROZEN_CONVERSIONS);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING,
                          rtd_service_cal_start(RTD_CAL_CH_PAN, (float)cvd_r(200.0), RTD_CAL_N_MAX, 24.0f));
    for (k = 0u; k < RTD_CAL_N_MAX; k++) {
        conversion(word_of(c200));
        TEST_ASSERT_TRUE(rtd_service_is_ready());
    }
    rtd_cal_report_t rep;
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_OK, rep.result);
    TEST_ASSERT_EQUAL_UINT(RTD_CAL_N_MAX, rep.n);
    TEST_ASSERT_EQUAL_FLOAT(0.0f, rep.code_sigma);
    TEST_ASSERT_EQUAL_INT(STATE_IDLE, state_machine_get_state());
    /* The stop is back: the same frozen code trips it after a full window, not before. */
    for (k = 1u; k < RTD_FROZEN_CONVERSIONS; k++) {
        conversion(word_of(c200));
        TEST_ASSERT_TRUE(rtd_service_is_ready());
    }
    conversion(word_of(c200));
    TEST_ASSERT_EQUAL(FAULT_ADC_STUCK, state_machine_get_fault());
    TEST_ASSERT_FALSE(rtd_service_is_ready());
}

void test_rtd_cal_success_writes_verifies_applies_and_persists(void)
{
    float g = 0.0f;
    cal_setup();
    bootstrap_to_converting();
    state_machine_force_state(STATE_IDLE);
    const uint16_t c250 = (uint16_t)lround(board_code_exact(cvd_r(250.0)));
    const double err_before = fabs((double)read_t(c250) - board_truth_c(c250));
    const float r200 = (float)cvd_r(200.0);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, RTD_CAL_N_DEFAULT, 24.0f));
    TEST_ASSERT_TRUE(rtd_service_cal_busy());
    feed_cal_resistor(r200, RTD_CAL_N_DEFAULT);
    rtd_cal_report_t rep;
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_FALSE(rtd_service_cal_result(&rep)); /* once */
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_OK, rep.result);
    TEST_ASSERT_EQUAL_UINT(RTD_CAL_N_DEFAULT, rep.n);
    TEST_ASSERT_FLOAT_WITHIN(0.06f, 1.19f, rep.code_sigma); /* sqrt(4^2/12 + 1/12): dither plus rounding */
    TEST_ASSERT_TRUE(rep.mean_3sigma_lsb < 0.25f);
    TEST_ASSERT_EQUAL_UINT(1u, CS.saves);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == rep.gain);
    TEST_ASSERT_FLOAT_WITHIN(5e-6f, (float)(BOARD_RREF_OHM / 430.0), g);
    /* The record holds the run. */
    rtd_cal_record_t r;
    TEST_ASSERT_EQUAL_INT(RTD_CAL_REJECT_NONE, rtd_cal_decode(CS.blob[0], CS.len[0], &r));
    TEST_ASSERT_TRUE(r.gain == g && r.n == RTD_CAL_N_DEFAULT && r.board_temp_c == 24.0f && r.r_cal_ohm == r200);
    /* Applied live: R(250 degC) corrected. */
    const double err_after = fabs((double)read_t(c250) - board_truth_c(c250));
    TEST_ASSERT_TRUE(err_before > 0.8 && err_after < 0.01);
    rtd_sample_t s;
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, s.cal_state);
    /* And after a restart. */
    restart_service();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == rep.gain);
}

/* A store that fails the write, or does not hold what was written: the old factor stays applied. */
void test_rtd_cal_store_failure_keeps_the_old_factor(void)
{
    float stored = 0.0f, g = 0.0f;
    rtd_cal_report_t rep;
    const float r200 = (float)cvd_r(200.0);
    cal_setup();
    store_valid_record(&stored);
    bootstrap_to_converting();
    state_machine_force_state(STATE_IDLE);
    CS.fail_save = 1;
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200 * 1.002f, 240, NAN));
    feed_cal_resistor(r200, 240);
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_STORE_FAILED, rep.result);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == stored && rep.gain == stored);
    CS.corrupt_save = 1;
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200 * 1.002f, 240, NAN));
    feed_cal_resistor(r200, 240);
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_VERIFY_FAILED, rep.result);
    TEST_ASSERT_TRUE(rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL) == RTD_CAL_CALIBRATED && g == stored);
}

void test_rtd_cal_clear_returns_to_unity(void)
{
    float g = 0.0f;
    cal_setup();
    store_valid_record(NULL);
    bootstrap_to_converting();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_CALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, NULL, NULL));
    /* Refused outside the safe state. */
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_REFUSED_NOT_SAFE, rtd_service_cal_clear(RTD_CAL_CH_PAN));
    TEST_ASSERT_EQUAL_UINT(0u, CS.erases);
    state_machine_force_state(STATE_IDLE);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_OK, rtd_service_cal_clear(RTD_CAL_CH_PAN));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_UNCALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
    TEST_ASSERT_TRUE(g == 1.0f && !CS.present[RTD_CAL_CH_PAN]);
    rtd_sample_t s;
    (void)read_t(13000u);
    TEST_ASSERT_TRUE(rtd_service_latest_sample(&s));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_UNCALIBRATED, s.cal_state);
    restart_service();
    TEST_ASSERT_EQUAL_INT(RTD_CAL_UNCALIBRATED, rtd_service_cal_state(RTD_CAL_CH_PAN, &g, NULL));
}

/* End to end: the simulated board calibrated through the service, then read through it, stays within
 * the 0.01 K float-mean target for every code it produces from 200 to 250 degC. */
void test_rtd_cal_end_to_end_board_within_10_mk(void)
{
    cal_setup();
    bootstrap_to_converting();
    state_machine_force_state(STATE_IDLE);
    const float r200 = (float)cvd_r(200.0);
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_RUNNING, rtd_service_cal_start(RTD_CAL_CH_PAN, r200, RTD_CAL_N_DEFAULT, NAN));
    feed_cal_resistor(r200, RTD_CAL_N_DEFAULT);
    rtd_cal_report_t rep;
    TEST_ASSERT_TRUE(rtd_service_cal_result(&rep));
    TEST_ASSERT_EQUAL_INT(RTD_CAL_RUN_OK, rep.result);
    const uint16_t lo = (uint16_t)floor(board_code_exact(cvd_r(200.0)));
    const uint16_t hi = (uint16_t)ceil(board_code_exact(cvd_r(250.0)));
    double worst = 0.0;
    for (uint16_t c = lo; c <= hi; c++) {
        const double e = fabs((double)read_t(c) - board_truth_c(c));
        if (e > worst) worst = e;
    }
    printf("end to end: %u codes, worst |error| %.5f K, gain %.7f, code sigma %.3f\n", (unsigned)(hi - lo + 1u),
           worst, (double)rep.gain, (double)rep.code_sigma);
    TEST_ASSERT_TRUE(worst < 0.01);
}

void run_max31865_tests(void)
{
    RUN_TEST(test_max31865_init_writes_c46_threshold_words_and_bias_only);
    RUN_TEST(test_max31865_high_threshold_fault_reaches_terminal_open_path);
    RUN_TEST(test_max31865_low_threshold_fault_reaches_terminal_short_path);
    RUN_TEST(test_max31865_non_threshold_fault_fails_closed_as_probe_open);
    RUN_TEST(test_max31865_manual_cycle_config_words);
    RUN_TEST(test_max31865_status_read_failure_fails_closed_as_probe_open);
    RUN_TEST(test_rtd_service_bootstrap_failure_fails_closed_from_control_task);
    RUN_TEST(test_rtd_service_requires_drdy_source);
    RUN_TEST(test_rtd_config_words_are_4wire_60hz);
    RUN_TEST(test_rtd_service_manual_cycle_waits_are_timed_not_counted);
    RUN_TEST(test_rtd_service_startup_cycle_then_conversions);
    RUN_TEST(test_rtd_service_startup_fault_cycle_reports_fault);
    RUN_TEST(test_rtd_service_fault_cycle_never_finishing_fails_closed);
    RUN_TEST(test_rtd_service_stopped_clock_fails_closed);
    RUN_TEST(test_rtd_service_failed_step_write_aborts);
    RUN_TEST(test_rtd_service_restart_write_failure_fails_closed);
    RUN_TEST(test_rtd_service_no_cycle_while_converting);
    RUN_TEST(test_rtd_startup_runs_to_first_word);
    RUN_TEST(test_state_machine_tick_without_reading_is_a_probe_fault);
    RUN_TEST(test_rtd_startup_reports_power_up_fault);
    RUN_TEST(test_rtd_startup_silent_converter_is_bounded);
    RUN_TEST(test_rtd_startup_failed_bootstrap_reports);
    RUN_TEST(test_rtd_service_conversion_reads_word_and_releases_drdy);
    RUN_TEST(test_rtd_service_real_time_age);
    RUN_TEST(test_rtd_service_word_ages_out_when_conversions_stop);
    RUN_TEST(test_rtd_service_fault_mid_conversion_reports_and_keeps_converting);
    RUN_TEST(test_rtd_service_input_low_bits_are_short);
    RUN_TEST(test_rtd_service_sample_is_converted_with_cr7);
    RUN_TEST(test_rtd_service_flagged_sample_keeps_code_and_status);
    RUN_TEST(test_rtd_service_frozen_code_is_adc_stuck);
    RUN_TEST(test_rtd_cal_load_states_at_bootstrap);
    RUN_TEST(test_rtd_cal_refused_unless_power_stage_provably_off);
    RUN_TEST(test_rtd_cal_fault_bit_during_sampling_writes_nothing);
    RUN_TEST(test_rtd_cal_out_of_bound_result_keeps_the_old_factor);
    RUN_TEST(test_rtd_cal_holds_off_frozen_stop_during_run);
    RUN_TEST(test_rtd_cal_success_writes_verifies_applies_and_persists);
    RUN_TEST(test_rtd_cal_store_failure_keeps_the_old_factor);
    RUN_TEST(test_rtd_cal_clear_returns_to_unity);
    RUN_TEST(test_rtd_cal_end_to_end_board_within_10_mk);
    RUN_TEST(test_rtd_reset_needs_a_clean_cycle_and_a_clean_conversion);
    RUN_TEST(test_rtd_reset_refused_by_a_flagged_cycle);
    RUN_TEST(test_rtd_reset_refused_by_a_flagged_conversion_after_the_cycle);
    RUN_TEST(test_rtd_reset_refused_after_a_power_up_fault);
    RUN_TEST(test_rtd_service_fault_bit_with_clean_status_fails_closed_open);
    RUN_TEST(test_rtd_service_drdy_stuck_low_is_one_conversion);
    RUN_TEST(test_rtd_service_failed_data_read_invalidates_word);
    RUN_TEST(test_max31865_rref_matches_threshold_words);
}
