// One real control update may span UI task polls. Both threads rendezvous
// at scripted boundaries. All time stamps use the fake device clock.
#include <pthread.h>
#include "base.inc"
#include "variant.h"

enum stage { IDLE_CHECK = 1, ENTRY_CHECK, REQUEST };
enum effect { NONE, DELAY, WRAP, DISABLE, CYCLE, LATCH, UNREAD, GPIO, STOP, COMPLETE, RETRY };
static const char *const labels[] = {
    "clean", "delay", "wrap32ms", "disable", "reenable", "stop_latch", "unread_stop",
    "next_gpio", "seen_stop", "published_stop", "fresh_retry"
};
static unsigned where, before, during, checks, visits, first, withdrawn, stamp;
static unsigned begin, slot, finish;
static enum effect effect;
static bool post, guarded;

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cond = PTHREAD_COND_INITIALIZER;
enum stage_actor { FREE, UPDATE, PAUSE, RESUME, QUIT };
static enum stage_actor actor;
static void signal_actor(enum stage_actor next)
{
    actor = next;
    assert(!pthread_cond_signal(&cond));
}
static void until_changed(enum stage_actor current)
{
    while (actor == current) assert(!pthread_cond_wait(&cond, &lock));
}

// Runs on the control thread at the two original permission queries or at
// the recorder entry after the last possible software veto.
static void inject(enum stage place)
{
    if (where != (unsigned)place || visits) return;
    ++visits;
    assert(actor == UPDATE && bus.tick == 340 && !critical && !mutex);
    assert(s_ui.start_frame && !s_gate.armed && s_ui.start_sub_us == 478);
    assert(micros == 518 + before);
    stamp = micros - s_ui.start_sub_us;
    if (effect == DELAY || effect == RETRY) micros += during;
    if (effect == WRAP) clock_ms += 1ULL << 32;
    if (effect == DISABLE || effect == CYCLE) button_set_enabled(BUTTON_START, false);
    if (effect == CYCLE) button_set_enabled(BUTTON_START, true);
    if (effect == LATCH) {
        // Isolate the veto input at age 40 us, independent of poll expiry.
        portENTER_CRITICAL(&s_mux);
        s_ui.stop_pending = true;
        portEXIT_CRITICAL(&s_mux);
    }
    if (effect == UNREAD || effect == STOP || effect == COMPLETE) bus.buttons = 0xfc;
    if (effect == GPIO || effect == STOP || effect == COMPLETE) {
        signal_actor(PAUSE);
        until_changed(PAUSE);
        assert(actor == RESUME && bus.tick == 341);
        assert(s_ui.sampling == (effect != COMPLETE));
        assert(s_ui.stop_pending == (effect != GPIO));
    }
}

bool test_pwm_generation(void) { return post ? unbound_pwm() : mock_pwm(); }
bool thermal_blower_start_permitted(void)
{
    ++checks;
    if (checks == 1) inject(IDLE_CHECK);
    if (checks == 2) inject(ENTRY_CHECK);
    return simulated_blower();
}

static uint64_t observation, age;
void power_set_level(uint8_t level)
{
    if (level) {
        assert(!first && level == 5);
        inject(REQUEST);
        first = bus.tick;
        age = (uint64_t)esp_timer_get_time() - observation;
        assert(age > 0);
    } else if (first && !withdrawn) withdrawn = bus.tick;
    mock_request(level);
    unbound_request(level);
    assert_inhibited();
}

static void *control(void *unused)
{
    (void)unused;
    assert(!pthread_mutex_lock(&lock));
    for (;;) {
        until_changed(FREE);
        if (actor == QUIT) break;
        assert(actor == UPDATE);
        mock_sm_set_time((uint32_t)clock_ms);
        state_machine_update();
        CHECK_CONSUMED();
        if (effect == LATCH && bus.tick == 340) assert(s_ui.stop_pending);
        power_service_tick();
        assert_inhibited();
        check_fake_pads();
        assert(state_machine_get_state() == (post ? STATE_FAULT :
                    mock_sm_get_power_level() ? STATE_PAN_DET : STATE_IDLE));
        signal_actor(FREE);
    }
    assert(!pthread_mutex_unlock(&lock));
    return NULL;
}

static void drive(enum stage_actor action)
{
    unsigned transfers = bus.transfers;
    assert(!pthread_mutex_lock(&lock));
    assert(actor == (action == UPDATE ? FREE : PAUSE));
    signal_actor(action);
    until_changed(action);
    assert(actor == FREE || (action == UPDATE && actor == PAUSE));
    assert(!critical && bus.transfers == transfers);
    assert(!pthread_mutex_unlock(&lock));
}

