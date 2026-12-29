/* The panel's buttons, knob and probe as the control task sees them (main/platform/ui_panel.c), from the raw expander byte on. */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "ui_board_map.h"
#include "ui_panel.h"

static ui_panel_t p;
static platform_debounce_t deb;
static uint32_t now;
static uint8_t raw = 0xFFu;
static bool present = true, knob_on = true, pushed;

/* One pass of the UI task a millisecond, a knob reading every fifth. */
static void pass(int ms, int steps)
{
    while (ms-- > 0) {
        now++;
        ui_panel_pass(&p, now, present, platform_debounce_step(&deb, raw, UI_DEBOUNCE_POLLS), now % 5u == 0u, knob_on ? KNOB_PRESENT : KNOB_ABSENT, pushed, steps);
        steps = 0;
    }
}
static void fresh(void)
{
    raw = 0xFFu; present = knob_on = true; pushed = false;
    platform_debounce_init(&deb);
    ui_panel_init(&p, now, true);
    pass(500, 0);
    assert(!strcmp(ui_panel_words(&p, now), "WAIT, THEN START"));
    pass(9600, 0);
    assert(ui_panel_pressed(&p, BUTTON_STOP, now) == false && ui_panel_words(&p, now) == NULL);
}
static bool asked(button_id_t b) { return ui_panel_pressed(&p, b, now); }

/* Pressed is low, each button has its own bit, and 15 equal readings make a press. */
static void test_each_button(void)
{
    static const struct { button_id_t b; uint8_t bit; } B[] = {{BUTTON_START, 1u}, {BUTTON_STOP, 2u}, {BUTTON_BACK, 4u}};
    for (unsigned k = 0; k < 3u; k++) {
        fresh();
        raw = (uint8_t)~B[k].bit;
        pass(14, 0);
        assert(!asked(BUTTON_START) && !asked(BUTTON_STOP) && !asked(BUTTON_BACK));
        pass(6, 0);
        for (unsigned j = 0; j < 3u; j++) assert(asked(B[j].b) == (j == k));
        assert(!asked(BUTTON_TEMP_UP) && !asked(BUTTON_TEMP_DOWN));
        assert(asked(B[k].b) == (B[k].b != BUTTON_START)); /* STOP and BACK are levels, START is one press */
        raw = 0xFFu;
        pass(20, 0);
        assert(!asked(B[k].b));
        for (int n = 0; n < 200; n++) { raw = n & 1 ? 0xFFu : (uint8_t)~B[k].bit; pass(5, 0); assert(!asked(B[k].b)); } /* bounce */
    }
}

/* A lost panel or a lifted knob is a STOP, also one that is over before anybody asks, and also with STOP disabled. */
static void test_lost_is_stop(void)
{
    for (int k = 0; k < 2; k++) {
        fresh();
        ui_panel_enable(&p, BUTTON_STOP, false);
        if (k) knob_on = false; else present = false;
        pass(5, 0);
        assert(asked(BUTTON_STOP) && !asked(BUTTON_START));
        knob_on = present = true;
        pass(5, 0);
        if (k) assert(!asked(BUTTON_STOP));
        pass(500, 0);
        assert(!asked(BUTTON_STOP));
        if (k) knob_on = false; else present = false;
        pass(5, 0);
        knob_on = present = true;
        pass(50, 0);
        assert(asked(BUTTON_STOP) && !asked(BUTTON_STOP));
    }
    fresh();
    platform_ui_link_reset_seen(&p.link);
    assert(asked(BUTTON_STOP) && asked(BUTTON_STOP));
    platform_ui_link_reacquired(&p.link, now);
    assert(asked(BUTTON_STOP) && !asked(BUTTON_STOP));
}

