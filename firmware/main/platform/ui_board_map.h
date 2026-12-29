#ifndef TEMPER_UI_BOARD_MAP_H
#define TEMPER_UI_BOARD_MAP_H
/*
 * Fascia UI board Rev 2 on J7 / SPI3 (zapote/controller DECISIONS C26; UI board: zapote/ui-board
 * DECISIONS U6, U10, U19-U25, laid out and verified at ui-board-layout f02a4fb52).
 * SSD1322 OLED (CS_OLED# GPIO47, D/C GPIO45) and an MCP23S08 expander (CS_EXP# GPIO48), polled, no
 * interrupt line. Rev 2 replaced the Grayhill encoder on GP3-GP5 with a TMAG5170 magnetic-knob sensor
 * on a separate tab: GP3 is its chip-select request, GP4 its ALERT. GP3 and GP7 reach their devices
 * only through the qualification gates of U20 (CS_dev# = GPx OR NAND(CS_EXP#, CS_OLED#)), so a
 * device is selected only while its GP is low and neither hardware chip select is active; the U21
 * sequence that uses them lives in components/platform/ui_qual.c. `verify_ui.py` on the UI board
 * traces each role below from its GP pin to the part.
 * Panel R2 (hardware/cooker-set/panel): GP5 is no longer spare. It asks for the food probe's converter U11 (MAX31865), qualified by U12
 * in the same way.
 */

#include <stdbool.h>
#include <stdint.h>

/* MCP23S08 opcode: 0100 A1 A0 R/W. IOCON.HAEN = 0 (reset default), so the address bits are 00. */
#define UI_EXP_OPCODE_WRITE 0x40u
#define UI_EXP_OPCODE_READ  0x41u

/* MCP23S08 registers (IOCON.BANK does not exist on the 8-bit part). */
#define MCP23S08_IODIR 0x00u /* 1 = input (reset: 0xFF) */
#define MCP23S08_IPOL  0x01u
#define MCP23S08_IOCON 0x05u
#define MCP23S08_GPPU  0x06u /* 1 = 100 k pull-up */
#define MCP23S08_GPIO  0x09u
#define MCP23S08_OLAT  0x0Au

/* GP bit map (U6, U20, U21). Buttons: switch to GND, pull-up, active low (U27). */
#define UI_BIT_BTN_START  (1u << 0) /* GP0: select/start button (SW1) */
#define UI_BIT_BTN_STOP   (1u << 1) /* GP1: stop button (SW2) */
#define UI_BIT_BTN_BACK   (1u << 2) /* GP2: back button (SW3); firmware's BUTTON_BACK, also the fault reset */
#define UI_BIT_TMAG_CS    (1u << 3) /* GP3: output, TMAG5170 CS# request, idle HIGH (qualified, U20) */
#define UI_BIT_TMAG_ALERT (1u << 4) /* GP4: input, TMAG5170 ALERT (open drain, active low, R25) */
#define UI_BIT_FOOD_CS    (1u << 5) /* GP5: output, food converter U11 CS# request, idle HIGH (panel R2, R27) */
#define UI_BIT_BUZZER     (1u << 6) /* GP6: output, high = self-oscillating buzzer on (U28) */
#define UI_BIT_TMP_CS     (1u << 7) /* GP7: output, TMP122 CS# request, idle HIGH (qualified, U10, U20) */

/* What the first START after power-up waits for (knob_gate, knob.h): START, STOP and BACK all seen up once, on the panel or in the case, and
 * the knob not pushed. A stuck button therefore never heats. inputs: the debounced GPIO register. */
#define UI_BUTTONS_MASK   (UI_BIT_BTN_START | UI_BIT_BTN_STOP | UI_BIT_BTN_BACK)
static inline bool ui_controls_released(uint8_t inputs, bool knob_pushed) { return (inputs & UI_BUTTONS_MASK) == UI_BUTTONS_MASK && !knob_pushed; }

/* GP3, GP5 and GP7 are outputs driven HIGH (all three devices deselected), GP6 an output (buzzer off). OLAT is
 * written with UI_EXP_OLAT_IDLE BEFORE IODIR makes them outputs (OLAT resets to 0x00 and would drive
 * them low; U21 item 1); at power-up/reset they are inputs and R26 (GP3) / R27 (GP5) / R17 (GP7) hold the
 * requests high. IODIR reads back 0x17 once configured and 0xFF after an expander reset (U14 item 2). */
