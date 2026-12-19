// Event order only. The one-shot output is an input. A crossing is an
// explicit event with the digital inputs held. No time units or analog RC.
use super::*;

struct Session {
    guard: State,
    ready: u8,
    latched: bool,
    falls: [u8; 2],
    clock: bool,
    request: bool,
    alive: bool,
    threshold: bool,
    mismatch: bool,
    grant: bool,
    input: Input,
}

impl Session {
    fn new() -> Self {
        Self {
            guard: State::default(),
            ready: 0,
            latched: false,
            falls: [0; 2],
            clock: false,
            request: false,
            alive: true,
            threshold: false,
            mismatch: false,
            grant: false,
            input: IDLE,
        }
    }
    fn event(&mut self, clock: bool, mut i: Input, faults: &[Fault]) -> Seen {
        i.clear_n = i.por && i.clean && self.alive && !self.threshold;
        let reset = !i.clear_n;
        let old_ready = self.ready == 2;
        let previous_enable = self.latched && self.request;
        if reset {
            self.ready = 0;
        } else if !self.clock && clock {
            self.ready = (self.ready + 1).min(2);
        }
        self.latched =
            self.ready == 2 && (self.latched || (old_ready && !self.request && i.permit));
        // Healthy buffers and inverters, no simultaneous release credit.
        // U69 and U55 coincide here. Their different fault responses are
        // outside this event-order test.
        let enabled = self.latched && i.permit;
        for count in &mut self.falls {
            if !enabled {
                *count = 0;
            } else if previous_enable && self.clock && !clock {
                *count = (*count + 1).min(2);
            }
        }
        self.clock = clock;
        self.request = i.permit;
        self.grant = enabled && self.falls == [2, 2];
        i.grant = self.grant;
        self.input = i;
        let seen = step(self.guard, i, faults);
        self.guard = seen.s;
        self.mismatch = self.grant != seen.report;
        seen
    }
    fn crossing(&mut self, f: &[Fault]) -> Seen {
        assert_ne!(self.threshold, self.mismatch);
        self.threshold = self.mismatch;
        self.event(self.clock, self.input, f)
    }
    fn ready(arm: bool) -> Self {
        let mut s = Self::new();
        s.event(
            false,
            Input {
                strobe: arm,
                ..IDLE
            },
            &[],
        );
        for clk in [true, false, true, false] {
            assert!(!s.event(clk, IDLE, &[]).report);
        }
        assert_eq!(s.ready, 2);
        s
    }
    fn request(&mut self, f: &[Fault]) -> Seen {
        assert!(!self.clock);
        for clk in [false, true, false, true] {
            let seen = self.event(clk, LIVE, f);
            assert!(!seen.report && seen.admitted == 0 && !self.grant);
        }
        let seen = self.event(false, LIVE, f);
        assert!(self.grant);
        seen
    }
}
#[test]
fn qualified_start_then_trip_and_held_request() {
    let mut s = Session::ready(true);
    let normal = s.request(&[]);
    assert!(normal.report && normal.admitted == 9 && !s.mismatch);
    let lost = s.event(
        false,
        Input {
            ok_a: false,
            ..LIVE
        },
        &[],
    );
    assert!(s.grant && s.mismatch && !lost.report && lost.admitted == 0);
    assert!(!s.crossing(&[]).report && !s.grant);
    s.crossing(&[]);
    for clk in [true, false, true, false, true, false] {
        let seen = s.event(clk, LIVE, &[]);
        assert!(!seen.report && seen.admitted == 0 && !s.grant);
    }
}
#[test]
fn absent_arm_blocks_report_and_pwm_despite_grant() {
    let mut s = Session::ready(false);
    let seen = s.request(&[]);
    assert!(!seen.report && seen.admitted == 0 && s.mismatch);
    s.crossing(&[]);
    assert!(!s.grant);
}
#[test]
fn sense_returns_before_mismatch_threshold() {
    let mut s = Session::ready(true);
    let delayed = s.request(&[(DisSense(0), true)]);
    assert!(!delayed.report && delayed.admitted == 9 && s.mismatch);
    assert!(s.event(false, LIVE, &[]).report && !s.mismatch);
}
#[test]
fn mismatch_threshold_before_sense_returns() {
    let mut s = Session::ready(true);
    let delayed = s.request(&[(DisSense(0), true)]);
    assert!(!delayed.report && delayed.admitted == 9);
    assert_eq!(s.crossing(&[(DisSense(0), true)]).admitted, 0);
    assert!(!s.crossing(&[]).report && !s.grant);
}
#[test]
fn watchdog_alone_consumes_external_arm() {
    let mut s = Session::ready(true);
    assert!(s.request(&[]).report);
    s.alive = false;
    assert_eq!(s.event(false, LIVE, &[]).admitted, 0);
    s.alive = true;
    for clk in [false, true, false, true, false] {
        s.event(clk, IDLE, &[]);
    }
    // Regression. G3 resumed here without a new ARM edge.
    let r = s.request(&[]);
    assert!(!r.report && r.admitted == 0 && !r.s.a && !r.s.b);
}
#[test]
fn fresh_request_can_reuse_prior_arm() {
    let mut s = Session::ready(true);
    assert!(s.request(&[]).report);
    assert_eq!(s.event(false, IDLE, &[]).admitted, 0);
    assert_eq!(s.request(&[]).admitted, 9);
}
#[test]
fn clean_trip_requires_new_arm() {
    let mut s = Session::ready(true);
    assert!(s.request(&[]).report);
    let lost = s.event(
        false,
        Input {
            clean: false,
            bias_bad: true,
            ..LIVE
        },
        &[],
    );
    assert!(!lost.report && lost.admitted == 0);
    for clk in [false, true, false, true, false] {
        s.event(clk, IDLE, &[]);
    }
    let blocked = s.request(&[]);
    assert!(!blocked.report && blocked.admitted == 0);
}