/* START does nothing while STOP, BACK or the knob is held, nor just after. */
static void test_start_beside_another(void)
{
    for (int k = 0; k < 3; k++) {
        fresh();
        if (k == 2) pushed = true; else raw = (uint8_t)~(k ? UI_BIT_BTN_BACK : UI_BIT_BTN_STOP);
        pass(1000, 0);
        raw &= (uint8_t)~UI_BIT_BTN_START;
        for (int n = 0; n < 100; n++) { pass(1, 0); assert(!asked(BUTTON_START)); }
        raw = (uint8_t)~UI_BIT_BTN_START; pushed = false;
        for (int n = 0; n < 1000; n++) { pass(1, 0); assert(!asked(BUTTON_START)); }
        raw = 0xFFu;
        pass(400, 1); /* a click before the panel asked for it does not do */
        assert(!strcmp(ui_panel_words(&p, now), "TURN KNOB, THEN START"));
        pass(1, 1);
        pass(1, 0);
        raw = (uint8_t)~UI_BIT_BTN_START;
        pass(25, 0);
        assert(asked(BUTTON_START));
    }
}

static void test_disabled_and_steps(void)
{
    fresh();
    ui_panel_enable(&p, BUTTON_START, false);
    raw = (uint8_t)~UI_BIT_BTN_START;
    pass(30, 0);
    assert(!asked(BUTTON_START));
    ui_panel_enable(&p, BUTTON_START, true);
    pass(5000, 0);
    assert(!asked(BUTTON_START)); /* it went down long ago: held, not pressed */
    fresh();
    pass(1, 3);
    assert(asked(BUTTON_TEMP_UP) && asked(BUTTON_TEMP_UP) && !asked(BUTTON_TEMP_DOWN) && asked(BUTTON_TEMP_UP) && !asked(BUTTON_TEMP_UP));
    pass(1, -2);
    assert(asked(BUTTON_TEMP_DOWN) && !asked(BUTTON_TEMP_UP) && asked(BUTTON_TEMP_DOWN) && !asked(BUTTON_TEMP_DOWN));
    for (int n = 0; n < 50; n++) pass(1, 9);
    assert(p.steps == 100);
    knob_on = false;
    pass(1, 0);
    assert(!asked(BUTTON_TEMP_UP));
}

/* The click that the panel asks for frees START and is no setting: whichever way, and all of it that came in one reading. The next ones are. Asked for
 * no longer, as in a cook or under another message: a setting, and it frees nothing. */
static void test_the_click_it_asks_for(void)
{
    for (int k = 0; k < 6; k++) {
        fresh();
        knob_on = false;
        raw = (uint8_t)~UI_BIT_BTN_START;
        pass(100, 0);
        raw = 0xFFu;
        knob_on = true;
        pass(100, 0);
        assert(!strcmp(ui_panel_words(&p, now), "TURN KNOB, THEN START"));
        const uint32_t t = p.touches;
        if (k == 4) pass(900, 0);
        if (k == 5) pass(1100, 0);
        pass(1, k == 1 ? -1 : k == 2 ? 2 : k == 3 ? -3 : 1);
        assert(p.touches == t + 1u); /* somebody is there, all the same */
        if (k == 5) {
            assert(asked(BUTTON_TEMP_UP) && !strcmp(ui_panel_words(&p, now), "TURN KNOB, THEN START"));
            continue;
        }
        assert(!asked(BUTTON_TEMP_UP) && !asked(BUTTON_TEMP_DOWN) && ui_panel_words(&p, now) == NULL);
        pass(1, -2);
        assert(asked(BUTTON_TEMP_DOWN) && asked(BUTTON_TEMP_DOWN) && !asked(BUTTON_TEMP_DOWN));
    }
}

