/**
 * @file cook_memory_nvs.c
 * @brief The cook's memories (components/control/cook_menu.h) in NVS: namespace "cook_mem", keys "m1" to "m5" and "prefs" (u32).
 *        Used from READY only, where nothing heats; the cook that was cut off ("cut", u64) at a fault and in the self test. A write cut short by a power loss leaves the old settings or none.
 */
#include "cook_menu.h"

#include <stdio.h>

#include "esp_attr.h"
#include "esp_log.h"
#include "nvs.h"

static bool nvs_word(unsigned slot, uint32_t *w, bool write)
{
    char key[4];
    nvs_handle_t h;
    if (slot < 1u || slot > COOK_MEMORY_SLOTS) return false;
    (void)snprintf(key, sizeof key, "m%u", slot % 10u);
    esp_err_t e = nvs_open("cook_mem", write ? NVS_READWRITE : NVS_READONLY, &h);
    if (e != ESP_OK) return false; /* nothing saved yet */
    e = write ? nvs_set_u32(h, key, *w) : nvs_get_u32(h, key, w);
    if (write && e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    if (write && e != ESP_OK) ESP_LOGW("cook_mem", "%s not saved: %s", key, esp_err_to_name(e));
    return e == ESP_OK;
}
static bool load(unsigned slot, uint32_t *w) { return nvs_word(slot, w, false); }
static bool save(unsigned slot, uint32_t w) { return nvs_word(slot, &w, true); }

static uint64_t cut_load(void)
{
    uint64_t w = 0u;
    nvs_handle_t h;
    if (nvs_open("cook_mem", NVS_READONLY, &h) != ESP_OK) return 0u;
    if (nvs_get_u64(h, "cut", &w) != ESP_OK) w = 0u;
    nvs_close(h);
    return w;
}
static void cut_save(uint64_t w)
{
    nvs_handle_t h;
    if (nvs_open("cook_mem", NVS_READWRITE, &h) != ESP_OK) return;
    if (nvs_set_u64(h, "cut", w) == ESP_OK) (void)nvs_commit(h);
    nvs_close(h);
}
static uint32_t prefs_load(void)
{
    uint32_t w = 0u;
    nvs_handle_t h;
    if (nvs_open("cook_mem", NVS_READONLY, &h) != ESP_OK) return 0u;
    if (nvs_get_u32(h, "prefs", &w) != ESP_OK) w = 0u;
    nvs_close(h);
    return w;
}
static void prefs_save(uint32_t w)
{
    nvs_handle_t h;
    if (nvs_open("cook_mem", NVS_READWRITE, &h) != ESP_OK) return;
    if (nvs_set_u32(h, "prefs", w) == ESP_OK) (void)nvs_commit(h);
    nvs_close(h);
}

/* The cook that runs, for a processor that starts again in the middle of it. Not flash: the bridge is armed. The start of the program does not
 * clear this memory; after a loss of power it holds anything, and the second word tells. */
static RTC_NOINIT_ATTR uint64_t s_live, s_live_not;
uint64_t cook_live(void) { return s_live == ~s_live_not ? s_live : 0u; }
void cook_live_set(uint64_t word)
{
    s_live = word;
    s_live_not = ~word;
}

const cook_memory_t *cook_memory_store(void)
{
    static const cook_memory_t m = {load, save, cut_load, cut_save, prefs_load, prefs_save};
    return &m;
}
