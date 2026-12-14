/**
 * @file ui_qual.h
 * @brief UI board Rev 2: expander configuration and the qualified chip-select transfer (zapote/ui-board
 *        DECISIONS U20-U22), pure; ui_esp32.c supplies the SPI3 operations.
 *
 * The TMAG5170 (GP3) and TMP122 (GP7) are selected by an expander GP, qualified in hardware:
 * CS_dev# = GPx OR NAND(CS_EXP#, CS_OLED#), so a device is selected only while its GP is low AND
 * neither hardware chip select is active. ui_qual_transfer() is the one place that runs the U21 sequence:
 *   1. lock the UI bus (every SPI3 transfer in ui_esp32.c takes the same lock: an OLED chunk can never
 *      fall inside it)
 *   2. write OLAT with ONLY the target GP low, check IODIR and OLAT under the mask.
 *      Keep at least one CS low between expander transactions. Only xfer_nocs
 *      opens the mask for sensor clocks. It closes the mask before returning.
 *   3. wait >= 1 us, clock exactly 32 (TMAG5170) or 16 (TMP122) bits with no hardware chip select
 *   4. wait >= 1 us, write OLAT three times with GP3 and GP7 high, the buzzer bit as it is (always attempted, also
 *      after a failed step 2 or 3)
 *   5. verify idle OLAT before allowing normal traffic. Keep masked on failure. Unlock.
 * The select value is built from UI_EXP_OLAT_IDLE with one bit cleared, so no intentional write drives GP3 and GP7 low
 * together (U20: hardware only current-limits that case).
 *
 * ui_qual_exp_configure() is U21 step 1: OLAT (GP3, GP7 high, buzzer off) BEFORE IODIR makes them
 * outputs (OLAT resets to 0x00), then read-back. ui_exp_watch_step() classifies the per-poll IODIR
 * read-back: one mismatch is a suspect read; two in a row is an expander reset (IODIR back at 0xFF)
 * that needs ui_qual_exp_configure() and a TMAG5170 re-init (U21 item 8).
 */
#ifndef UI_QUAL_H
#define UI_QUAL_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum { UI_QUAL_TMAG5170 = 0, UI_QUAL_TMP122 = 1, UI_QUAL_N } ui_qual_dev_t;

#define UI_QUAL_SETTLE_US 2u /* steps 3 and 4: >= 1 us (U21), 2 for margin */

typedef struct {
    bool pending;
    uint8_t idle;
} ui_qual_guard_t;

typedef struct {
    bool (*bus_lock)(void *ctx);
    void (*bus_unlock)(void *ctx);
    bool (*exp_write)(void *ctx, uint8_t reg, uint8_t value);   /* ESP32 prefixes IODIR with idle OLAT under one CS. */
    bool (*exp_read)(void *ctx, uint8_t reg, uint8_t *value);
    /* Exactly `bits` clocks (a multiple of 8), MSB first, no hardware chip select. */
    bool (*xfer_nocs)(void *ctx, const uint8_t *tx, uint8_t *rx, unsigned bits);
    void (*delay_us)(void *ctx, uint32_t us);
    void *ctx;
    ui_qual_guard_t *guard; /* Persistent per bus. Protected by the same lock. */
} ui_qual_ops_t;

/* The transport calls this with the mutex held on every lock attempt, including
 * display traffic. Deny the lock and release the mutex when recovery fails. */
bool ui_qual_recover_locked(const ui_qual_ops_t *ops);

unsigned ui_qual_frame_bits(ui_qual_dev_t dev);      /* 32, 16, or 0 for an unknown device */
uint8_t ui_qual_olat_idle(bool buzzer_on);           /* GP3, GP7 high; GP6 = buzzer */
uint8_t ui_qual_olat_select(ui_qual_dev_t dev, bool buzzer_on); /* idle with the one target bit low */

/* U21 steps 1-5. tx/rx hold ui_qual_frame_bits(dev) / 8 bytes. False on any failed step (and nothing
 * touched for an unknown device or a failed lock). */
bool ui_qual_transfer(const ui_qual_ops_t *ops, ui_qual_dev_t dev, bool buzzer_on, const uint8_t *tx,
                      uint8_t *rx);

/* U21 item 1: Check IOCON, IPOL, GPPU and idle OLAT before enabling outputs.
 * Restore idle and check IODIR, GPPU and OLAT afterward. Bus locked throughout. */
bool ui_qual_exp_configure(const ui_qual_ops_t *ops);

typedef enum { UI_EXP_FINE = 0, UI_EXP_SUSPECT, UI_EXP_RESET } ui_exp_verdict_t;
typedef struct {
    uint8_t mismatches;
} ui_exp_watch_t;
/* One poll's IODIR read-back. read_ok = false (transfer failed) is neutral: the link supervisor
 * already counts it. A RESET verdict clears the count (the caller re-configures). */
ui_exp_verdict_t ui_exp_watch_step(ui_exp_watch_t *w, bool read_ok, uint8_t iodir);

#ifdef __cplusplus
}
#endif

#endif
