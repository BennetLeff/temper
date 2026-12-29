#ifndef TEMPER_CONTROLLER_PINS_H
#define TEMPER_CONTROLLER_PINS_H
/*
 * Integrated SELV controller (zapote/controller) pin map: the single source of truth for every
 * ESP32-S3 GPIO, ADC1 channel and TCA9555 expander bit the firmware uses on this board.
 *
 * Source: branch controller-layout, zapote/controller/elec/src/controller.ato (U4 "GPIO map" and
 * U8 expander blocks), DECISIONS C2, C3, C20, C23 (RUN_EN), C26 (R33 UI bus), C27 (R36 rim NTC)
 * C28 (L3 blower) and C33 (stage 16: BLW_PG on expander P16). Layout L2 = R33 rebase + R36 rim
 * NTC; the L3 delta (blower PWM on GPIO46 until controller R2, tach on GPIO3, FAN_OFF on expander P15) is included
 * and marked L3.
 *
 * Naming rule (checked by firmware/tools/check_controller_pinmap.py against the ato):
 *   CTRL_GPIO_<NET>  = GPIO number of the ato net <net> on the module (mcu.IOn / RXD0 / TXD0)
 *   CTRL_EXP_<NET>   = TCA9555 bit of the ato net <net>, 0..15 (Pxy -> 8*x + y)
 *   CTRL_ADC1_CH_<NET> = ADC1 channel of an analog net (ESP32-S3: GPIOn -> ADC1_CH(n-1))
 * Only numeric defines take part in the cross-check; aliases are defined from them.
 *
 * This is NOT the legacy elec/ board map (temper_pins.h), which stays unchanged for the tools
 * that read it. Controller firmware must not include temper_pins.h.
 *
 * Strap pins (ESP32-S3 DS Table 2-1; checked by firmware/test/test_controller_pins.c):
 *   GPIO0  I2C SCL. 4.7 k external pull-up holds SPI boot (1). Open-drain only, never an
 *          internal pull-down; the debug header may pull it low for download.
 *   GPIO3  Blower tach input. JTAG-select strap only with the STRAP_JTAG_SEL eFuse burnt (never).
 *   GPIO45 UI OLED D/C. 100 k external pull-down: VDD_SPI must read 0 (3.3 V flash). NEVER an
 *          internal pull-up, and the UI board must not pull D/C up.
 *   GPIO46 EN_24V (controller R2): high closes relay K2 in the power board's 24 V. Two 100 k external
 *          pull-downs: with GPIO0 low the ROM needs 0 here for USB download; with GPIO0 high it does not
 *          matter. Never an internal pull-up, never LEDC. Reset, brown-out, no module = K2 open.
 *          Before R2 this pin was FAN_PWM; on an R1 board it slows the left fan.
 */

/* ---------------------------------------------------------------- J4 bridge drive (C2) */
#define CTRL_GPIO_PWM_HA_MCU        4   /* J4.5, 10 k pull-down */
#define CTRL_GPIO_PWM_LA_MCU        5   /* J4.6 */
#define CTRL_GPIO_PWM_HB_MCU       15   /* J4.7 */
#define CTRL_GPIO_PWM_LB_MCU       16   /* J4.8 */

/* ---------------------------------------------------------------- interlock (C2, C4, C23) */
#define CTRL_GPIO_IL_RESET_N       17   /* reset request, falling edge, idle high */
#define CTRL_GPIO_IL_WDI           18   /* heartbeat of the watchdog U21, a MAX823 (state machine); R69, 1 k to ground, so an idle pin does not stop it */
#define CTRL_GPIO_RUN_EN           14   /* C23: PERMIT = latch AND RUN_EN (U37). 4.7 k pull-down
                                         * (R102); high = permitted. Output, push-pull, preset low.
                                         * Firmware can only REMOVE permission with it. */
