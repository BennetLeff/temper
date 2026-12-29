/**
 * @file main.c
 * @brief Main entry point for induction cooker firmware
 * 
 * ESP-IDF application for ESP32-S3 based induction cooker.
 * 
 * Features:
 * - State machine for cooking operations
 * - PID temperature control
 * - Native-21 tank frequency control in the power binding
 * - Pan detection
 * - Safety monitoring with watchdog
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_system.h"
#include "esp_task_wdt.h"
#include "nvs_flash.h"

#include "state_machine.h"
#include "hal.h"
#include <math.h>
#include "food_rtd.h"
#include "controller_board.h"
#include "esp_timer.h"
#include "rtd_service.h"
#include "rtd_cal_console.h"
#include "diag_console.h"
#include "platform_esp32.h" /* UI board: fascia temperature, knob state */
#include "power_service.h"
#include "../components/control/bench_cooker.h"
#include "../components/control/box_fans.h"
#include "sdkconfig.h"
#include "config.h"
#include "power_arm.h"
#if CONFIG_TEMPER_POWER_HW_BINDING
#include "n21_hw.h"
#endif
/* These will be included when components are built */
/* #include "pan_detect.h" */
/* #include "pid_control.h" */
#include "../components/safety/safety.h"

static const char *TAG = "main";
/* One edge per completed monitor pass, consumed after the control pass and only
 * while the pan RTD service has a recent, healthy conversion. */
static atomic_bool monitor_progress;

/* MAX31865 DRDY is TCA9555 P07 on the controller (layout L2, DECISIONS C23). The control task
 * refreshes the expander snapshot first thing every tick; only a snapshot from this tick counts.
 * refresh: re-poll the expander now (control task, after a data read, to confirm DRDY released). */
static bool expander_drdy_level(void *context, bool refresh, bool *drdy_low)
{
    (void)context;
    ctrl_exp_cache_t c;
    if (refresh && !ctrl_board_poll_expander()) return false;
    (void)ctrl_board_expander(&c);
    if (!ctrl_exp_fresh(&c, (uint64_t)esp_timer_get_time(), 10000u)) return false;
    *drdy_low = ctrl_exp_decode(c.raw).rtd_drdy;
    return true;
}

static bool cal_permit_off(void *context)
{
    (void)context;
    return ctrl_board_run_en_low() && !power_stage_armed(); /* the result is written to flash */
}

/* The pan RTD's calibration state, once at boot: anything but CALIBRATED is a warning or an error. */
static void log_pan_cal_state_once(void)
{
    float g = 1.0f;
    rtd_cal_reject_t why = RTD_CAL_REJECT_NONE;
    rtd_cal_state_t st = rtd_service_cal_state(RTD_CAL_CH_PAN, &g, &why);
    if (st == RTD_CAL_CALIBRATED)
        ESP_LOGI(TAG, "pan RTD calibrated: gain %.7f", (double)g);
    else if (st == RTD_CAL_UNCALIBRATED)
        ESP_LOGW(TAG, "pan RTD UNCALIBRATED (no record): gain 1.0; R39 0.1 %% + reference copper uncorrected, ~0.85 K at 250 C");
    else if (st == RTD_CAL_REJECTED)
        ESP_LOGE(TAG, "pan RTD calibration record REJECTED (%s): gain 1.0", rtd_cal_reject_name(why));
    else
        ESP_LOGE(TAG, "pan RTD calibration store unreadable: gain 1.0");
}

/* One control period, with a fresh expander snapshot for DRDY (rtd_service_startup). */
static void rtd_startup_step(void *context)
{
    (void)context;
    vTaskDelay(pdMS_TO_TICKS(10));
    (void)ctrl_board_poll_expander();
}

/* Task priorities */
#define CONTROL_TASK_PRIORITY   (configMAX_PRIORITIES - 1)  /* Highest */
#define UI_TASK_PRIORITY        (configMAX_PRIORITIES - 3)
#define MONITOR_TASK_PRIORITY   (configMAX_PRIORITIES - 2)

/* Task stack sizes */
#define CONTROL_TASK_STACK_SIZE 4096
#define UI_TASK_STACK_SIZE      2048
#define MONITOR_TASK_STACK_SIZE 4096 /* bench console status dump (diag_console.c) formats floats here */

/* Control loop timing */
#define CONTROL_LOOP_PERIOD_MS  10  /* 100 Hz */
#define UI_LOOP_PERIOD_MS       50  /* 20 Hz */
#define MONITOR_LOOP_PERIOD_MS  100 /* 10 Hz */

/**
 * @brief Main control loop task
 * 
 * Runs at 100Hz, handles:
 * - State machine updates
 * - PID temperature control
 */
