// Evaluate the XML-exported circuit by MPN and pin number. All storage is
// clocked together after clear and combinational settling. No timing model.
use super::*;
use std::{collections::BTreeMap, fs};

#[derive(Clone, Copy)]
enum Kind {
    Buffer,
    And2,
    And3,
    Nor3,
    Or2,
    Dff,
    Boundary,
}
#[derive(Clone, Copy)]
struct Part {
    pin: [usize; 9],
    kind: Kind,
}
const NETS: usize = if cfg!(j4i) {
    389
} else if cfg!(j4h) {
    357
} else {
    273
};
pub struct Circuit {
    parts: [Part; 185],
    ok: [usize; 2],
    arm: usize,
    j4: [usize; 5],
}

impl Circuit {
    pub fn load() -> Self {
        let mut nets = BTreeMap::new();
        let mut pins = BTreeMap::new();
        for row in fs::read_to_string("xml-pins.tsv").unwrap().lines() {
            let (pin, net) = row.split_once('\t').unwrap();
            let n = nets.len();
            let index = *nets.entry(net.to_owned()).or_insert(n);
            assert!(pins.insert(pin.to_string(), index).is_none());
        }
        assert_eq!(nets.len(), NETS);
        let mut parts = [Part {
            pin: [usize::MAX; 9],
            kind: Kind::Boundary,
        }; 185];
        for line in fs::read_to_string("xml-parts.tsv").unwrap().lines() {
            let mut fields = line.split('\t');
            let r = fields.next().unwrap();
            let Some(id) = r.strip_prefix('U') else {
                continue;
            };
            let id: usize = id.parse().unwrap();
            if !(cfg!(j4h) && matches!(id, 59 | 68 | 164))
                && !(cfg!(j4i) && matches!(id, 171..=173))
                && !matches!(id, 1 | 2 | 22 | 23 | 51 | 56 | 57 | 58 | 65 | 74..=99)
            {
                continue;
            }
            for p in 1..=8 {
                if let Some(&net) = pins.get(&format!("{r}.{p}")) {
                    parts[id].pin[p] = net;
                }
            }
            if matches!(id, 1 | 2 | 51 | 57 | 58 | 65) {
                continue;
            }
            parts[id].kind = match fields.next().unwrap() {
                "SN74LVC1G17DBVR" => Kind::Buffer,
                "SN74LVC1G08DBVR" => Kind::And2,
                "SN74LVC1G11DBVR" => Kind::And3,
                "SN74LVC1G27DBVR" => Kind::Nor3,
                "SN74LVC1G32DBVR" => Kind::Or2,
                "SN74LVC1G74DCTR" => Kind::Dff,
                other => panic!("unexpected {r} {other}"),
            };
        }
        Self {
            parts,
            ok: [pins["U74.2"], pins["U75.2"]],
            arm: pins["U76.2"],
            j4: std::array::from_fn(|k| pins[&format!("J4.{}", k + 5)]),
        }
    }

