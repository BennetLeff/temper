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
    static const unsigned order[] = {9, 0, 1};
    assert(transfers < 3 && addr == order[transfers]);
    ++transfers;
    if (bus.tick != 340)
        return false;
    if (addr == 9 && mode == BAD_GPIO)
        return true;
    if (addr == 0) {
        if (mode == LATE_STOP)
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
    return false;
}
static void confirm_end(void) {
    assert(confirming && transfers == 3);
    confirming = false;
    if (mode <= OLD_TOKEN)
        assert(micros - first_us == 30);
    if (mode == OLD_TOKEN && start == 320 && phase == 0)
        ++held_checks;
    if (bus.tick == 340 && mode == CHANGED_DIR)
        bus.reg[0] = UI_EXP_IODIR;
    if (bus.tick == 340 && mode == CHANGED_POL)
        bus.reg[1] = 0;
}
