#ifndef TEMPER_REVIEW_P03_H
#define TEMPER_REVIEW_P03_H
#if !defined(HOST_BUILD) || defined(ESP_PLATFORM)
#error "Unrouted U8 P03. Offline experiment only."
#endif
#include "controller_board.h"

typedef struct {
    /* A single control-task owner. The bus must exclude every writer for
     * the whole sequence and be released even on a failed transaction. */
    void *ctx;
    uint64_t (*now_us)(void *);
    bool (*try_claim)(void *);
    void (*release)(void *);
    /* One synchronous register pointer write, repeated START and two fresh
     * bytes. Return the byte count. Never return a previous snapshot. */
    size_t (*read_pair)(void *, uint8_t addr, uint8_t reg, uint8_t rx[2], uint32_t budget_us);
    void (*invalidate)(void *);
    uint64_t last_input_us;
} j11_p03_t;

bool j11_p03_read(void *ctx, bool *high, uint64_t *sampled_us);
#endif
