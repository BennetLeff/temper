/**
 * @file tmp122.h
 * @brief TMP122 fascia-board temperature sensor (UI board U10 / FW-UI-1 derate input), pure core.
 *
 * Source: TI SBOS272B (TMP122/TMP124, Dec 2003), Tables IV and V, "Temperature Register" and the
 * electrical characteristics. Board: zapote/ui-board DECISIONS U10, U20-U22 (branch controller-c51).
 *
 * Output word (the first 16 clocks after CS# falls, sign bit first):
 *   D15..D3 = T12..T0, 13-bit two's complement, 0.0625 C/LSB (12 bits + sign)
 *   D2      = 1 (always)
 *   D1, D0  = high impedance (read as whatever the shared MISO line holds: ignored)
 * Power-up: the register reads 0 C until the first conversion completes (12 bit: 320 ms max).
 * Specified -40..+125 C, operating -55..+150 C.
 *
 * Fail-closed: an unreadable sensor is a HOT fascia for any derate (tmp122_svc_derate_temp_c), like the
 * bay NTC, whose read returns false/NaN when it has no reading.
 */
#ifndef TMP122_H
#define TMP122_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define TMP122_LSB_C        0.0625f
#define TMP122_MARKER_BIT   0x0004u   /* D2: always 1 in a temperature word */
#define TMP122_TEMP_MASK    0xFFF8u   /* D15..D3 */
#define TMP122_MIN_VALID_C  (-55.0f)  /* operating range, SBOS272B p.2 */
#define TMP122_MAX_VALID_C  150.0f
#define TMP122_CONV_MAX_MS  320u      /* 12-bit + sign conversion, max; reads 0 C before it */
#define TMP122_POLL_MS      1000u     /* 1 Hz in the UI task */
#define TMP122_STALE_MS     3500u     /* three missed polls: no reading */
#define TMP122_FAILSAFE_HOT_C TMP122_MAX_VALID_C /* what a derate sees with no reading */

typedef enum {
    TMP122_OK = 0,
    TMP122_ERR_STUCK_LOW,  /* 0x0000: MISO held low (D2 marker missing too) */
    TMP122_ERR_STUCK_HIGH, /* D15..D2 all ones: MISO held high (would be -0.0625 C) */
    TMP122_ERR_MARKER,     /* D2 = 0: not a temperature word */
    TMP122_ERR_RANGE,      /* outside -55..+150 C */
    TMP122_ERR_BUS,        /* the qualified transfer failed */
} tmp122_status_t;

const char *tmp122_status_name(tmp122_status_t st);

/* Decode one 16-bit frame. *temp_c = NaN unless TMP122_OK. */
tmp122_status_t tmp122_decode(uint16_t word, float *temp_c);

/* Use a monotonic 64-bit millisecond clock throughout, including reads.
 * The last successful sample can predate an entire 32-bit clock cycle. */
typedef struct {
    bool have;              /* a valid reading exists */
    float temp_c;
    uint64_t last_good_ms;
    uint64_t since_ms;      /* (re)acquire time of the UI board: the TMP122 power-up reference */
    tmp122_status_t last;   /* status of the latest poll */
    uint32_t n_ok, n_fail;
} tmp122_svc_t;

/* (Re)start: the UI board (and the TMP122 with it) may have just powered up; reads within
 * TMP122_CONV_MAX_MS of now_ms are discarded (they would read 0 C). Drops any old reading. */
void tmp122_svc_init(tmp122_svc_t *s, uint64_t now_ms);
/* One poll: xfer_ok = the qualified 16-bit transfer completed; word = what it read. */
void tmp122_svc_update(tmp122_svc_t *s, uint64_t now_ms, bool xfer_ok, uint16_t word);
/* Latest reading if it is younger than TMP122_STALE_MS; otherwise false and *temp_c = NaN. */
bool tmp122_svc_get(const tmp122_svc_t *s, uint64_t now_ms, float *temp_c);
/* The reading, or TMP122_FAILSAFE_HOT_C when tmp122_svc_get() has none (fail closed = hot). */
float tmp122_svc_derate_temp_c(const tmp122_svc_t *s, uint64_t now_ms);

#ifdef __cplusplus
}
#endif

#endif
