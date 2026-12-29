/* See ui_panel.h. */
#include "ui_panel.h"

#include <math.h>
#include <string.h>

#include "ui_board_map.h"

enum { HELD_START, HELD_STOP, HELD_BACK, HELD_KNOB };

static bool down(uint8_t inputs, uint8_t bit) { return (inputs & bit) == 0u; } /* switch to ground, pull-up */

void ui_panel_init(ui_panel_t *p, uint32_t now_ms, bool present)
{
    memset(p, 0, sizeof *p);
    platform_ui_link_init(&p->link, now_ms);
    knob_gate_init(&p->gate, now_ms); /* no START until the knob is on and every control was let go */
    p->inputs = p->enabled = 0xFFu;
    p->present = present;
    p->knob = KNOB_ABSENT;
}

void ui_panel_pass(ui_panel_t *p, uint32_t now_ms, bool present, uint8_t inputs, bool polled, knob_state_t knob, bool pushed, int steps)
{
    p->present = present;
    p->inputs = present ? inputs : 0xFFu;
    p->knob = present ? knob : KNOB_ABSENT;
    p->pushed = present && pushed;
    if (p->knob != KNOB_PRESENT) {
        p->steps = 0; /* no knob, no pending turns */
    } else {
        if (steps != 0) {
            p->touches++;
            if (p->told && (uint32_t)(now_ms - p->told_ms) <= UI_TOLD_MS) { /* no click during the cook: a wet START may close again after it */
                knob_gate_reuse(&p->gate);
                steps = 0;
            }
            p->told = false;
        }
        int v = p->steps + steps;
        p->steps = (int16_t)(v > 100 ? 100 : v < -100 ? -100 : v);
    }
    const bool now_down[4] = {down(p->inputs, UI_BIT_BTN_START), down(p->inputs, UI_BIT_BTN_STOP), down(p->inputs, UI_BIT_BTN_BACK), p->pushed};
    for (unsigned k = 0; k < 4u; k++) {
        if (now_down[k] && !(p->held & 1u << k)) {
            p->since_ms[k] = now_ms;
            p->touches++;
        }
        p->held = (uint8_t)(now_down[k] ? p->held | 1u << k : p->held & ~(1u << k));
    }
    if (now_down[HELD_START] && p->knob != KNOB_PRESENT) {
        p->no_knob = true;
        p->no_knob_ms = now_ms;
    } else if (p->knob == KNOB_PRESENT || (uint32_t)(now_ms - p->no_knob_ms) > UI_NO_KNOB_MS) {
        p->no_knob = false;
    }
    /* One sample per knob reading, and "not on" on every pass without a panel. A missing knob reading is caught by the gate's own 100 ms. */
    if (polled || !present)
        knob_gate_sample(&p->gate, now_ms, p->knob == KNOB_PRESENT, now_down[HELD_START], now_down[HELD_STOP] || now_down[HELD_BACK] || now_down[HELD_KNOB]);
}

bool ui_panel_pressed(ui_panel_t *p, button_id_t button, uint32_t now_ms)
{
    /* A lost panel, a lifted knob, or either since STOP was last asked: STOP, whatever is enabled. */
    if (button == BUTTON_STOP && platform_ui_link_take_stop(&p->link)) return true;
    if (button == BUTTON_STOP && knob_gate_take_stop(&p->gate, now_ms)) return true;
    if (!p->present || (unsigned)button >= 8u || !(p->enabled & 1u << (unsigned)button)) return false;
    switch (button) {
    case BUTTON_START: return knob_gate_take_start(&p->gate, now_ms, down(p->inputs, UI_BIT_BTN_START));
    case BUTTON_STOP: return down(p->inputs, UI_BIT_BTN_STOP);
    case BUTTON_BACK: return down(p->inputs, UI_BIT_BTN_BACK);
    case BUTTON_TEMP_UP:
        if (p->steps <= 0) return false;
        p->steps--;
        return true;
    case BUTTON_TEMP_DOWN:
        if (p->steps >= 0) return false;
        p->steps++;
        return true;
    default: return false;
    }
}

void ui_panel_sensor(ui_panel_t *p, bool silent) { p->sensor_silent = silent; }

void ui_panel_hold_start(ui_panel_t *p) { p->gate.unused = true; }

void ui_panel_enable(ui_panel_t *p, button_id_t button, bool on)
{
    if ((unsigned)button >= 8u) return;
    p->enabled = (uint8_t)(on ? p->enabled | 1u << (unsigned)button : p->enabled & ~(1u << (unsigned)button));
}

const char *ui_panel_words(ui_panel_t *p, uint32_t now_ms)
{
    static const char *const LET_GO[4] = {"START IS HELD OR WET", "STOP IS HELD OR WET", "BACK IS HELD OR WET", "KNOB IS PRESSED DOWN"};
    const bool unused = p->gate.unused && !p->gate.press; /* not the one that is about to be taken */
    if (p->sensor_silent && p->present) return "KNOB SENSOR SILENT";
    if (p->no_knob || (unused && p->knob != KNOB_PRESENT)) return "PUT THE KNOB ON"; /* or START looks dead */
    for (unsigned k = 0; k < 4u; k++)
        if ((p->held & 1u << k) && (uint32_t)(now_ms - p->since_ms[k]) >= UI_HELD_MS) return LET_GO[k];
    if (unused && knob_gate_wet(&p->gate)) return "START IS WET: WIPE IT"; /* no click counts */
    if (unused) {
        p->told = true;
        p->told_ms = now_ms;
        return "TURN KNOB, THEN START";
    }
    if (!p->gate.first && !p->gate.unused) return "WAIT, THEN START"; /* KNOB_FIRST_MS after the switch-on */
    return NULL;
}

bool ui_panel_food(rtd_food_state_t state, float t_c, uint32_t at_ms, uint32_t now_ms, float *out)
{
    const bool ok = state == RTD_FOOD_OK && isfinite(t_c) && (int32_t)(now_ms - at_ms) < (int32_t)UI_FOOD_FRESH_MS;
    *out = ok ? t_c : NAN;
    return ok;
}
