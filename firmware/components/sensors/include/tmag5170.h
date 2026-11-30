/**
 * @file tmag5170.h
 * @brief TMAG5170A1 3-axis Hall sensor for the magnetic knob (UI board sensor tab U8), pure core.
 *
 * Source: TI SBASAF4 (Sept 2021): 7.5.2 SPI (Fig. 7-10 SDI frame, Fig. 7-11 regular SDO frame,
 * 7.5.2.5 CRC), 7.6 register map, 7.5.1 data definition. Board: zapote/ui-board DECISIONS U20-U25.
 *
 * Frame (32 bits, MSB first, mode 0, CS# toggled between frames):
 *   SDI: [31] R/W (1 = read) [30:24] address [23:8] data [7:4] CMD3..CMD0 [3:0] CRC
 *        CMD0 = 1 would start a conversion, CMD1 = 1 would show DATA_TYPE in STAT[2:0]: both 0 here,
 *        so STAT[2:0] of every response is SET_COUNT.
 *   SDO (DATA_TYPE = 000b): [31] PREV_CRC_STAT [30] CFG_RESET [29:28] ALRT_STATUS1/0 [27:24] X Y Z T
 *        [23:8] register data (IN THE SAME FRAME as the read command, 7.5.2.6.1)
 *        [7] ERROR_STAT [6:4] SET_COUNT [3:0] CRC
 *   CRC: x^4 + x + 1 over bits 31..4 followed by four zeros, initial value 0xF (7.5.2.5). CRC is never
 *        disabled (TEST_CONFIG.CRC_DIS stays 0; init refuses a part that has it set).
 *
 * Configuration (U23): SENSOR_CONFIG 0x01EA (XYZ, +/-100 mT each), SYSTEM_CONFIG 0x0000, then
 * DEVICE_CONFIG 0x422C last (CONV_AVG 16x, MAG_TEMPCO SmCo, continuous measure, T channel once per
 * set), all written in configuration mode and read back.
 *
 * Read schedule (200 Hz, tmag5170_poll): CONV_STATUS, X, Y, Z in four frames. A set is accepted only
 * if every frame has a good CRC and no PREV_CRC_STAT / CFG_RESET / ALRT_STATUS / ERROR_STAT, CONV_STATUS
 * shows RDY and no ALRT_STATUS, the four SET_COUNTs are equal (CONV_STATUS before and Z after bracket
 * the three result reads, so no set boundary fell between them), the four frames took at most
 * TMAG5170_SET_WINDOW_MAX_US (well inside the 8-set wrap of the 3-bit count), the count moved since
 * the previous set (fresh, not frozen) and no axis is saturated. A set-count mismatch is re-read once at
 * once: the 5 ms poll and the 1.25 ms set period are near phase-locked, so a straddle would otherwise
 * repeat for many polls (long enough to read as a removed knob). Once a second (and right after init):
 * TEMP_RESULT, AFE_STATUS and SYS_STATUS (fault flags, OPERATING_STAT = continuous).
 */
#ifndef TMAG5170_H
#define TMAG5170_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Registers (Table 7-4). */
#define TMAG5170_REG_DEVICE_CONFIG 0x00u
#define TMAG5170_REG_SENSOR_CONFIG 0x01u
#define TMAG5170_REG_SYSTEM_CONFIG 0x02u
#define TMAG5170_REG_CONV_STATUS   0x08u
#define TMAG5170_REG_X_CH_RESULT   0x09u
#define TMAG5170_REG_Y_CH_RESULT   0x0Au
#define TMAG5170_REG_Z_CH_RESULT   0x0Bu
#define TMAG5170_REG_TEMP_RESULT   0x0Cu
#define TMAG5170_REG_AFE_STATUS    0x0Du
#define TMAG5170_REG_SYS_STATUS    0x0Eu
#define TMAG5170_REG_TEST_CONFIG   0x0Fu

/* U23 configuration words. */
#define TMAG5170_DEVICE_CONFIG_IDLE 0x0000u /* OPERATING_MODE 0 = configuration mode */
#define TMAG5170_DEVICE_CONFIG_RUN  0x422Cu /* CONV_AVG 16x, MAG_TEMPCO SmCo, continuous, T_CH_EN, T_RATE */
#define TMAG5170_SENSOR_CONFIG      0x01EAu /* MAG_CH_EN XYZ, Z/Y/X_RANGE +/-100 mT (A1) */
#define TMAG5170_SYSTEM_CONFIG      0x0000u /* DATA_TYPE 0 (regular 32-bit read), no limit checks */

/* SDO status bits (Fig. 7-11). */
#define TMAG5170_SDO_PREV_CRC_STAT 0x80000000u
#define TMAG5170_SDO_CFG_RESET     0x40000000u
#define TMAG5170_SDO_ALRT_STATUS   0x30000000u
#define TMAG5170_SDO_ERROR_STAT    0x00000080u

/* Register fields. */
#define TMAG5170_CONV_RDY          0x2000u
#define TMAG5170_CONV_ALRT_STATUS  0x0003u
#define TMAG5170_AFE_CFG_RESET     0x8000u
#define TMAG5170_AFE_FAULTS        0x1F03u /* SENS, TEMP, ZHS, YHS, XHS, TRIM, LDO */
#define TMAG5170_SYS_FAULTS        0x7830u /* ALRT_DRV, SDO_DRV, CRC_STAT, FRAME_STAT, VCC_OV, VCC_UV */
#define TMAG5170_SYS_OPSTAT_SHIFT  8u
#define TMAG5170_SYS_OPSTAT_MASK   0x7u
#define TMAG5170_OPSTAT_CONTINUOUS 2u
#define TMAG5170_TEST_VER_MASK     0x0030u /* 0 = A1 */
#define TMAG5170_TEST_CRC_DIS      0x0004u

