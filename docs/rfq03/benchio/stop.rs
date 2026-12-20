// Concatenated to the pinned U850 host harness. Reuse its exact Board and Frame.
// This tests logical requests, never mechanical opening times or residual voltage.
fn restart() {
    inhibit_cases();
    let frame = Frame {
        permit: true,
        ..bench(0, 0)
    };
    let hold = HA | HB;
    let fire = FA | FB;
    let mut on = Board::default();
    on.sample(hold | fire, bench(0, 0), true, true);
    on.sample(hold | WINDOW, frame, true, true);
    assert!(on.armed && on.q == 3);

    // WINDOW clears U54 through U58. Neither U73 nor U74 has a WINDOW input.
    let mut window_only = on;
    window_only.sample(hold, frame, true, true);
    assert!(!window_only.armed && window_only.q == 3);

    let mut retained = 0;
    let mut fire_after_restore = 0;
    for frozen in 0..32 {
        let mut b = on;
        // Assume field interruption actually propagated to START_OK.
        b.sample(frozen, frame, true, false);
        assert!(!b.armed && b.q == 0);
        b.sample(frozen, frame, true, true);
        assert!(!b.armed && b.q == 0);
        // A low interval followed by resumption of the same FIRE demand
        // *after* the clear path is released can set Q without WINDOW.
        b.sample(frozen & !fire, frame, true, true);
        b.sample(frozen, frame, true, true);
        let a = u8::from(frozen & (HA | FA) == (HA | FA));
        let c = u8::from(frozen & (HB | FB) == (HB | FB));
        assert_eq!(b.q, a | (c << 1));
        fire_after_restore += usize::from(b.q != 0);

        // Contrast loss of field energy which goes unrecognized by START_OK.
        let mut missed = on;
        missed.sample(frozen & !WINDOW, frame, true, true);
        retained += usize::from(missed.q != 0);

        // Independently retained external inhibition forces every command off.
        // Each bit of 'frozen' is still demanded upstream throughout this case.
        for start_ok in [true, false, true] {
            let mut inhibited = on;
            inhibited.sample(0, frame, true, start_ok);
            assert!(!inhibited.armed && inhibited.q == 0);
        }
    }
    assert_eq!((retained, fire_after_restore), (24, 14));
    println!("Stop test: WINDOW alone cleared arm but left Q=3. Unrecognized field loss with WINDOW low retained at least one Q for {retained}/32 upstream words.");
    println!("Recognized START_OK loss cleared Q for 32/32. After return, a renewed FIRE edge set at least one Q for {fire_after_restore}/32. Independent all-low override cleared Q and arm in all cases.");
}

// Ideal external box, independent of the sequencing CPU. This only constrains
// permission to start sequencing. It cannot positively authorize either pole.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Restart {
    Inhibit,
    Released,
    ResetPressed,
    Ready,
    Cycle,
}

impl Restart {
    fn observe(self, healthy: bool, reset: bool, request: bool, upstream: u8) -> Self {
        use Restart::*;
        if !healthy || (self != Cycle && upstream != 0) {
            return Inhibit;
        }
        match (self, reset, request) {
            (Inhibit, false, false) => Released,
            (Released, true, false) | (ResetPressed, true, false) => ResetPressed,
            (ResetPressed, false, false) | (Ready, false, false) => Ready,
            (Released, false, false) => Released,
            (Ready | Cycle, false, true) => Cycle,
            _ => Inhibit,
        }
    }
}

fn inhibit_cases() {
    use Restart::*;
    let mut count = 0;
    for phase in [Inhibit, Released, ResetPressed, Ready, Cycle] {
        for word in 0..32 {
            for reset in [false, true] {
                for request in [false, true] {
                    let lost = phase.observe(false, reset, request, word);
                    assert_eq!(lost, Inhibit);
                    let mut frozen = lost;
                    for _ in 0..10 {
                        frozen = frozen.observe(true, reset, request, word);
                        assert_ne!(frozen, Cycle);
                    }
                    count += 1;
                }
            }
        }
    }
    // Find every shortest path to 'Cycle' from a trip. Four observations are
    // necessary: released controls, reset, release of reset, fresh request.
    let mut accepted = vec![];
    for sequence in 0_u16..256 {
        let mut phase = Inhibit;
        for i in 0..4 {
            let sample = (sequence >> (2 * i)) & 3;
            phase = phase.observe(true, sample & 1 != 0, sample & 2 != 0, 0);
            if i < 3 {
                assert_ne!(phase, Cycle);
            }
        }
        if phase == Cycle {
            accepted.push(sequence);
        }
    }
    assert_eq!(accepted, vec![0b10_00_01_00]);
    for word in 1..32 {
        for at in 0..4 {
            let mut phase = Inhibit;
            for (i, (r, s)) in [(false, false), (true, false), (false, false), (false, true)]
                .into_iter()
                .enumerate()
            {
                phase = phase.observe(true, r, s, if at == i { word } else { 0 });
            }
            assert_ne!(phase, Cycle);
        }
    }
    println!("Restart inhibit model: {count} loss and frozen-return cases blocked. One of 256 four-step control histories admitted a cycle. All 124 nonzero command injections during recovery blocked it.");
}
