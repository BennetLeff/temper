/**
 * @file cook_menu.h
 * @brief The cook's settings, changed with BACK (next setting) and the knob (its value). Pure; test_cook_menu.c.
 */
#ifndef COOK_MENU_H
#define COOK_MENU_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

/* What happens when the timer ends (the Control Freak's four choices), or go on with what a memory holds. */
typedef enum { COOK_END_STOP = 0, COOK_END_KEEP_WARM, COOK_END_CONTINUE, COOK_END_REPEAT,
               COOK_END_M1, COOK_END_M2, COOK_END_M3, COOK_END_M4, COOK_END_M5, COOK_END_COUNT } cook_end_t;
typedef enum { COOK_FIELD_TEMP = 0, COOK_FIELD_TIMER, COOK_FIELD_END, COOK_FIELD_SPEED, COOK_FIELD_PROBE,
               COOK_FIELD_MEMORY, COOK_FIELD_UNIT, COOK_FIELD_WALL, COOK_FIELD_COUNT } cook_field_t;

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
/* The most the cooker takes from the wall, for a circuit it shares: 0: 15 A, all this program ever takes; 1: 12, 2: 10, 3: 8 A. */
#define COOK_PREF_WALL_POS 2u
#define COOK_PREF_WALL     (3u << COOK_PREF_WALL_POS)
unsigned cook_wall_a(uint32_t prefs);
float cook_wall_w(uint32_t prefs); /* about that in the pan, for the loop's sums; INFINITY: not limited */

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
    bool wall;                     /* the board measures its wall current, so a limit can be held */
    const uint32_t *steps;         /* the slots' words, for THEN M1 to M5; NULL: not offered */
} cook_menu_t;

void cook_menu_init(cook_menu_t *m);
/* One pass: BACK's level, and one knob step up or down. True when a setting changed. */
bool cook_menu_step(cook_menu_t *m, cook_settings_t *s, float min_c, float max_c, uint32_t now_ms, bool back, bool up,
                    bool down);
/* Offers the memories, or (NULL) withdraws them. A save writes flash, so only while nothing heats. */
void cook_menu_memory(cook_menu_t *m, const cook_memory_t *mem);
uint32_t cook_memory_pack(const cook_settings_t *s);
bool cook_memory_unpack(uint32_t word, cook_settings_t *s); /* false: not a set of settings */

/* A program is a chain of memories: each step's ending names the next. The step after s, from the slots' words; false: none, or it is empty.
 *
 * Nobody may be there when a step ends. So a step that could make the pan hotter only asks: a beep, the present target for ten minutes, then
 * keep warm, and START goes on. More speed can make it hotter too: at a low one the pan may never have reached its target. A step that is no
 * hotter goes by itself. A step without a time asks too, whichever way it goes: that is "wait for me". */
void cook_menu_steps(cook_menu_t *m, const uint32_t *slots); /* COOK_MEMORY_SLOTS words, 0: empty; read again whenever they are shown */
bool cook_step_next(const uint32_t *slots, const cook_settings_t *s, float min_c, float max_c, cook_settings_t *next);
bool cook_step_asks(const cook_settings_t *now, const cook_settings_t *next); /* hotter, faster, or between pan and probe */
/* THEN M1 to M5 is on the screen, and that step will wait for START after s. Its words: M2 WAITS FOR START. */
bool cook_menu_asks(const cook_menu_t *m, const cook_settings_t *s);
#define COOK_ASKS_AFTER_MS 2000u /* they take the place of the step's own line after so long */
void cook_waits_text(const cook_settings_t *s, char *out, size_t n);
/* Where the chain goes. ROUND: it never ends by itself, like REPEAT. LONG: over COOK_TIMER_MAX_MIN in all, the most one timer can be set to. */
typedef enum { COOK_CHAIN_ENDS = 0, COOK_CHAIN_ROUND, COOK_CHAIN_LONG, COOK_CHAIN_GAP } cook_chain_t;
cook_chain_t cook_chain(const uint32_t *slots, const cook_settings_t *s, unsigned *gap); /* gap: the empty slot, 1 to 5 */
bool cook_menu_showing(const cook_menu_t *m);
void cook_menu_text(const cook_menu_t *m, const cook_settings_t *s, char *out, size_t n);
int cook_shown(float c, bool fahrenheit); /* as the panel shows it */
void cook_time_text(uint32_t ms, char *out, size_t n);
void cook_up_text(uint32_t ms, char *out, size_t n);                                   /* 0:12:34 COOKING: no timer is set */
void cook_then_text(uint32_t ms, float next_c, bool fahrenheit, char *out, size_t n);  /* 0:09:58 THEN 43 C */
void cook_ask_text(float next_c, bool fahrenheit, char *out, size_t n);                /* PRESS START FOR 95 C */
void cook_low_text(float c, bool fahrenheit, char *out, size_t n);                      /* KEEP WARM 65 C: nobody answered */
void cook_going_text(bool up, float target_c, bool fahrenheit, char *out, size_t n);   /* COOLING TO 43 C */
#endif
