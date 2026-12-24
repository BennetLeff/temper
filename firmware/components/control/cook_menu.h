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
               COOK_FIELD_COUNT } cook_field_t;

#define COOK_TIMER_MAX_MIN  (72u * 60u)
#define COOK_KEEP_WARM_C    65.0f   /* keep warm never raises the target */
#define COOK_SPEED_MIN      3u      /* 30 %: slower would run into the preheat time limit with a full pot */
#define COOK_SPEED_MAX      10u
#define COOK_FAST_STEP_MS   60u     /* knob steps closer together than this count as 5 */
#define COOK_MENU_SHOW_MS   5000u   /* the setting stays on the screen this long, then it is the temperature again */

typedef struct {
    float target_c;       /* pan, or liquid when by_probe */
    uint32_t timer_min;   /* 0 = off */
    cook_end_t end;
    uint8_t speed;        /* 1 to 10 */
    bool by_probe;
} cook_settings_t;

typedef struct {
    cook_field_t field;
    bool back_was, showing, stepped;
    uint32_t touched_ms, step_ms;
} cook_menu_t;

void cook_menu_init(cook_menu_t *m);
/* One pass: BACK's level, and one knob step up or down. True when a setting changed. */
bool cook_menu_step(cook_menu_t *m, cook_settings_t *s, float min_c, float max_c, uint32_t now_ms, bool back, bool up,
                    bool down);
bool cook_menu_showing(const cook_menu_t *m);
void cook_menu_text(const cook_menu_t *m, const cook_settings_t *s, char *out, size_t n);
void cook_time_text(uint32_t ms, char *out, size_t n);
#endif
