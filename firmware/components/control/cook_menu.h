/**
 * @file cook_menu.h
 * @brief The cook's settings, changed with BACK (next setting) and the knob (its value). Pure; test_cook_menu.c.
 */
#ifndef COOK_MENU_H
#define COOK_MENU_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* What happens when the timer ends (the Control Freak's four choices). */
typedef enum { COOK_END_STOP = 0, COOK_END_KEEP_WARM, COOK_END_CONTINUE, COOK_END_REPEAT, COOK_END_COUNT } cook_end_t;
typedef enum { COOK_FIELD_TEMP = 0, COOK_FIELD_TIMER, COOK_FIELD_END, COOK_FIELD_SPEED, COOK_FIELD_PROBE,
               COOK_FIELD_MEMORY, COOK_FIELD_UNIT, COOK_FIELD_COUNT } cook_field_t;

#define COOK_TIMER_MAX_MIN  (72u * 60u)
#define COOK_KEEP_WARM_C    65.0f   /* keep warm never raises the target */
#define COOK_SPEED_MIN      3u      /* 30 %: slower would run into the preheat time limit with a full pot */
#define COOK_SPEED_MAX      10u
#define COOK_FAST_STEP_MS   60u     /* knob steps closer together than this count as 5 */
#define COOK_MEMORY_SLOTS   5u
#define COOK_MEMORY_HOLD_MS 1500u   /* BACK held this long keeps the settings in the slot shown; a tap loads the slot */
#define COOK_MENU_SHOW_MS   5000u   /* the setting stays on the screen this long, then it is the temperature again */

typedef struct {
    float target_c;       /* pan, or liquid when by_probe */
    uint32_t timer_min;   /* 0 = off */
    cook_end_t end;
    uint8_t speed;        /* 1 to 10 */
    bool by_probe;
} cook_settings_t;

/* Slots 1 to COOK_MEMORY_SLOTS, one word each. main/cook_memory_nvs.c keeps them in flash. */
typedef struct {
    bool (*load)(unsigned slot, uint32_t *word); /* false: empty */
    bool (*save)(unsigned slot, uint32_t word);
    uint64_t (*cut_load)(void);                  /* cook_notes.h; 0: none */
    void (*cut_save)(uint64_t word);
    uint32_t (*prefs_load)(void);                /* COOK_PREF_*; 0: none */
    void (*prefs_save)(uint32_t word);
} cook_memory_t;

#define COOK_PREF_F      1u /* Fahrenheit on the panel. Every sum stays in whole degrees C: one knob step is 1 C, 2 F or so */
#define COOK_PREF_LOCKED 2u /* cook_notes.h */

typedef struct {
    cook_field_t field;
    bool back_was, showing, stepped;
    uint32_t touched_ms, step_ms;
    const cook_memory_t *mem;      /* NULL: not offered */
    uint8_t slot;                  /* 0: none chosen */
    bool full, pressing;
    int8_t kept;                   /* 1 just saved, -1 the save failed */
    uint32_t press_ms;
    uint32_t prefs;                /* COOK_PREF_*, as in the memory */
    cook_settings_t found;         /* what the slot holds, when full */
} cook_menu_t;

void cook_menu_init(cook_menu_t *m);
/* One pass: BACK's level, and one knob step up or down. True when a setting changed. */
bool cook_menu_step(cook_menu_t *m, cook_settings_t *s, float min_c, float max_c, uint32_t now_ms, bool back, bool up,
                    bool down);
/* Offers the memories, or (NULL) withdraws them. A save writes flash, so only while nothing heats. */
void cook_menu_memory(cook_menu_t *m, const cook_memory_t *mem);
uint32_t cook_memory_pack(const cook_settings_t *s);
bool cook_memory_unpack(uint32_t word, cook_settings_t *s); /* false: not a set of settings */
bool cook_menu_showing(const cook_menu_t *m);
void cook_menu_text(const cook_menu_t *m, const cook_settings_t *s, char *out, size_t n);
int cook_shown(float c, bool fahrenheit); /* as the panel shows it */
void cook_time_text(uint32_t ms, char *out, size_t n);
#endif
