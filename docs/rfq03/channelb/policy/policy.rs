// Offline requirements wrapper. The original interlock owns sequencing.
include!("../../pivot/interlock/model.rs");

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Hold {
    Clear,
    NormalStop,
    PanLost,
    Trip,
    Service,
}
use Hold::*;

// Independent events, never inferred from an open command or elapsed loop count.
// A deadline is supplied only when the corresponding proof should have arrived.
#[derive(Clone, Copy, Default)]
struct Events {
    stop: bool,
    pan_absent: bool,
    reset: bool,
    failed_stop: bool,
    // Independent cessation evidence, used only for off-state checks.
    current_off: bool,
    quiet_due: bool,
    opening_due: bool,
    discharge_due: bool,
}

#[derive(Clone, Copy, Debug)]
struct Policy {
    phase: Phase,
    hold: Hold,
    reset_armed: bool,
}

impl Policy {
    fn stopped(hold: Hold) -> Self {
        Self {
            phase: Locked,
            hold,
            reset_armed: false,
        }
    }

    // Retained service faults survive power cycles. No trusted record means
    // service lockout. Even a trusted ordinary reboot requires a new reset.
    fn restore(saved: Option<Hold>) -> Self {
        Self::stopped(match saved {
            None | Some(Service) => Service,
            _ => Trip,
        })
    }

    fn observe(&mut self, s: Sense, e: Events) -> Demand {
        let valid = s.valid && s.observer_power;
        let quiet = e.current_off && s.pins == 0 && s.dis == 3 && s.waveform_ok;
        let open = s.ps2 == Open && s.br1 == Open;
        let discharged = s.bus == Safe && s.bias == [Safe; 3] && s.tank_safe && s.feed_absent;
        if self.hold == Service
            || e.failed_stop
            || (e.quiet_due && !(valid && quiet))
            || (e.opening_due && !(valid && open))
            || (e.discharge_due && !(valid && discharged))
        {
            *self = Self::stopped(Service);
            return STOP;
        }

        let good = valid
            && s.fast_ok
            && s.cut_ok
            && s.watchdog_ok
            && s.waveform_ok
            && s.feed_absent
            && !s.timeout;
        let requested = e.stop || e.pan_absent;
        // During a requested stop the key and PERMIT can drop on that event.
        // Check all other active-state guards before classifying a normal stop.
        let active = !matches!(self.phase, Locked | Released | First(_));
        let check = if requested {
            Sense {
                key: 3,
                permit: matches!(self.phase, Grant(_) | Run),
                ..s
            }
        } else {
            s
        };
        if !good || (active && (self.phase.next(check) == Locked || e.reset)) {
            *self = Self::stopped(Trip);
            return STOP;
        }

        // Use the existing *released* predicate including raw, DIS, key,
        // PERMIT, both contact positions, tank, bus and all three bias rails.
        let off = e.current_off && Locked.next(s) == Released;
        if self.hold == Trip {
            if off && !requested && self.reset_armed && e.reset {
                *self = Self::stopped(Clear);
            } else {
                self.reset_armed = off && !requested && !e.reset;
            }
            return STOP;
        }
        if requested {
            *self = Self::stopped(if e.pan_absent { PanLost } else { NormalStop });
            return STOP;
        }
        if e.reset || (self.hold != Clear && !off) || (!active && !e.current_off) {
            self.phase = Locked;
            return STOP;
        }
        self.hold = Clear;
        self.phase.observe(s)
    }
}

include!("cases.rs");
