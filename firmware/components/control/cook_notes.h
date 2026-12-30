/* What a cook tells the person besides its words: the end of the timer, the target reached, and after a power failure what was cooking.
 * Pure; test/test_cook_notes.c. Nothing here heats, or holds heat back. */
#ifndef COOK_NOTES_H
#define COOK_NOTES_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "cook_ask.h"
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
/* What it was, for the first line, 21 characters at most each: its target; its timer's time left, empty without one. */
void cook_cut_text(const cook_settings_t *s, bool fahrenheit, char *out, size_t n);
void cook_cut_left_text(uint32_t left_ms, char *out, size_t n);
void cook_max_text(float max_c, bool fahrenheit, char *out, size_t n); /* a sensor not proven fast: this is the most that can be set */

/* Is the glass hot? Words only: it neither holds a START back nor allows one. Hot from the first heat on, until the pan sensor and the rim bead
 * have both read under GLASS_COOL_C for GLASS_HOLD_MS. The sensor reads low through the glass, down to 0.66 of the rise (pan_dry_guard.h), and
 * up to 3 min late: 42 as read is 50 at the glass in a 25 C kitchen. The hold is longer than the lateness.
 * A sensor that reads nothing: hot until GLASS_BLIND_MS after the last heat, or after the start of the program. A closed pot of 5 l and 7 kg
 * of iron, 24 kJ/K, loses about 0.2 m2 x 12 W/m2K (assumed): 3.1 h from 100 to 50 C in air of 25. So 4 h.
 * A start of the program counts as heat: what came before is unknown, and a first cool reading over hot glass may be the lateness. */
#define GLASS_COOL_C   42.0f
#define GLASS_COLD_C   35.0f
#define GLASS_HOLD_MS  240000u
#define GLASS_BLIND_MS (4u * 3600000u)
typedef struct { bool hot, begun; uint32_t warm_ms, heat_ms; } glass_t;
void glass_init(glass_t *g);
/* NaN: no reading. A rim bead that reads nothing beside a pan sensor under GLASS_COLD_C is only cold. */
bool glass_step(glass_t *g, uint32_t now_ms, bool heating, float pan_c, float rim_c);

/* A cook that no timer will end stops 4 h after its START or the last answer, as a probe cook does. It asks 10 minutes before: three beeps, one every
 * minute, and in the last 2 minutes one every 15 s. Only the knob and then BACK answer (cook_ask.h: a wet button and a knob that a cloth turns kept it
 * going for ever), and only while it asks. Longer cooks: set the timer, up to 72 h. */
#define COOK_ALONE_MS     (4u * 3600000u)
#define COOK_ALONE_ASK_MS 600000u
typedef struct { uint32_t since_ms; uint8_t beeps; } alone_t;
void alone_init(alone_t *a, uint32_t now_ms);
ask_event_t alone_step(alone_t *a, uint32_t now_ms, bool person, bool timer_ends_it); /* ASK_END: end the heat. person: click_step() said so */

/* BACK held for 3 s in READY and let go: START and the knob do nothing until that is done again. STOP always works. Held for 5 s and more it
 * is jammed or wet (UI_HELD_MS), and changes nothing. */
#define LOCK_HOLD_MS 3000u
#define LOCK_JAM_MS  5000u
typedef struct { bool down; uint32_t since_ms; } lock_t;
typedef enum { LOCK_NONE = 0, LOCK_LET_GO, LOCK_CHANGE } lock_event_t;
lock_event_t lock_step(lock_t *l, uint32_t now_ms, bool back); /* LET_GO: to be shown; CHANGE: once, at the release */
#endif
