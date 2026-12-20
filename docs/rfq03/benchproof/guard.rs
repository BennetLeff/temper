// Specification for a *separate* progress monitor, on its own timebase.
// Model each observation as 10 us. It has no knowledge of Frame.now or software state.
// The heartbeat must change only after completing a fresh verified cycle.
#[derive(Clone, Copy)]
struct Monitor {
    previous: bool,
    age: u8,
    qualified: u8,
    lost: bool,
}
impl Monitor {
    // External reinitialization is allowed only with the independent stop asserted.
    fn initialize(level: bool) -> Self {
        Self {
            previous: level,
            age: 0,
            qualified: 0,
            lost: false,
        }
    }
    fn observe(&mut self, level: bool, permitted: bool) -> bool {
        self.lost |= !permitted;
        if self.lost {
            return false;
        }
        self.age += 1;
        if level != self.previous {
            if !(8..=12).contains(&self.age) {
                self.lost = true;
            }
            self.previous = level;
            self.age = 0;
            self.qualified = (self.qualified + 1).min(3);
        } else if self.age >= 12 {
            self.lost = true;
        }
        self.qualified == 3 && !self.lost
    }
}
fn qualified(start: bool) -> Monitor {
    let mut a = Monitor::initialize(start);
    for n in 1..=40 {
        assert_eq!(a.observe(start ^ (n / 10 % 2 == 1), true), n >= 30);
    }
    a
}
pub fn check() {
    let mut count = 0;
    for level in [false, true] {
        let mut cold = Monitor::initialize(level);
        for _ in 0..1000 {
            assert!(!cold.observe(level, true));
        }
        for interval in 1..=16 {
            let mut m = qualified(level);
            for _ in 1..interval {
                m.observe(level, true);
            }
            assert_eq!(m.observe(!level, true), (8..=12).contains(&interval));
            if m.lost {
                for n in 1..=100 {
                    assert!(!m.observe(n / 10 % 2 == 0, true));
                }
            }
        }
        // Include the case where a short to a rail produces one extra apparently valid edge.
        for age in 0..12 {
            let mut live = qualified(level);
            for _ in 0..age {
                assert!(live.observe(level, true));
            }
            let mut trip = live;
            assert!(!trip.observe(level, false));
            assert!(!trip.observe(!level, true));
            for stuck in [false, true] {
                let mut m = live;
                let latency = (1..=13).find(|_| !m.observe(stuck, true)).unwrap();
                assert_eq!(
                    latency,
                    if stuck == level {
                        12 - age
                    } else if age < 7 {
                        1
                    } else {
                        13
                    }
                );
                // Model a logical series veto of five commands and an independent PWM grant.
                for demand in 0_u8..64 {
                    let mut latched = m;
                    for n in 1..=30 {
                        let passed = if latched.observe(n / 10 % 2 == 1, true) {
                            demand
                        } else {
                            0
                        };
                        assert_eq!(passed, 0);
                    }
                    count += 1;
                }
            }
        }
    }
    assert_eq!(count, 3072);
    println!("External monitor model: 32 edge intervals, {count} stuck-line and demand cases. Fault retained. An unchanged input expires after 12 monitor ticks from its last accepted edge. A spurious edge can add one tick from fault onset.");
    let mut m = qualified(false);
    for n in 1..=1000 {
        // A free-running peripheral could continue toggling with the supervisor dead.
        assert!(m.observe(n / 10 % 2 == 1, true));
    }
    // Remove all monitor clock events while software is frozen. The output never changes.
    let held = m.qualified == 3 && !m.lost;
    assert!(held);
    println!("Negative controls: a clocked but unrelated toggle passes. A stalled monitor with no independent cutoff retains its last grant. Neither case supplies a progress guarantee.");
}
