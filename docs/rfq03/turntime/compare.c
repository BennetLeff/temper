// Same sanitized transport fixture as the real API tests. full.inc is the
// unmodified U246 queue, extracted after checking its applied source hash.
static void consume(unsigned addr);
#include "transport.inc"
static void consume(unsigned addr) { (void)addr; }
static struct {
    uint64_t turn_ms[TURN_CAPACITY];
    uint8_t turn_head;
    int16_t enc_steps;
} prior;
#define s_ui prior
#define turn_count_locked old_count
#define drop_turn_locked old_drop
#define add_turns_locked old_add
#define expire_turns_locked old_expire
#include "full.inc"
#undef s_ui
#undef turn_count_locked
#undef drop_turn_locked
#undef add_turns_locked
#undef expire_turns_locked

static void check_state(uint64_t now)
{
    assert(s_ui.enc_steps == prior.enc_steps && s_ui.turn_head == prior.turn_head);
    assert(turn_count_locked() == old_count());
    for (unsigned j = 0; j < old_count(); ++j) {
        unsigned i = (prior.turn_head + j) % TURN_CAPACITY;
        uint64_t age = now - prior.turn_ms[i];
        assert(age < KNOB_LOST_MS && turn_age_locked(j, now) == age);
    }
}

static void both(int delta, uint64_t sample, uint64_t now)
{
    old_add(delta, sample, now);
    add_turns_locked(delta, sample, now);
    check_state(now);
}

static uint32_t rng = 14917;
static uint32_t draw(void)
{
    rng ^= rng << 13;
    rng ^= rng >> 17;
    return rng ^= rng << 5;
}

int main(void)
{
    setup(0);
    portENTER_CRITICAL(&s_mux);
    uint64_t base = UINT32_MAX - 55ULL;
    unsigned splits = 0;
    for (unsigned h = 0; h < TURN_CAPACITY; ++h) {
        for (int n = 1; n <= (int)TURN_CAPACITY; ++n) {
            for (int k = 0; k <= n; ++k) {
                s_ui.turn_head = prior.turn_head = h;
                s_ui.enc_steps = prior.enc_steps = 0;
                both(k, base, base);
                both(n - k, base + 1, base + 1);
                both(0, base + 100, base + 100);
                assert(s_ui.enc_steps == n - k);
                ++splits;
            }
        }
    }
    printf("prefix splits across all head positions: %u\n", splits);
    uint64_t now = base + 200, last = now;
    for (unsigned i = 0; i < 250000; ++i) {
        uint32_t r = draw();
        now += r % 7;
        if (i % 601 == 0) now += 1ULL << 32;
        if (i % 313 == 0) now += 256;
        // Delayed samples remain ordered. Reads can occur before publication.
        uint64_t sample = now - (draw() % 128);
        if (sample < last) sample = last;
        if (i % 4 == 0) sample = now;
        last = sample;
        int dir = r & 1 ? 1 : -1;
        int delta = dir * (int)(draw() % (i % 7 ? 13 : 224));
        both(delta, sample, now);
        if (s_ui.enc_steps && i % 3 == 0) {
            old_drop();
            drop_turn_locked();
            check_state(now);
        }
    }
    printf("ordered mixed operations: 250000\n");
    both(100, now + 300, now + 300);
    both(0, now + 399, now + 399);
    both(0, now + 498, now + 498); // max age 198 ms
    assert(!s_ui.enc_steps);
    add_turns_locked(1, now + 505, now + 505);
    add_turns_locked(1, now + 504, now + 506); // out of order
    assert(s_ui.enc_steps == 1);
    expire_turns_locked(now + 504); // clock regresses
    assert(!s_ui.enc_steps);
    portEXIT_CRITICAL(&s_mux);
    printf("guarded clock and ordering controls passed\n");
    return 0;
}