#define UI_EXP_OLAT_IDLE ((uint8_t)(UI_BIT_TMAG_CS | UI_BIT_FOOD_CS | UI_BIT_TMP_CS)) /* 0xA8 */
#define UI_EXP_IODIR ((uint8_t)(0xFFu & ~(UI_EXP_OLAT_IDLE | UI_BIT_BUZZER))) /* 0x17 */
#define UI_EXP_GPPU  ((uint8_t)(UI_BIT_BTN_START | UI_BIT_BTN_STOP | UI_BIT_BTN_BACK | UI_BIT_TMAG_ALERT)) /* 0x17 */

/* UI bus timing (zapote/ui-board DECISIONS U13, U14).
 * OLED SSD1322: 8 MHz (cycle >= 100 ns; 62.5 ns half period vs 20 ns min high/low).
 * Expander MCP23S08 (CS_EXP#) and TMP122: at most 5 MHz. At 8 MHz the MISO budget (SO valid 45 ns
 * after SCK fall + ~4 ns RC) leaves 14 ns of the 62.5 ns half period before the ESP32 GPIO-matrix
 * input delay (~25 ns, U13 [UNVERIFIED]) = -11 ns; at 5 MHz (100 ns half period) it is +27 ns.
 * Mode 0 suits all three (SSD1322 samples SDIN on SCLK rising edges; MCP23S08 modes 0,0 / 1,1). */
#define UI_OLED_SPI_CLOCK_HZ 8000000
#define UI_EXP_SPI_CLOCK_HZ  5000000 /* expander (U13); never above this */
/* U21 item 2: CS_EXP# stays low >= 3 bit cycles (600 ns at 5 MHz) after the last clock, so a GP output
 * (valid up to TGPOV = 500 ns after the data clock) has settled before CS_EXP# rises; without it a late
 * GP edge gives the sensor a zero-clock select pulse of up to 355 ns. */
#define UI_EXP_CS_POSTTRANS_CYCLES 3
/* Qualified frames (no hardware CS, U21 step 5): TMAG5170 at <= 2.5 MHz (U22 cap; 1 MHz first, until a
 * scope check of the sensor's MISO eye) and the TMP122 (<= 5 MHz) share this one device configuration. */
#define UI_QUAL_SPI_CLOCK_HZ 1000000
#define UI_SPI_MODE       0
/* U11 (food probe) alone: mode 1, and 500 kHz at most, because 2.2 kOhm stand in its data line on purpose (panel/FIRMWARE.md section 3). */
#define UI_FOOD_SPI_CLOCK_HZ 500000
#define UI_FOOD_SPI_MODE  1
/* Frame writes in <= 512-byte chunks, one per UI poll, so input polling is never starved (C26;
 * the SPI3 bus is created with max_transfer_sz = 512 in controller_board_esp32.c). */
#define UI_FRAME_CHUNK    512u
#define UI_POLL_PERIOD_MS 1u    /* C26: the expander is polled at >= 1 kHz */
#define UI_DEBOUNCE_POLLS 15u   /* 15 ms of identical reads: APEM contact bounce is 10 ms (U8, U14.1) */
#define UI_FRAME_MIN_MS   50u   /* at most 20 screen updates per second */
#define UI_PRESENCE_MS    1000u /* re-acquire (re-configure) a lost UI board once a second */
/* UI-lost rule (U14.2, U15): the expander is read (GPIO and IODIR read-back) every poll; with no valid
 * read for MORE than this the UI counts as a STOP (BUTTON_STOP reads pressed). */
#define UI_LOST_STOP_MS   100u
/* OLED: no write within 30 ms of UI power-up (RES# is an on-board RC released 13..18 ms after power,
 * U12); applied before the first oled_init(). */
#define UI_OLED_POWERUP_WAIT_MS 30u

/* SSD1322 window of the NHD-3.12-25664 (256 x 64): column addresses 0x1C..0x5B (4 px each). */
#define SSD1322_COL_START 0x1Cu
#define SSD1322_COL_END   0x5Bu
#define SSD1322_ROW_START 0x00u
#define SSD1322_ROW_END   0x3Fu

#endif