/* Conversions. */
#define TMAG5170_RANGE_MT          100.0f  /* A1, X/Y/Z_RANGE = 10b */
#define TMAG5170_SATURATION_CODE   32112   /* 98 % of full scale (the part's own default threshold) */
#define TMAG5170_TADC_T0           17522.0f /* TEMP_RESULT at 25 C */
#define TMAG5170_TADC_RES          60.0f    /* LSB per C */
#define TMAG5170_DIE_MIN_C         (-40.0f)
#define TMAG5170_DIE_MAX_C         170.0f

/* Schedule. */
#define TMAG5170_POLL_MS           5u     /* 200 Hz (U23) */
#define TMAG5170_DIAG_EVERY        200u   /* polls: once a second */
#define TMAG5170_REINIT_MS         100u   /* init retry interval while not ready */
#define TMAG5170_REINIT_AFTER_BAD  20u    /* consecutive bad sets (100 ms) before a re-init */
#define TMAG5170_SET_WINDOW_MAX_US 5000u  /* 4 sets of 1.25 ms: far from the 8-set count wrap */

uint8_t tmag5170_crc4(uint32_t frame); /* bits 3..0 of the argument are ignored */
/* A complete SDI frame with CMD = 0 and its CRC. */
uint32_t tmag5170_frame(bool read, uint8_t reg, uint16_t data);

typedef struct {
    bool crc_ok;
    bool prev_crc_err;
    bool cfg_reset;
    bool alert;      /* ALRT_STATUS1 or ALRT_STATUS0 */
    bool error_stat;
    uint8_t set_count;
    uint16_t data;
} tmag5170_resp_t;
void tmag5170_decode(uint32_t rx, tmag5170_resp_t *r);

float tmag5170_code_to_mt(uint16_t code);
float tmag5170_temp_c(uint16_t code);

typedef struct {
    /* One qualified 32-clock frame (U21: bus locked, sensor selected only for these clocks). */
    bool (*xfer32)(void *ctx, uint32_t tx, uint32_t *rx);
    uint32_t (*now_us)(void *ctx); /* free-running microsecond clock, wraps */
    void *ctx;
} tmag5170_ops_t;

typedef enum {
    TMAG5170_OK = 0,
    TMAG5170_ERR_NOT_READY, /* not initialised (or waiting for the next init retry) */
    TMAG5170_ERR_BUS,       /* a transfer failed */
    TMAG5170_ERR_CRC,       /* response CRC wrong */
    TMAG5170_ERR_STATUS,    /* PREV_CRC_STAT, ALRT_STATUS or ERROR_STAT in a response */
    TMAG5170_ERR_RESET,     /* CFG_RESET: the sensor restarted, configuration lost */
    TMAG5170_ERR_VARIANT,   /* not an A1, or CRC disabled */
    TMAG5170_ERR_READBACK,  /* a configuration word did not stick */
    TMAG5170_ERR_NO_DATA,   /* CONV_STATUS.RDY = 0 */
    TMAG5170_ERR_SET_COUNT, /* the frames came from different conversion sets */
    TMAG5170_ERR_STALE,     /* SET_COUNT did not move since the previous set */
    TMAG5170_ERR_SLOW,      /* the four frames took longer than TMAG5170_SET_WINDOW_MAX_US */
    TMAG5170_ERR_SATURATED, /* an axis at >= 98 % of full scale */
    TMAG5170_ERR_DIAG,      /* AFE/SYS fault flag, wrong operating state or implausible die temperature */
} tmag5170_err_t;

const char *tmag5170_err_name(tmag5170_err_t e);

typedef struct {
    bool valid;
    tmag5170_err_t err;
    float x_mt, y_mt, z_mt;
    uint8_t set_count;
} tmag5170_set_t;

typedef struct {
    tmag5170_ops_t ops;
    bool ready;
    bool init_tried;
    uint32_t last_init_ms;
    uint32_t polls_since_diag;
    uint32_t bad_run;
    bool have_count;
    uint8_t last_count;
    bool die_valid;
    float die_c;
    tmag5170_err_t last_err;
    uint32_t n_init, n_sets, n_bad, n_retry;
} tmag5170_t;

/* Bind the transport; the device is not ready until tmag5170_init() succeeds. */
void tmag5170_attach(tmag5170_t *d, const tmag5170_ops_t *ops);
/* Configuration-mode sequence of U23 with read-back, then the power-up diagnostic. */
tmag5170_err_t tmag5170_init(tmag5170_t *d);
/* The expander (or the tab) was reset: force a full re-init at the next poll. */
void tmag5170_invalidate(tmag5170_t *d);
/* Four frames: one candidate set. */
tmag5170_err_t tmag5170_read_set(tmag5170_t *d, tmag5170_set_t *out);
/* TEMP_RESULT, AFE_STATUS, SYS_STATUS. */
tmag5170_err_t tmag5170_diag(tmag5170_t *d);
/* The 200 Hz entry point: init (rate limited) while not ready, else one set, and the 1 Hz diagnostic.
 * out->valid only for an accepted set. Returns out->err. */
tmag5170_err_t tmag5170_poll(tmag5170_t *d, uint32_t now_ms, tmag5170_set_t *out);

#ifdef __cplusplus
}
#endif

#endif