static void control_task(void *arg) {
    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    ESP_LOGI(TAG, "Control task started");
    
    TickType_t xLastWakeTime = xTaskGetTickCount();
    const TickType_t xFrequency = pdMS_TO_TICKS(CONTROL_LOOP_PERIOD_MS);
    
    while (1) {
        /* One I2C read of the TCA9555 inputs per tick: RTD DRDY (P07), SUP_RUN_OK (P14) and the
         * fault read-backs. A failed read ages the snapshot out; consumers then read "not ok". */
        (void)ctrl_board_poll_expander();

        /* MAX31865 SPI and resulting state changes stay in this task so it is
         * the sole state-machine owner. */
        rtd_service_control_tick();
        rtd_cal_console_control_tick(); /* CR-2 bench calibration commands, in rtd_service's task */
        diag_console_control_tick();    /* bench console: publishes the pan RTD sample for "diag status" */

        /* Update the state machine and temperature requests. */
#if CONFIG_TEMPER_POWER_MODE_BENCH
        /* Process expiry before evaluating a PERMIT change due to the independent timer. */
        bench_control_tick();
#endif
        state_machine_update();
        power_service_tick();
        power_relay_tick();
        rtd_sample_t pan;
        bool fresh = rtd_service_latest_sample(&pan) && pan.spi_ok && !pan.fault_status &&
                     isfinite(pan.t_c) && pan.r_ohm > RTD_SHORT_FAULT_OHM &&
                     pan.r_ohm < RTD_OPEN_FAULT_OHM;
        state_machine_control_complete(atomic_exchange(&monitor_progress, false), fresh);
        /* Report progress even when a latched fault returns early from the state machine. */
        ESP_ERROR_CHECK(esp_task_wdt_reset());
        
        /* Wait for next period */
        vTaskDelayUntil(&xLastWakeTime, xFrequency);
    }
}

/**
 * @brief UI handling task
 * 
 * Runs at 20Hz, handles:
 * - Button inputs
 * - Display updates
 * - User feedback
 */
static void ui_task(void *arg) {
    ESP_LOGI(TAG, "UI task started");
    
    TickType_t xLastWakeTime = xTaskGetTickCount();
    const TickType_t xFrequency = pdMS_TO_TICKS(UI_LOOP_PERIOD_MS);
    
    while (1) {
        /* Handle button presses, update display */
        /* ui_update(); */
        
        /* Wait for next period */
        vTaskDelayUntil(&xLastWakeTime, xFrequency);
    }
}

/**
 * @brief Safety monitor task
 * 
 * Runs at 10Hz, handles:
 * - Temperature monitoring
 * - Current monitoring
 * - Fan status
 * - Safety interlocks
 */
extern void thermal_blower_tick(void); /* thermal_io.c */
extern void thermal_board_fan_note(bool turning, bool well); /* thermal_io.c; well: at 90 % of its speed or more */
extern float thermal_box_fan_speed(void); /* thermal_io.c: the order, 1 = full */
extern float thermal_box_fan_judged(void); /* what the fans can have reached */

extern bool read_bay_temperature(float *temp_c); /* thermal_io.c */

