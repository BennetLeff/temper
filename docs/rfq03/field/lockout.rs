// U54, U75 and U76 are clocks 2, 0 and 1. No propagation delay or metastability.
// A falling CLR_N overrides a clock. Raising CLR_N is not a clock.
#[derive(Clone, Copy)]
struct State {
    q: u8,
    clocks: u8,
    clean: bool,
    power: bool,
}
impl State {
    fn step(
        &mut self,
        clocks: u8,
        enables: u8,
        power: bool,
        local: bool,
        field: bool,
        dis: u8,
        excursion: bool,
    ) {
        // U89: async clear from U88, only the rising U57 output can set D=1.
        self.clean = !(dis == 3 && excursion) && (self.clean || (power && !self.power));
        let start = field && power && self.clean;
        // Assume U54 D (quiet) high for the worst exposure.
        self.q = if start && local {
            (self.q | (clocks & !self.clocks)) & enables
        } else {
            0
        };
        self.clocks = clocks;
        self.power = power;
    }
}
fn field_cycle() {
    let mut trials = 0;
    for q in 0..8 {
        for before in 0..8 {
            for during in 0..8 {
                for enable in 0..8 {
                    for after in 0..8 {
                        let mut s = State {
                            q,
                            clocks: before,
                            clean: true,
                            power: true,
                        };
                        s.step(during, 7, true, true, false, 0, false);
                        assert_eq!(s.q, 0);
                        s.step(during, 7, true, true, true, 3, false);
                        assert_eq!(s.q, 0, "held level must not set");
                        s.step(after, enable, true, true, true, 3, false);
                        assert_eq!(s.q, after & !during & enable);
                        trials += 1;
                    }
                }
            }
        }
    }
    println!("{trials} detected field interruptions. U54/U75/U76 cleared. Held clocks never reasserted a request.");
    // Negative control: contactors release during a long dropout hidden by U82 C-E short.
    let mut stuck = State {
        q: 7,
        clocks: 7,
        power: true,
        clean: true,
    };
    for _ in 0..2 {
        stuck.step(7, 7, true, true, true, 3, false);
    }
    assert_eq!(stuck.q, 7);
    println!("A stuck-good proof or missed dip can retain both coil commands. A new spurious edge after return can set them.");
    // Deposited delay hypotheses, not measurements. An inertial proof detector
    // misses dips no longer than its response. Assume adequate clear width once seen.
    let mut missed = 0;
    for delay_us in [1, 10, 100, 1000] {
        for width_us in [1, 5, 20, 50, 200, 500, 2000, 10000] {
            let mut s = stuck;
            s.step(7, 7, true, true, width_us <= delay_us, 3, false);
            s.step(7, 7, true, true, true, 3, false);
            if s.q != 0 {
                missed += 1;
            }
        }
    }
    assert_eq!(missed, 13);
    println!("{missed}/32 hypothetical inertial delay cases retained commands. These counts do not estimate physical probabilities.");
}

fn detector() {
    for dis in 0..4 {
        for excursion in [false, true] {
            let mut s = State {
                q: 7,
                clocks: 0,
                power: true,
                clean: true,
            };
            s.step(0, 7, true, true, true, dis, excursion);
            let trip = dis == 3 && excursion;
            assert_eq!(s.q == 0, trip);
            for level in [7, 0, 7] {
                s.step(level, 7, true, true, true, 3, false);
            }
            assert_eq!(s.q == 0, trip);
            s.step(0, 7, false, true, true, 3, false);
            s.step(0, 7, true, true, true, 3, true);
            assert!(!s.clean);
            s.step(7, 7, true, true, true, 3, false);
            assert_eq!(s.q, 0);
            s.step(0, 7, false, true, true, 3, false);
            s.step(0, 7, true, true, true, 3, false);
            assert!(s.clean);
            assert_eq!(s.q, 0);
            s.step(7, 7, true, true, true, 3, false);
            assert_eq!(s.q, 7);
            s.step(7, 7, true, false, true, 0, false);
            assert_eq!(s.q, 0);
        }
    }
    println!("8 DIS/activity combinations. Only both DIS high plus excursion trips U89. A new clean POWER_OK edge erases the trip.");
}

// Observed active-low mirror levels, sampled at qualified checkpoints.
// K1 released -> commanded, then K2 commanded, both held, both dropped.
// The last sample is a prerequisite for the next cycle, never for initiating a trip.
const EXPECTED: [u8; 5] = [0, 1, 3, 3, 0];
fn check(samples: [u8; 5], proof: [bool; 5], timely: [bool; 5]) -> Result<(), usize> {
    for i in 0..5 {
        if !proof[i] || !timely[i] || samples[i] != EXPECTED[i] {
            return Err(i);
        }
    }
    Ok(())
}
fn mirrors() {
    let ok = [true; 5];
    let mut accepted = 0;
    for word in 0..1024 {
        let samples = std::array::from_fn(|i| ((word >> (2 * i)) & 3) as u8);
        if check(samples, ok, ok).is_ok() {
            accepted += 1;
            assert_eq!(samples, EXPECTED);
        }
    }
    assert_eq!(accepted, 1);
    for idx in 0..5 {
        let mut missing = ok;
        missing[idx] = false;
        assert_eq!(check(EXPECTED, missing, ok), Err(idx));
        assert_eq!(check(EXPECTED, ok, missing), Err(idx));
    }
    for bit in [1, 2] {
        let short = EXPECTED.map(|s| s & !bit);
        let broken = EXPECTED.map(|s| s | bit);
        assert_eq!(check(broken, ok, ok), Err(0));
        assert_eq!(check(short, ok, ok), Err(if bit == 1 { 1 } else { 2 }));
        let mut weld = EXPECTED;
        weld[4] |= bit;
        assert_eq!(check(weld, ok, ok), Err(4));
    }
    println!("1/1024 mirror histories matched. Four stuck inputs, two final weld reports, five invalid proofs and five missed deadlines rejected.");
    // Welded K2, U80 collector short. Stage 1 already energizes the bridge,
    // before stage 2 can detect that the K2 mirror never went high.
    let hidden = EXPECTED.map(|s| s & !2);
    let no_contacts = [2, 3, 3, 3, 2];
    let first_live = no_contacts.iter().position(|&p| p == 3).unwrap();
    let reject = check(hidden, ok, ok).unwrap_err();
    assert!(first_live < reject);
    assert!(check(EXPECTED, ok, ok).is_ok()); // A perfectly replayed history passes.
    println!("Hidden K2 weld can energize at stage {first_live}, before stuck-low rejection at {reject}. A replayed good sequence passes.");
}
fn main() {
    field_cycle();
    detector();
    mirrors();
}