#define CTRL_GPIO_BUS_FAULT_RB     21   /* via SN74LVC244A, high = fault */
#define CTRL_GPIO_BIAS_GOOD_RB     35   /* J4.1 from the power board (BIAS_GOOD = bias_ok AND PERMIT): 10 k series, 1 nF at the pin,
                                         * 1 M pull-down at J4. High-Z input, never an internal pull (power-stage DECISIONS 67).
                                         * Moved here from RAIL_OK_RB (now expander P02) by the J13 rail merge. */
#define CTRL_GPIO_PERMIT_RB        36   /* final PERMIT (after U37), high = permitted */

/* ---------------------------------------------------------------- RTD / U15 bus, SPI2 (C20) */
#define CTRL_GPIO_RTD_CS_N         10
#define CTRL_GPIO_RTD_SCK          11
#define CTRL_GPIO_RTD_SDO          12   /* MISO */
#define CTRL_GPIO_RTD_SDI          13   /* MOSI */
#define CTRL_GPIO_EXT_ADC_CS_N     42   /* U15, 10 k pull-up */
#define CTRL_RTD_SPI_MODE           3   /* shared by the MAX31865 and U15 (C20) */
/* U15 is an MCP3208 since controller R2 (MCP3202 before: other command bits). Full scale is the 3.3 V supply. */
#define CTRL_U15_CH_RMS             0   /* AD8436 tank rms, as before */
#define CTRL_U15_CH_REF             1   /* LM4040 2.500 V, as before: gives the supply */
#define CTRL_U15_CH_AIR             2   /* air bead J2.4, 10 k pull-up */
#define CTRL_U15_CH_V15             3   /* v15_selv times CTRL_V15_DIV */
#define CTRL_U15_CH_SINK            4   /* heatsink bead after its filter and buffer, no divider */
#define CTRL_U15_CH_COIL            5   /* coil bead, the same */
#define CTRL_U15_CH_RIM             6   /* rim bead straight, through 10 k */
#define CTRL_V15_DIV        0.10794f    /* 12.1 k / (100 k + 12.1 k) */

/* ---------------------------------------------------------------- zero-cross captures */
#define CTRL_GPIO_CT_ZC_MCU        38   /* J4.13, TLV3201 push-pull */
#define CTRL_GPIO_LINE_ZC_MCU      39   /* J4.16, high near the line zero */

/* ---------------------------------------------------------------- ADC1 (C12, C27) */
#define CTRL_GPIO_CT_MON_ADC        1
#define CTRL_GPIO_VBUS_ADC          2
#define CTRL_GPIO_HS_ADC            6   /* heatsink NTC (thermal-sense block) */
#define CTRL_GPIO_COIL_ADC          7   /* coil NTC (thermal-sense block) */
#define CTRL_GPIO_BAY_ADC           8   /* J14, 47 k pull-up, 100 k and 10 nF (R2): s59's wall-current sensor */
#define CTRL_GPIO_RIM_ADC           9   /* R36 rim NTC (C27), built like the coil channel */
#define CTRL_ADC1_CH_CT_MON_ADC     0
#define CTRL_ADC1_CH_VBUS_ADC       1
#define CTRL_ADC1_CH_HS_ADC         5
#define CTRL_ADC1_CH_COIL_ADC       6
#define CTRL_ADC1_CH_BAY_ADC        7
#define CTRL_ADC1_CH_RIM_ADC        8

/* ---------------------------------------------------------------- I2C to the TCA9555 (C27) */
#define CTRL_GPIO_I2C_SDA          37   /* GPIO matrix, no strap; 4.7 k external pull-up */
#define CTRL_GPIO_BOOT_IO0          0   /* I2C SCL on the boot strap (net I2C_SCL_BOOT) */
#define CTRL_GPIO_I2C_SCL          CTRL_GPIO_BOOT_IO0
#define CTRL_I2C_HZ            400000
#define CTRL_TCA9555_ADDR        0x20   /* A2..A0 = 0 */

/* ---------------------------------------------------------------- UI bus J7, SPI3 (C26) */
#define CTRL_GPIO_UI_SCK           40
#define CTRL_GPIO_UI_MOSI          41
#define CTRL_GPIO_UI_MISO          44   /* the module's RXD0 / U0RXD: UART0 console is NOT usable */
#define CTRL_GPIO_UI_CS_OLED_N     47   /* 10 k pull-up here */
#define CTRL_GPIO_UI_CS_EXP_N      48   /* 10 k pull-up here; MCP23S08 on the UI board */
#define CTRL_GPIO_UI_DC            45   /* strap, see above */