static void monitor_task(void *arg) {
    ESP_ERROR_CHECK(esp_task_wdt_add(NULL));
    ESP_LOGI(TAG, "Monitor task started");
    
    TickType_t xLastWakeTime = xTaskGetTickCount();
    const TickType_t xFrequency = pdMS_TO_TICKS(MONITOR_LOOP_PERIOD_MS);
    uint32_t face_fan_ticks = 0;
    unsigned face_fan_logs = 0;
    
    while (1) {
        /* Bench console "diag ...": ends any override whose gate (RUN_EN low, IDLE / FAULT /
         * RUNAWAY_FAULT) or 60 s limit has gone, before the blower and face fan below use it; runs one
         * slice of an I2C scan (outside the food-probe hold). */
        diag_console_tick();

        /* L3 blower (DECISIONS C28): fan law, FAN_OFF, FG tach, stall derate, coil derate
         * (thermal_io.c / thermal_mgmt.c blower_ctrl_step()). 100 ms = its BLOWER_TICK_S. */
        thermal_blower_tick();

        /* F5: confirm the TCA9555 P06 latch (re-apply the register plan after a reset or an expander
         * error) outside the hold and right before it, so the select inside the hold stays one write. */
        (void)ctrl_board_expander_service();

        /* Sounder J17 (P03): alarms only. Its first write after a restart is off, in the expander's boot plan. */
        (void)ctrl_board_sounder(state_machine_sounder());

        /* C51 food probe (J9): at most one short RTD-bus hold per tick (rtd_food_service.h). */
        food_rtd_tick();

        /* Bench console reader: "rtdcal pan ..." lines run by the control task, "diag ..." lines here. */
        rtd_cal_console_poll();

        /* C51 face fan (J15): full drive until the bay-NTC fan law exists (or a gated, self-expiring bench
         * override: diag_console.h, applied at once when it starts or ends). Serviced once a second; the
         * EMC2301 watchdog takes it to 100 % if this task stops for 4 s. */
        bool fan_changed = false;
        uint8_t fan_drive = diag_console_facefan_drive(&fan_changed);
#if CONFIG_TEMPER_BENCH_COOKER
        /* Both box fans take this drive. A speed-up is written now, a slow-down with the next service. */
        static uint8_t fan_was = 0u; /* the chip starts at 0 %: write its first speed on the first tick */
        float fan_speed = thermal_box_fan_speed();
        if (fan_drive == EMC2301_DRIVE_FULL) fan_drive = box_fans_drive(fan_speed);
        fan_changed |= fan_drive > fan_was;
#endif
        bool fan_due = false;
        if (box_fans_service(&face_fan_ticks, EMC2301_SERVICE_PERIOD_MS / MONITOR_LOOP_PERIOD_MS, fan_changed, &fan_due)) {
            emc2301_poll_t fan2 = {0};
            bool fan_ok = ctrl_board_face_fan_service(fan_drive, &fan2);
#if CONFIG_TEMPER_BENCH_COOKER
            fan_was = fan_ok ? fan_drive : 0u; /* an unwritten speed-up is tried again on the next tick */
            if (fan_due) thermal_board_fan_note(fan_ok && box_fans_count_ok(fan2.tach_count, thermal_box_fan_judged()),
                                                fan_ok && box_fans_count_well(fan2.tach_count, thermal_box_fan_judged()));
#endif
            /* Bench record for the bay fan law (none yet): bay temperature and fan TACH every 10 s. */
            if (fan_due && ++face_fan_logs >= 10u) {
                face_fan_logs = 0;
                float bay_c = NAN;
                bool bay_ok = read_bay_temperature(&bay_c);
                float food_c = NAN;
                rtd_food_state_t food = food_rtd_read(&food_c);
                /* Pan calibration state: an aligned word written by the control task; a log read. */
                float pan_gain = 1.0f;
                rtd_cal_state_t pan_cal = rtd_service_cal_state(RTD_CAL_CH_PAN, &pan_gain, NULL);
                /* UI board Rev 2: fascia TMP122 (U10) and the knob (U25), for bring-up records. */
                float fascia_c = NAN;
                bool fascia_ok = platform_ui_fascia_temperature(&fascia_c);
                bool knob_pushed = false;
                knob_state_t knob = platform_ui_knob_state(&knob_pushed);
                ESP_LOGI(TAG, "bay %s %.1f C, fascia %s %.1f C, face fan %s drive %u tach %u, food probe "
                              "state %d %.2f C, pan rtd %s gain %.7f, knob %s%s",
                         bay_ok ? "ok" : "no reading", (double)bay_c, fascia_ok ? "ok" : "no reading",
                         (double)fascia_c, fan_ok ? "ok" : "unserviced", (unsigned)fan2.drive,
                         (unsigned)fan2.tach_count, (int)food, (double)food_c, rtd_cal_state_name(pan_cal),
                         (double)pan_gain, knob_state_name(knob), knob_pushed ? " pushed" : "");
            }
        }

        atomic_store(&monitor_progress, true);
        ESP_ERROR_CHECK(esp_task_wdt_reset());
        
        /* Wait for next period */
        vTaskDelayUntil(&xLastWakeTime, xFrequency);
    }
}

/**
 * @brief Initialize NVS (Non-Volatile Storage)
 */
static void init_nvs(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);
}

/**
 * @brief Initialize all peripherals
 */
