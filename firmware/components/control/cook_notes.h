/* What a cook tells the person besides its words: the end of the timer, the target reached, and after a power failure what was cooking.
 * Pure; test/test_cook_notes.c. Nothing here heats, or holds heat back. */
#ifndef COOK_NOTES_H
#define COOK_NOTES_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "cook_menu.h"

/* The timer has ended: a beep every 3 s until any control is touched, or for 5 min. */
#define CHIME_EVERY_MS 3000u
#define CHIME_FOR_MS   300000u
typedef struct { bool on; uint32_t since_ms, next_ms, touches; } chime_t;
/* touches: a count of presses and knob steps (panel_touches), whatever they did. */
void chime_start(chime_t *c, uint32_t now_ms, uint32_t touches);
bool chime_step(chime_t *c, uint32_t now_ms, uint32_t touches); /* true: beep now */

/* The target reached: one beep a cook, and one more after the target was raised. near_c: this close counts. */
#define ARRIVAL_NEAR_C 2.0f
typedef struct { bool said; float target_c; } arrival_t;
void arrival_init(arrival_t *a);
bool arrival_step(arrival_t *a, float target_c, float near_c, float reading_c); /* true: beep now */

/* The cook that a fault cut off (mains dipped, most often), in one 64-bit word; 0: none. It is written with the fault's log entry, never while
 * the bridge is armed: when the settings memory has to erase a page, both cores stand still for 45 ms or more, the current's readings are
 * lost, and that trips until the power is cycled. So a START writes nothing, and a cook is forgotten if the controller loses its own supply
 * before it has seen the mains go. */
uint64_t cook_cut_pack(const cook_settings_t *s, uint32_t left_ms);
bool cook_cut_unpack(uint64_t w, cook_settings_t *s, uint32_t *left_ms);
void cook_cut_text(const cook_settings_t *s, uint32_t left_ms, char *out, size_t n); /* 21 characters at most */
#endif