/* What keeps START from working is named, by its control, after 5 s; and at once when the knob is off. */
static void test_words(void)
{
    static const char *const W[4] = {"START IS HELD OR WET", "STOP IS HELD OR WET", "BACK IS HELD OR WET", "KNOB IS PRESSED DOWN"};
    for (unsigned k = 0; k < 4u; k++) {
        fresh();
        if (k < 3u) raw = (uint8_t)~(1u << k); else pushed = true;
        pass(4900, 0);
        assert(ui_panel_words(&p, now) == NULL);
        pass(200, 0);
        assert(!strcmp(ui_panel_words(&p, now), W[k]) && strlen(W[k]) <= 21u);
        pass(3600000, 0);
        assert(!strcmp(ui_panel_words(&p, now), W[k]));
        raw = 0xFFu; pushed = false;
        pass(20, 0);
        if (k == 0) { /* that START did nothing. It takes a click, with START up */
            assert(!strcmp(ui_panel_words(&p, now), "TURN KNOB, THEN START"));
            raw = (uint8_t)~UI_BIT_BTN_START;
            pass(20, 0);
            pass(1, 1);
            raw = 0xFFu;
            pass(20, 0);
            assert(!strcmp(ui_panel_words(&p, now), "TURN KNOB, THEN START"));
            pass(1, -1);
        }
        assert(ui_panel_words(&p, now) == NULL);
    }
    fresh();
    knob_on = false;
    pass(1000, 0);
    assert(ui_panel_words(&p, now) == NULL && !asked(BUTTON_START));
    raw = (uint8_t)~UI_BIT_BTN_START;
    pass(20, 0);
    assert(!strcmp(ui_panel_words(&p, now), "PUT THE KNOB ON"));
    raw = 0xFFu;
    pass(2500, 0);
    assert(!strcmp(ui_panel_words(&p, now), "PUT THE KNOB ON"));
    pass(3600000, 0);
    assert(!strcmp(ui_panel_words(&p, now), "PUT THE KNOB ON")); /* START takes the knob twice over: on, and turned */
    knob_on = true;
    pass(20, 0);
    assert(!strcmp(ui_panel_words(&p, now), "TURN KNOB, THEN START") && strlen("TURN KNOB, THEN START") <= 21u);
}

/* A dead sensor under the knob: said at once, with the knob on or off and without a START. A lost panel is another matter. */
static void test_silent_sensor(void)
{
    fresh();
    knob_on = false;
    ui_panel_sensor(&p, true);
    pass(20, 0);
    assert(!strcmp(ui_panel_words(&p, now), "KNOB SENSOR SILENT") && !asked(BUTTON_START));
    ui_panel_sensor(&p, false);
    assert(ui_panel_words(&p, now) == NULL);
}

static void test_food(void)
{
    float t;
    assert(ui_panel_food(RTD_FOOD_OK, 61.5f, 1000u, 1999u, &t) && t == 61.5f);
    assert(!ui_panel_food(RTD_FOOD_OK, 61.5f, 1000u, 2000u, &t) && isnan(t)); /* the UI task stopped: no reading */
    assert(ui_panel_food(RTD_FOOD_OK, 61.5f, UINT32_MAX - 10u, 5u, &t));
    assert(!ui_panel_food(RTD_FOOD_OK, NAN, 1000u, 1001u, &t));
    for (int s = 0; s < 12; s++)
        if (s != (int)RTD_FOOD_OK) assert(!ui_panel_food((rtd_food_state_t)s, 61.5f, 1000u, 1001u, &t) && isnan(t));
}

/* A touch is a press or a step, whatever it does; holding is not one more. It ends the beep at the timer's end. */
static void test_touches(void)
{
    static const uint8_t BIT[3] = {UI_BIT_BTN_START, UI_BIT_BTN_STOP, UI_BIT_BTN_BACK};
    fresh();
    pass(500, 0);
    uint32_t n = p.touches;
    for (unsigned k = 0; k < 4u; k++) {
        ui_panel_enable(&p, BUTTON_START, false);
        if (k < 3u) raw = (uint8_t)(raw & ~BIT[k]); else pushed = true;
        pass(1000, 0);
        raw = 0xFFu; pushed = false;
        pass(300, 0);
        assert(p.touches == ++n);
    }
    pass(1, -1);
    assert(p.touches == n + 1u);
    pass(1000, 0);
    assert(p.touches == n + 1u);
}

int main(void)
{
    now = 7;
    test_each_button();
    test_lost_is_stop();
    test_start_beside_another();
    test_disabled_and_steps();
    test_words();
    test_silent_sensor();
    test_the_click_it_asks_for();
    test_food();
    test_touches();
    now = UINT32_MAX - 3000u; /* the clock turns over in the middle of it */
    test_words();
    test_each_button();
    puts("ui panel: all tests passed");
    return 0;
}