static bool active;
static void event(unsigned addr)
{
    if (!active || bus.tick != 341) return;
    // During the first GPIO transfer, or just after Stop was latched.
    if ((effect == GPIO && addr == MCP23S08_GPIO) ||
        (effect == STOP && addr == MCP23S08_IODIR)) {
        assert(mutex && !critical);
        drive(RESUME);
    }
}

static void poll_end(unsigned t)
{
    if (t == begin) bus.buttons = 0xfe;
    if (t == finish) bus.buttons = 0xff;
    if (effect == RETRY && t == 400) bus.buttons = 0xfe;
    if (t == 341 && effect == COMPLETE) drive(RESUME);
    if (t < 300 || t % 10 != slot) return;
    if (t == 340) micros += before;
    if (s_ui.start_frame && !first) observation = s_ui.set_ms * 1000u + s_ui.start_sub_us;
    drive(UPDATE);
}

static void run(unsigned origin, unsigned phase, unsigned width, unsigned place,
                enum effect action, unsigned early, unsigned late)
{
    begin = origin;
    finish = origin + width;
    slot = phase;
    where = place;
    effect = action;
    before = early;
    during = late;
    first = withdrawn = checks = visits = stamp = age = 0;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_init();
    state_machine_update();
    assert(state_machine_get_state() == (post ? STATE_FAULT : STATE_IDLE));
    state_machine_set_target_temp(100.0f);
    active = true;
    run_task(action == RETRY ? 500 : finish + 20, poll_end);
    active = false;
    assert(actor == FREE && visits == (unsigned)(where != 0));
    if (post) assert(!first && state_machine_get_fault() == FAULT_SELF_TEST_FAILED);
}

static void challenge(unsigned place, enum effect action, unsigned early, unsigned late)
{
    run(320, 0, action == RETRY ? 40 : 86, place, action, early, late);
    bool deny = guarded && place != REQUEST && (
        ((action == DELAY || action == RETRY) && early + late >= 60) ||
        action == WRAP || action == LATCH || action == DISABLE || action == CYCLE ||
        action == GPIO || action == STOP || action == COMPLETE);
    unsigned expected = action == GPIO || action == STOP || action == COMPLETE ? 341 : 340;
    if (deny && action == RETRY) assert(first > 400 && first <= 444);
    else assert(first == (deny ? 0 : expected));
    bool low = action == WRAP || action == LATCH || action == STOP || action == COMPLETE || action == UNREAD;
    assert(withdrawn == (low && !deny ? 350 : 0));
    assert(stamp == 40 + early);
    if (first == 340) assert(age == stamp + late + (action == WRAP ? (1ULL<<32)*1000 : 0));
    if (first == 341) assert(age >= 100);
    if (action == RETRY) assert(age < 100);
    printf("%u\t%s\t%u\t%u\t%u\t%u\t%u\t%llu\n", place, labels[action],
           early, late, stamp, first, withdrawn, (unsigned long long)age);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    if (!strcmp(argv[1], "transport")) return transport_tests();
    guarded = !strcmp(argv[1], "guard");
    assert(guarded || !strcmp(argv[1], "U366"));
    pthread_t task;
    assert(!pthread_create(&task, NULL, control, NULL));
    post = true;
    run(320, 0, 86, 0, NONE, 0, 0);
    post = false;
    puts("stage\tchallenge\tbefore_us\tduring_us\taccepted_age_us\trequest_tick\twithdraw_tick\trecorder_age_us");
    for (unsigned place = IDLE_CHECK; place <= REQUEST; ++place) {
        challenge(place, NONE, 0, 0);
        challenge(place, DELAY, 0, 59);
        challenge(place, DELAY, 0, 60);
        challenge(place, DELAY, 59, 0);
        challenge(place, DELAY, 59, 1);
        for (enum effect e = WRAP; e <= COMPLETE; ++e) challenge(place, e, 0, 0);
        if (guarded && place != REQUEST) challenge(place, RETRY, 0, 60);
    }
    for (unsigned width = 36; width <= 86; width += 25) {
        unsigned hits = 0, latest = 0;
        for (unsigned i = 320; i < 339; ++i) for (unsigned j = 0; j < 10; ++j) {
            run(i,j,width,0,NONE,0,0);
            if (!first) continue;
            assert(first > i && first <= i+width && !withdrawn);
            ++hits;
            if (first-i > latest) latest = first-i;
        }
        printf("width_ms\t%u\taccepted\t%u/190\tlatest_ms\t%u\n",width,hits,latest);
    }
    assert(!pthread_mutex_lock(&lock));
    signal_actor(QUIT);
    assert(!pthread_mutex_unlock(&lock));
    assert(!pthread_join(task,NULL));
    return 0;
}
