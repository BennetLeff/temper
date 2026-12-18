/* Script the cross-core ordering with a real second call stack. No host
 * wall-clock timing is used. The simulated device clock advances explicitly. */
#include <stdbool.h>
#include <pthread.h>
static void consume(unsigned addr);
static void begin_poll(void);
static void window(bool after);
static int park(unsigned ticks);
static void signal_ready(void);
#define TEMPER_UI_WAKE_REPLAY 1
#define xSemaphoreCreateBinaryStatic(p) (*(p) = 2)
#include "timed.inc"
#include "period.h"

enum challenge {
    CLEAN,
    STOP,
    TIMEOUT,
    OLD_TOKEN,
    STOP_LOW,
    BACK_LOW,
    RELEASE,
    GPIO_FAIL,
    SENSOR_FAIL,
    LIFT,
    LATE_LIFT,
    DISABLE,
    PAUSE,
    WRAP,
    LATER_FRAME,
    LATE_RELEASE,
    LATE_BACK,
    LATE_STOP
};
static enum challenge mode;
static unsigned start, phase, offset, latency, hits, reads, latest, parked, wakes, issued;
static unsigned earliest, slowest, wait_start, observation;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cond = PTHREAD_COND_INITIALIZER;
enum handoff { IDLE, CALL, WAITING, READY, EXIT };
static enum handoff actor;
static void move(enum handoff stage) {
    actor = stage;
    assert(!pthread_cond_signal(&cond));
}
static void wait_change(enum handoff state) {
    while (actor == state)
        assert(!pthread_cond_wait(&cond, &lock));
}
static int park(unsigned ticks) {
    assert(!critical && ticks == 1 && mode != STOP && actor == CALL);
    assert(s_start_wait && s_start_sampling && s_ui.sampling);
    assert(micros >= wait_start && micros == offset && offset == 113);
    ++parked;
    if (mode == TIMEOUT || mode == OLD_TOKEN)
        return mode == OLD_TOKEN;
    move(WAITING);
    wait_change(WAITING);
    assert(actor == READY);
    return pdTRUE;
}
static void signal_ready(void) {
    assert(!critical && !s_ui.sampling && !s_start_sampling);
    assert(!pthread_mutex_lock(&lock));
    assert(actor == WAITING);
    if (mode == LATER_FRAME && bus.tick == 340) {
        /* Semaphore delivered. The reader has yet to be scheduled. */
        assert(!pthread_mutex_unlock(&lock));
        return;
    }
    ++wakes;
    if (mode == DISABLE)
        button_set_enabled(BUTTON_START, false);
    if (mode == PAUSE)
        ++clock_ms;
    if (mode == WRAP)
        clock_ms += (1ULL << 32);
    assert(micros >= offset);
    if (mode == CLEAN) {
        assert(micros == 478 && observation == micros);
        if (micros + latency - offset > slowest)
            slowest = micros + latency - offset;
    }
    micros += latency;
    move(READY);
    wait_change(READY);
    assert(actor == IDLE);
    assert(!pthread_mutex_unlock(&lock));
}
static void *reader(void *unused) {
    (void)unused;
    assert(!pthread_mutex_lock(&lock));
    for (;;) {
        wait_change(IDLE);
        if (actor == EXIT)
            break;
        assert(actor == CALL);
        if (button_is_pressed(mode == STOP ? BUTTON_STOP : BUTTON_START)) {
            if (!hits++)
                latest = bus.tick - start;
            if (mode != STOP)
                assert(!button_is_pressed(BUTTON_START));
        }
        move(IDLE);
    }
    assert(!pthread_mutex_unlock(&lock));
    return NULL;
}
static bool due(void) {
    unsigned tick = bus.tick;
    return tick >= 320 && issued != tick &&
           (mode <= OLD_TOKEN ? tick % CONTROL_LOOP_PERIOD_MS == phase : tick == 340);
}
static void dispatch(void) {
    assert(!critical && due());
    unsigned saved = micros;
    issued = bus.tick;
    /* The current poll's GPIO snapshot is already complete. */
    if (mode == LATE_RELEASE)
        bus.buttons = 0xff;
    if (mode == LATE_BACK)
        bus.buttons = 0xfa;
    if (mode == LATE_STOP)
        bus.buttons = 0xfc;
    ++reads;
    micros = offset;
    assert(!pthread_mutex_lock(&lock));
    assert(actor == IDLE);
    move(CALL);
    wait_change(CALL);
    assert(actor == WAITING || actor == IDLE);
    assert(!pthread_mutex_unlock(&lock));
    micros = saved;
}
static void consume(unsigned addr) {
    if (addr == 99 && due() && offset <= micros)
        dispatch();
}
static void begin_poll(void) {
    wait_start = micros;
    if (s_start_sampling && micros > earliest)
        earliest = micros;
}
static void window(bool after) {
    if (!after) {
        observation = micros;
        if (bus.tick == 340 && mode == LATE_LIFT)
            m.x = m.y = m.z = 0;
    }
    if (mode == LATER_FRAME && after && bus.tick > 340 && actor == WAITING && s_ui.start_frame) {
        assert(s_gate.armed && micros == 478 && s_ui.set_ms == ui_now_ms());
        signal_ready();
    }
    if (due() && (after || offset <= micros))
        dispatch();
}
static void inject(unsigned t) {
    if (t == start)
        bus.buttons = mode == STOP ? 0xfd : 0xfe;
    if (t == start + (mode == STOP ? 1u : 100u))
        bus.buttons = 0xff;
    if (t == 339) {
        switch (mode) {
        case STOP_LOW:
            bus.buttons = 0xfc;
            break;
        case BACK_LOW:
            bus.buttons = 0xfa;
            break;
        case RELEASE:
            bus.buttons = 0xff;
            break;
        case GPIO_FAIL:
            bus.fail_input = true;
            break;
        case SENSOR_FAIL:
            bus.fail_sensor = true;
            break;
        case LIFT:
            m.x = m.y = m.z = 0;
            break;
        default:
            break;
        }
    }
    if (t == 341 && mode == LATE_STOP)
        assert(button_is_pressed(BUTTON_STOP));
    if (t == 340 && mode == STOP_LOW)
        assert(button_is_pressed(BUTTON_STOP));
    if (t == 347 && (mode == LIFT || mode == LATE_LIFT))
        assert(button_is_pressed(BUTTON_STOP));
}
static void one(void) {
    setup(0);
    hits = latest = reads = parked = wakes = issued = 0;
    run_task(520, inject);
    assert(!s_start_wait && !s_start_sampling && actor == IDLE);
    assert(reads == (mode <= OLD_TOKEN ? 20u : 1u));
    if (mode == STOP)
        assert(hits && latest > 0 && latest <= 10 && !parked);
    else
        assert(hits <= 1 && (!hits || (latest >= 15 && latest <= 100)));
}
static void sweep(unsigned at, unsigned delay, enum challenge test) {
    mode = test;
    offset = at;
    latency = delay;
    unsigned seen = 0, lag = 0, n = 0, r = 0;
    for (start = 320; start < 339; start++)
        for (phase = 0; phase < 10; phase++) {
            one();
            n += parked;
            r += wakes;
            if (hits)
                ++seen;
            if (latest > lag)
                lag = latest;
        }
    printf("%u\t%u\t%s\t%u\t190\t%u\t%u\t%u\n", at, delay,
           mode == CLEAN     ? "Start"
           : mode == STOP    ? "Stop"
           : mode == TIMEOUT ? "Timeout"
                             : "Stale",
           seen, lag, n, r);
    bool pass = mode == STOP || (mode == CLEAN && at < 578 && delay < 100);
    assert(seen == (pass ? 190u : 0u));
}
int main(void) {
    pthread_t worker;
    assert(!pthread_create(&worker, NULL, reader, NULL));
    puts("read_us\twake_us\ttrial\thits\tcases\tlatest_ticks\twaits\tsignals");
    for (unsigned i = 0; i < 5; i++) {
        const unsigned at[] = {113, 479, 577, 578, 999};
        sweep(at[i], 1, CLEAN);
        sweep(at[i], 1, STOP);
    }
    sweep(113, 99, CLEAN);
    sweep(113, 100, CLEAN);
    sweep(113, 1, TIMEOUT);
    sweep(113, 1, OLD_TOKEN);
    printf("latest_wait_open_us %u max_modeled_pause_us %u\n", earliest, slowest);
    start = 320;
    const char *names[] = {"Stop",       "Back",        "Release",  "GPIO",    "Hall",
                           "Lift",       "AfterSample", "Disabled", "Pause",   "Wrap",
                           "LaterFrame", "LateRelease", "LateBack", "LateStop"};
    for (mode = STOP_LOW; mode <= LATE_STOP; mode++) {
        one();
        printf("challenge\t%s\t%u\t%u\t%u\n", names[mode - STOP_LOW], hits, parked, wakes);
        assert(hits == (mode == LATE_LIFT || mode >= LATE_RELEASE));
        assert(parked == (mode >= SENSOR_FAIL) && parked == wakes);
    }
    assert(!pthread_mutex_lock(&lock));
    move(EXIT);
    assert(!pthread_mutex_unlock(&lock));
    assert(!pthread_join(worker, NULL));
}
