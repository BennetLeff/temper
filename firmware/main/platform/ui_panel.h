/* What the panel's buttons, knob and food probe mean: the plain logic of ui_esp32.c, without the bus. Host test: test/test_ui_panel.c, and with
 * the real state machine test/test_start_gate.c. Not locked: the caller holds its lock round every call. */
#ifndef UI_PANEL_H
#define UI_PANEL_H
#include <stdbool.h>
#include <stdint.h>
#include "knob.h"
#include "platform_logic.h"
#include "rtd_food.h"
#include "state_machine.h"

#define UI_HELD_MS       5000u /* a control held this long is named on the panel: jammed, or wet */
#define UI_NO_KNOB_MS    3000u /* how long "PUT THE KNOB ON" stays after a START without it */
#define UI_SILENT_MS     3000u /* the knob's sensor: no reading for so long, or from the switch-on */
#define UI_TOLD_MS       1000u /* the panel asks for a click of the knob: every pass, or in turn with another line. Older than this, it no longer does */
#define UI_FOOD_FRESH_MS 1000u /* a probe reading older than this is none */

typedef struct {
    platform_ui_link_t link; /* a lost panel is a STOP */
    knob_gate_t gate;        /* so is a lifted knob; and what a START needs */
    uint8_t inputs;          /* debounced GP levels; 0xFF = all released */
    uint8_t enabled;         /* bit per button_id_t */
    bool present;
    knob_state_t knob;
    bool pushed;
    int16_t steps;           /* knob steps not taken yet: + = TEMP_UP, - = TEMP_DOWN */
    uint8_t held;            /* START, STOP, BACK, knob push: bit set while down */
    uint32_t since_ms[4];
    bool no_knob;            /* START was pressed without the knob */
    uint32_t no_knob_ms;
    bool sensor_silent;      /* the knob's sensor gives no reading: ui_panel_sensor() */
    bool told;               /* the panel asked for a click of the knob, */
    uint32_t told_ms;        /* last at this time. That click is the answer and no setting: it changes nothing else */
    uint32_t touches;        /* presses and knob steps so far, whatever they did */
} ui_panel_t;

void ui_panel_init(ui_panel_t *p, uint32_t now_ms, bool present);
/* One pass of the UI task. inputs: the debounced GPIO register; polled: the knob was read in this pass, and gave steps. */
void ui_panel_pass(ui_panel_t *p, uint32_t now_ms, bool present, uint8_t inputs, bool polled, knob_state_t knob, bool pushed, int steps);
/* For the control task. STOP reads pressed as well while the panel is lost or the knob is off. START reads true once a press, and only for a
 * fresh press (knob_gate). TEMP_UP and TEMP_DOWN take one step each. */
bool ui_panel_pressed(ui_panel_t *p, button_id_t button, uint32_t now_ms);
/* silent: the sensor under the knob has given no good reading for UI_SILENT_MS. Then no START can work, knob on or off, and the panel says why. */
void ui_panel_sensor(ui_panel_t *p, bool silent);
/* A cook was cut off: START counts after a click of the knob only. */
void ui_panel_hold_start(ui_panel_t *p);
void ui_panel_enable(ui_panel_t *p, button_id_t button, bool on);
/* Why START does nothing, for the panel, or NULL. To be asked only where a START would be right. */
const char *ui_panel_words(ui_panel_t *p, uint32_t now_ms);
/* The food probe's temperature, if it was good and is fresh; else false and NaN. */
bool ui_panel_food(rtd_food_state_t state, float t_c, uint32_t at_ms, uint32_t now_ms, float *out);
#endif
