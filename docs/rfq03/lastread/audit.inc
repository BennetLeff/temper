static bool confirming;
static unsigned first_us, transfers, held_checks;
static void confirm_begin(void) {
    assert(!confirming);
    confirming = true;
    first_us = micros;
    transfers = 0;
}
static bool audit(unsigned addr) {
    if (!confirming)
        return false;
    static const unsigned order[] = {
#if CONTROL || EXTRA == 4
        9,
#endif
        0, 1,
#if !CONTROL
        9,
#endif
    };
    assert(transfers < EXTRA && addr == order[transfers]);
    ++transfers;
    if (bus.tick != 340)
        return false;
    // The 10 us pulse occupies only the first post-Hall transfer.
    if (mode >= BRIEF_STOP && mode <= BRIEF_RELEASE) {
        const uint8_t pins[] = {0xfc, 0xfa, 0xff};
        bus.buttons = transfers == 1 ? pins[mode - BRIEF_STOP] : 0xfe;
    }
    // A pulse wholly between GPIO snapshots remains invisible.
    if (mode >= GAP_STOP && mode <= GAP_RELEASE) {
        const uint8_t pins[] = {0xfc, 0xfa, 0xff};
        bus.buttons = transfers == 2 ? pins[mode - GAP_STOP] : 0xfe;
    }
    if (addr == 0) {
        if ((CONTROL || EXTRA == 4) && (mode == LATE_STOP || mode == BRIEF_STOP))
            assert(s_ui.stop_pending && !s_gate.armed);
        if (mode == BAD_DIR)
            return true;
        if (mode == CHANGED_DIR)
            bus.reg[0] = 0xff;
        if (mode == AFTER_STOP)
            bus.buttons = 0xfc;
        if (mode == AFTER_BACK)
            bus.buttons = 0xfa;
        if (mode == AFTER_RELEASE)
            bus.buttons = 0xff;
    }
    if (addr == 1) {
        if (mode == BAD_POL)
            return true;
        if (mode == CHANGED_POL)
            bus.reg[1] = 1;
    }
    if (addr == 9) {
        if (mode == BAD_GPIO && (EXTRA == 3 || transfers == 1))
            return true;
        if (transfers == EXTRA) {
            if (mode == FINAL_FAIL)
                return true;
            if (mode == LATE_IPOL) {
                // After IPOL readback, invert the Stop bit as Stop goes low.
                bus.reg[1] = UI_BIT_BTN_STOP;
                bus.buttons = 0xfc;
            }
        }
    }
    return false;
}
static void confirm_end(void) {
    assert(confirming && transfers == EXTRA);
    confirming = false;
    if (mode <= OLD_TOKEN)
        assert(micros - first_us == 10 * EXTRA);
    if (mode == OLD_TOKEN && start == 320 && phase == 0)
        ++held_checks;
    if (bus.tick != 340)
        return;
    if (mode == CHANGED_DIR)
        bus.reg[0] = UI_EXP_IODIR;
    if (mode == CHANGED_POL || mode == LATE_IPOL)
        bus.reg[1] = 0;
    if (mode >= MISSED_STOP && mode <= MISSED_RELEASE) {
        const uint8_t pins[] = {0xfc, 0xfa, 0xff};
        bus.buttons = pins[mode - MISSED_STOP];
    }
}
static bool expected_start(void) {
    // LATE_LIFT is checked separately by the inherited fixture.
    return mode >= MISSED_STOP ||
           (CONTROL && mode >= AFTER_STOP && mode <= AFTER_RELEASE) ||
           (!CONTROL && EXTRA == 3 && mode >= BRIEF_STOP && mode <= BRIEF_RELEASE);
}