static void init_peripherals(void) {
    ESP_LOGI(TAG, "Initializing peripherals...");

    /* Controller board first: RUN_EN (GPIO14) preset low and made an output, IL_WDI and UI D/C
     * (strap GPIO45) preset low, I2C to the TCA9555 on SDA 37 / SCL 0, UI SPI3 bus. The console is
     * USB-Serial-JTAG: GPIO44 (U0RXD) is UI MISO (DECISIONS C26). */
    if (!ctrl_board_init()) {
        (void)ctrl_board_run_en_kill();
        ESP_LOGE(TAG, "controller board init incomplete; RUN_EN stays low");
    }
    (void)ctrl_board_poll_expander();

    if (hal_init() != HAL_OK) {
        /* rtd_service_control_tick() will fail closed before the power stage
         * can run. Continue initialization only to preserve the boot owner. */
        ESP_LOGE(TAG, "HAL initialization failed");
    }
    
    /* Initialize ADC for temperature sensing */
    /* adc_init(); */
    
    /* Inhibited until a reviewed full-bridge board binding is installed. */
    power_service_bootstrap();
    
    /* Board-owned SPI2/MAX31865 bootstrap (SCK 11, SDI 13, SDO 12, CS 10, mode 3). DRDY is
     * expander P07, sampled by the control task; GPIO9 is the rim NTC ADC on this board. */
    rtd_service_set_drdy_source(expander_drdy_level, NULL);
    /* CR-2 pan gain calibration: NVS record (nvs_flash_init() ran in init_nvs), applied by the bootstrap
     * only if it validates; bench runs only while RUN_EN provably reads low (rtd_service.h). */
    rtd_service_set_cal_store(rtd_cal_nvs_store());
    rtd_service_set_cal_permit_off(cal_permit_off, NULL);
    if (rtd_service_bootstrap() != HAL_OK) {
        ESP_LOGE(TAG, "MAX31865 bootstrap failed; control task will fail closed");
    }
    log_pan_cal_state_once();
    if (!rtd_cal_console_init()) ESP_LOGE(TAG, "rtdcal console queue not created: bench calibration unavailable");

#if CONFIG_TEMPER_POWER_HW_BINDING
    /* Native-21 binding (components/power/COMMISSIONING.md). Default mode INHIBITED: pads low,
     * acquisition for telemetry only. It binds the power service only in the COMMISSIONED mode;
     * power_service_tick() stays in the control task as the adapter's sole owner. */
    bool (*permit)(void) = NULL;
#if CONFIG_TEMPER_POWER_MODE_BENCH
    permit = bench_application_permit;
#endif
    if (n21_hw_start(permit) == N21_INIT_ERROR) {
        (void)ctrl_board_run_en_kill();
        ESP_LOGE(TAG, "power acquisition unavailable; diagnostics only");
    }
#endif

    ESP_LOGI(TAG, "Peripherals initialized");
}

/**
 * @brief Application entry point
 */
void app_main(void) {
    ESP_LOGI(TAG, "=================================");
    ESP_LOGI(TAG, "  Induction Cooker Firmware");
    ESP_LOGI(TAG, "  Version: 1.0.0");
    ESP_LOGI(TAG, "=================================");
    
    /* Initialize NVS */
    init_nvs();
    
    /* Initialize peripherals */
    init_peripherals();
    
    /* state_init_entry sets the POST timeout, so initialize/reconfigure TWDT first. */
    safety_wdt_init();

    /* Initialize state machine */
    state_machine_init();
    
    /* Initialize external hardware watchdog (TPS3823A-33)
     * CRITICAL: Must be called before control task starts!
     * This configures the WDI GPIO that the control task toggles.
     * See SAFETY_INTERLOCK_DESIGN.md Section 7. */
    watchdog_hardware_init();
    

    
    /* Check boot reason (watchdog reset handling) */
    check_boot_reason();
    
    /* Power-up fault cycle and first pan reading (~0.1 s) before anything runs the state machine: a
     * tick without a reading latches the runaway boundary. A fault here is latched as usual. */
    if (!rtd_service_startup(rtd_startup_step, NULL)) {
        ESP_LOGE(TAG, "no pan RTD reading at startup");
    }

    /* Create control task (highest priority) */
    ESP_ERROR_CHECK(xTaskCreatePinnedToCore(
        control_task,
        "control",
        CONTROL_TASK_STACK_SIZE,
        NULL,
        CONTROL_TASK_PRIORITY,
        NULL,
        1  /* Pin to Core 1 */
    ) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    
    /* Create UI task */
    ESP_ERROR_CHECK(xTaskCreatePinnedToCore(
        ui_task,
        "ui",
        UI_TASK_STACK_SIZE,
        NULL,
        UI_TASK_PRIORITY,
        NULL,
        0  /* Pin to Core 0 */
    ) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    
    /* Create safety monitor task */
    ESP_ERROR_CHECK(xTaskCreatePinnedToCore(
        monitor_task,
        "monitor",
        MONITOR_TASK_STACK_SIZE,
        NULL,
        MONITOR_TASK_PRIORITY,
        NULL,
        0  /* Pin to Core 0 */
    ) == pdPASS ? ESP_OK : ESP_ERR_NO_MEM);
    
    ESP_LOGI(TAG, "All tasks started successfully");
    
    /* Main loop - just idle, tasks handle everything */
    while (1) {
        vTaskDelay(pdMS_TO_TICKS(1000));
    }
}