/* ---------------------------------------------------------------- relay K2 and fan 1 (J10) */
#define CTRL_GPIO_EN_24V           46   /* R2: Q3's gate; high = K2 closed. Strap, see above */
#define CTRL_GPIO_FAN_TACH          3   /* FG, open collector, 1 k / 1 nF, PCNT; 0 Hz = stalled */

/* ---------------------------------------------------------------- console / debug (C26) */
#define CTRL_GPIO_USB_DN           19   /* USB-Serial-JTAG: console and download */
#define CTRL_GPIO_USB_DP           20
#define CTRL_GPIO_UART_TX          43   /* module TXD0, ROM log only (J11.3) */
/* GPIO44 (U0RXD) is UI_MISO, so the UART0 console must stay disabled; sdkconfig.defaults selects
 * CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG. Checked by test_controller_pins.c. */
#define CTRL_CONSOLE_UART0_ALLOWED  0

/* ---------------------------------------------------------------- TCA9555 bits (C23, C26-C28, C33) */
#define CTRL_EXP_CM_HA_OK_RB        0   /* P00, C39 capacitive-mode detector, leg A high side: 1 = healthy (diagnostic) */
#define CTRL_EXP_CM_LA_OK_RB        1   /* P01, C39, leg A low side: 1 = healthy (diagnostic) */
#define CTRL_EXP_RAIL_OK_RB         2   /* P02, TPS3703 window, high = ok (moved off GPIO35 by the J13 rail merge). RAIL_OK is
                                         * hardware-latched (RAIL_FAULT); this is the read-back only, read from the expander cache. */
#define CTRL_EXP_SOUNDER            3   /* P03 (R2): high = sounder J17 on. 10 k pull-down: silent while the pin is an input */
#define CTRL_EXP_RTD_DRDY           7   /* P07, MAX31865 DRDY, active low (moved off GPIO14, C23) */
#define CTRL_EXP_LATCHED_FAULT_RB   8   /* P10, high = latched fault (interlock QBAR) */
#define CTRL_EXP_RTD_FAULT_RB       9   /* P11, high = RTD_HW_FAULT */
#define CTRL_EXP_HS_FAULT_RB       10   /* P12, high = heatsink trip */
#define CTRL_EXP_COIL_FAULT_RB     11   /* P13, high = coil trip */
#define CTRL_EXP_SUP_RUN_OK_RB     12   /* P14, high = TPS3823 run ok (C27). In the trip path: wdt_good -> U25 -> U22,
                                         * so about 1 s without a good pan-sensor sample latches the interlock. */
#define CTRL_EXP_FAN_OFF           13   /* P15, L3: high = blower buck off; 10 k gate pull-down
                                         * keeps the blower running while the pin is an input */
#define CTRL_EXP_BLW_PG            14   /* P16, stage 16 (C33): high = blower supply PS3 present.
                                         * 20 k / 4.7 k from V15_BLW at J13: >= 2.74 V with PS3 on,
                                         * <= 0.30 V without it (controller_calcs.py blw_pg()).
                                         * Input only: CONFIG1 bit 6 is never cleared. */
#define CTRL_EXP_RTD_FOOD_DRDY_N    5   /* P05, food-probe MAX31865 DRDY#, active low (C51); input, 10 k pull-up not fitted: the part drives it */
#define CTRL_EXP_RTD_FOOD_CS_N      6   /* P06, food-probe MAX31865 CS# (C51). An input (R136 10 k to v3v3 deselects) except
                                         * during one U50 transfer, when it drives its latch 0 (rtd_food_service.h). */
#define CTRL_EXP_BAY_FAN_ALERT_N   15   /* P17, EMC2301 (0x2F) ALERT#, active low, 10 k pull-up (C51); input */

#endif