    pub fn simulate(&self, previous: State, i: Input, f: &[Fault]) -> Seen {
        // None detects incorrect evaluation order or an unmodelled input.
        let mut w = [None; NETS];
        let pin = |u: usize, p: usize| self.parts[u].pin[p];
        w[self.ok[0]] = Some(force(f, OkA, i.ok_a));
        w[self.ok[1]] = Some(force(f, OkB, i.ok_b));
        w[self.arm] = Some(i.strobe);
        w[self.j4[4]] = Some(i.permit);
        for k in 0..4 {
            w[self.j4[k]] = Some(force(f, RawPwm(k), i.pwm & (1 << k) != 0));
        }
        w[pin(58, 4)] = Some(force(f, ClearN, i.clear_n));
        w[pin(57, 2)] = Some(force(f, Por, i.por));
        w[pin(51, 4)] = Some(force(f, Clean, i.clean));
        let grant = force(f, Grant, i.grant);
        w[pin(65, 4)] = Some(grant);
        // Idealize the two existing MOSFET inverters, as in the fault model.
        for u in [22, 23] {
            w[pin(u, 1)] = Some(!grant);
        }
        w[pin(22, 2)] = Some(force(f, Bias, i.bias_bad));
        let gate = |w: &mut [Option<bool>; NETS], u: usize, site: Node| {
            let input = |p| w[pin(u, p)].unwrap();
            let v = match self.parts[u].kind {
                Kind::Buffer => input(2),
                Kind::And2 => input(1) & input(2),
                Kind::Or2 => input(1) | input(2),
                Kind::And3 => input(1) & input(3) & input(6),
                Kind::Nor3 => !(input(1) | input(3) | input(6)),
                _ => panic!("U{u} is not a gate"),
            };
            w[pin(u, 4)] = Some(force(f, site, v));
        };
        for (u, site) in [
            (22, RawDis(0)),
            (23, RawDis(1)),
            (74, Buffer(0)),
            (75, Buffer(1)),
            (94, Buffer(2)),
            (95, Buffer(3)),
            (76, Arm),
            (96, Health(0)),
            (97, Health(1)),
            (77, ClearA),
            (78, ClearB),
            (92, RequestSense),
        ] {
            gate(&mut w, u, site);
        }
        #[cfg(j4i)]
        {
            // U167, U168, U101, U106 and U170 boundary observations.
            for (k, (u, p, v)) in [
                (172, 1, i.ok_a),
                (172, 3, i.ok_b),
                (171, 1, i.por),
                (171, 3, i.clean),
                (171, 6, i.clear_n),
            ]
            .into_iter()
            .enumerate()
            {
                w[pin(u, p)] = Some(force(f, Witness(k), v));
            }
            for u in 171..=173 {
                gate(&mut w, u, Witness(u - 166));
            }
        }
        let mut q = [previous.a, previous.b];
        let mut clk = [false; 2];
        // First settle the DIS paths to sample idle, then evaluate them again after the edge.
        for after_edge in [false, true] {
            for (k, u) in [79, 80].into_iter().enumerate() {
                assert!(matches!(self.parts[u].kind, Kind::Dff));
                clk[k] = force(f, [ClockA, ClockB][k], w[pin(u, 1)].unwrap());
                if after_edge && clk[k] && ![previous.ca, previous.cb][k] {
                    q[k] = force(f, [DataA, DataB][k], w[pin(u, 2)].unwrap());
                }
                q[k] = force(f, [QA, QB][k], q[k] && w[pin(u, 6)].unwrap());
                w[pin(u, 5)] = Some(q[k]);
                w[pin(u, 3)] = Some(if k == 0 {
                    force(f, NotQA, !q[k])
                } else {
                    !q[k]
                });
            }
            for k in 0..2 {
                gate(&mut w, 81 + k, DisOr(k));
                let d = pin(k + 1, 5);
                w[d] = Some(force(f, DisPin(k), w[d].unwrap()));
                gate(&mut w, 90 + k, DisSense(k));
            }
            for (u, site) in [(87, Idle1), (88, Idle2), (89, Idle3), (93, Ready)] {
                gate(&mut w, u, site);
            }
        }
        if cfg!(j4h) {
            gate(&mut w, 59, CmdA);
            gate(&mut w, 68, CmdB);
            gate(&mut w, 164, PassGate);
        }
        let mut dis = 0;
        let mut pwm = 0;
        let mut admitted = 0;
        for k in 0..4 {
            gate(&mut w, 83 + k, PwmAnd(k));
            let driver = 1 + k / 2;
            let inhibited = w[pin(driver, 5)].unwrap();
            let level = force(f, PwmPin(k), w[pin(driver, 1 + k % 2)].unwrap());
            if inhibited {
                dis |= 1 << (k / 2);
            }
            if level {
                pwm |= 1 << k;
                if !inhibited {
                    admitted |= 1 << k;
                }
            }
        }
        gate(&mut w, 98, DisOk);
        gate(&mut w, 99, FeedbackEn);
        gate(&mut w, 56, Report);
        Seen {
            report: w[pin(56, 4)].unwrap(),
            s: State {
                a: q[0],
                b: q[1],
                ca: clk[0],
                cb: clk[1],
            },
            dis,
            pwm,
            admitted,
        }
    }
}
