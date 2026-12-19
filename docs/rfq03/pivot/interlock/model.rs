// Ideal discrete event contract. Every observed change is an event, including trips.
// No pin writes, timing model, or inference of contact position from coil demand.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Contact {
    Open,
    Moving,
    Closed,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Energy {
    Safe,
    Rising,
    Normal,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
enum Phase {
    Locked,
    Released,
    First(u8),
    ClosePs2,
    BiasRise,
    CloseBr1,
    BusRise,
    Ready,
    Grant(u8),
    Run,
}
use Contact::*;
use Energy::*;
use Phase::*;

#[derive(Clone, Copy)]
struct Sense {
    observer_power: bool,
    valid: bool,
    fast_ok: bool,
    cut_ok: bool,
    watchdog_ok: bool,
    timeout: bool,
    feed_absent: bool,
    tank_safe: bool,
    waveform_ok: bool,
    ps2: Contact,
    br1: Contact,
    bias: [Energy; 3],
    bus: Energy,
    key: u8,
    permit: bool,
    raw: u8,
    pins: u8,
    dis: u8,
}

#[derive(Debug, Eq, PartialEq)]
struct Demand {
    ps2: bool,
    br1: bool,
    window: bool,
    dis: bool,
    pwm: bool,
}

impl Phase {
    fn next(self, s: Sense) -> Self {
        if !(s.observer_power
            && s.valid
            && s.fast_ok
            && s.cut_ok
            && s.watchdog_ok
            && !s.timeout
            && s.feed_absent
            && s.waveform_ok)
        {
            return Locked;
        }

        // The separate waveform monitor takes over from quiet proof in Run.
        if self != Run && (!s.tank_safe || s.raw != 0 || s.pins != 0) {
            return Locked;
        }
        if !matches!(self, Grant(_) | Run) && s.dis != 3 {
            return Locked;
        }
        if !matches!(self, Ready | Grant(_) | Run) && s.permit {
            return Locked;
        }
        if !matches!(self, Locked | Released | First(_)) && s.key != 3 {
            return Locked;
        }

        let bus_off = s.br1 == Open && s.bus == Safe;
        let bias_on = s.ps2 == Closed && s.bias == [Normal; 3];
        let powered = bias_on && s.br1 == Closed && s.bus == Normal;
        match self {
            Locked | Released | First(_) if bus_off && s.ps2 == Open && s.bias == [Safe; 3] => {
                match (self, s.key) {
                    (Locked | Released, 0) => Released,
                    (Released, pole @ (1 | 2)) => First(pole),
                    (First(pole), key) if pole == key => self,
                    (Released | First(_), 3) => ClosePs2,
                    _ => Locked,
                }
            }
            ClosePs2 if bus_off && s.ps2 != Closed && s.bias == [Safe; 3] => self,
            ClosePs2 | BiasRise if bus_off && s.ps2 == Closed => {
                if bias_on {
                    CloseBr1
                } else {
                    BiasRise
                }
            }
            CloseBr1 if bias_on && s.br1 != Closed && s.bus == Safe => self,
            CloseBr1 | BusRise if bias_on && s.br1 == Closed => {
                if powered {
                    Ready
                } else {
                    BusRise
                }
            }
            Ready if powered => {
                if s.permit {
                    Grant(3)
                } else {
                    Ready
                }
            }
            Grant(last) if powered && s.permit && (s.dis & !last) == 0 => {
                if s.dis == 0 {
                    Run
                } else {
                    Grant(s.dis)
                }
            }
            Run if powered && s.permit && s.dis == 0 => Run,
            _ => Locked,
        }
    }

    // A trip overrides every demand on the event itself. Even a brief observed
    // loss consumes the attempt. There is no retained enable or polling interval.
    fn observe(&mut self, s: Sense) -> Demand {
        *self = self.next(s);
        Demand {
            ps2: matches!(
                self,
                ClosePs2 | BiasRise | CloseBr1 | BusRise | Ready | Grant(_) | Run
            ),
            br1: matches!(self, CloseBr1 | BusRise | Ready | Grant(_) | Run),
            window: matches!(self, Ready | Grant(_) | Run),
            dis: !matches!(self, Grant(_) | Run),
            pwm: *self == Run,
        }
    }
}

const OFF: Sense = Sense {
    observer_power: true,
    valid: true,
    fast_ok: true,
    cut_ok: true,
    watchdog_ok: true,
    timeout: false,
    feed_absent: true,
    tank_safe: true,
    waveform_ok: true,
    ps2: Open,
    br1: Open,
    bias: [Safe; 3],
    bus: Safe,
    key: 0,
    permit: false,
    raw: 0,
    pins: 0,
    dis: 3,
};
const STOP: Demand = Demand {
    ps2: false,
    br1: false,
    window: false,
    dis: true,
    pwm: false,
};
