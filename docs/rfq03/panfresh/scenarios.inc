extern void configure_detector(const char *name, bool replacement);
static const char *mode;
static bool replacement, finished;
static unsigned reads, challenged, zero, entered, resumed, started;


int64_t capture_clock_us(void) { return esp_timer_get_time(); }
void lag(unsigned us) { clock_ms += us / 1000u; micros += us % 1000u; }

unsigned next_edges(void)
{
    ++reads;
    return bus.tick == 380 ? 8 : 5;
}

const char *injection(void) { return bus.tick == challenged ? mode : ""; }

void power_set_level(uint8_t level)
{
    if (level) {
        assert(bus.tick == 340 && level == 5 && !started);
        started = bus.tick;
    } else if (started && !zero) zero = bus.tick;
    mock_request(level);
    unbound_request(level);
    assert_inhibited();
}

static void step(unsigned tick)
{
    if (tick == 320) bus.buttons = 0xfe;
    if (tick == 341) bus.buttons = 0xff;
    if (finished || tick < 300 || tick % 10 || (tick > 380 && tick < 490)) return;
    if (tick == challenged) {
        assert(sm_get_context()->pan_detect_confidence == 2);
        assert(state_machine_get_state() == (replacement ? STATE_NO_PAN : STATE_PAN_DET));
        if (replacement) assert(get_time_ms() < 20);
    }
    mock_sm_set_time(get_time_ms());
    state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    system_state_t after = state_machine_get_state();
    if (tick == 370 && after == STATE_PREHEAT) entered = tick;
    if (tick == 380) assert(after == STATE_NO_PAN && zero == 380);
    if (tick == 510 && after == STATE_PREHEAT) resumed = tick;
    if (tick == challenged) finished = true;
}

int main(int argc, char **argv)
{
    assert(argc == 3 && PAN_CONFIDENCE_REQUIRED == 3);
    replacement = !strcmp(argv[1], "replacement");
    mode = argv[2];
    challenged = replacement ? 510 : 370;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    configure_detector(mode, replacement);
    mock_sm_set_time(get_time_ms());
    state_machine_init();
    state_machine_update();
    state_machine_set_target_temp(30.0f);
    run_task(challenged + 1, step);
    bool expected = TRIAL ?
        (!strcmp(mode, "fresh") || !strcmp(mode, "delayed") || !strcmp(mode, "same_raw")) :
        (strcmp(mode, "invalid") && strcmp(mode, "refused"));
    assert(finished && started == 340 && reads == (replacement ? 7 : 3));
    assert(entered == ((expected || replacement) ? 370u : 0u));
    assert(resumed == ((expected && replacement) ? challenged : 0));
    assert(zero == (replacement ? 380u : expected ? 0u : 370u));
    if (expected) {
        assert(!sm_get_context()->message_pending && state_machine_get_state() == STATE_PREHEAT);
    } else {
        assert(sm_get_context()->message_pending && !sm_get_context()->pan_detect_confidence);
        assert(!sm_get_context()->initial_pan_impedance && !sm_get_context()->profile.active);
        assert(sm_get_context()->message_next_state == (replacement ? STATE_COOLDOWN : STATE_IDLE));
    }
    printf("%s\t%s\t%s\t%u\t%u\t%u\t%u\t%s\n", TRIAL ? "trial" : "previous", argv[1], mode,
           reads, zero, entered, resumed, expected ? "PREHEAT" : replacement ? "pending_cooldown" : "pending_idle");
    return 0;
}
