// Piecewise analytic diode conduction until both switching nodes can float.
// Independent four-diode ngspice checks include a lumped capacitance per switch.
use std::{
    collections::BTreeSet,
    f64::consts::{PI, SQRT_2},
    fs,
    process::Command,
};
#[derive(Clone, Copy, Debug, Default)]
struct Point {
    l: f64,
    r: f64,
    c: f64,
    cb: f64,
    i: f64,
    v: f64,
    bus: f64,
    vd: f64,
}
#[derive(Default)]
struct Peak {
    t: f64,
    p: Point,
    case: String,
    count: usize,
    last_zero: f64,
}

fn decay(p: Point, threshold: f64) -> (f64, f64, f64) {
    let Point {
        l,
        r,
        c,
        cb,
        i,
        mut v,
        mut bus,
        vd,
    } = p;
    let a = r / (2. * l);
    let ce = c * cb / (c + cb);
    let w = (1. / (l * ce) - a * a).sqrt();
    let mut t = 0.;
    let mut last = 0.;
    let mut sign = if i.abs() < 1e-9 {
        -v.signum()
    } else {
        i.signum()
    };
    let mut j = i.abs();
    for _ in 0..80 {
        // x is the voltage opposing the present current direction.
        let x = sign * v + bus + 2. * vd;
        if j < 1e-9 && x >= 0. {
            return (last, t, bus);
        }
        let b = (a * j + x / l) / w;
        let end = j.atan2(b) / w;
        assert!(end > 0. && end <= PI / w + 1e-14);
        let current = |u: f64| (-a * u).exp() * (j * (w * u).cos() - b * (w * u).sin());
        let crest = (end - ((w / a).atan() / w)).max(0.);
        assert!(current(end).abs() < 1e-8);
        if current(crest) >= threshold {
            let (mut left, mut right) = (crest, end);
            for _ in 0..32 {
                let mid = 0.5 * (left + right);
                if current(mid) > threshold {
                    left = mid;
                } else {
                    right = mid;
                }
            }
            last = t + right;
        }
        let x_end =
            (-a * end).exp() * (x * (w * end).cos() + (j / ce + a * x) / w * (w * end).sin());
        let q = ce * (x_end - x);
        let initial = 0.5 * (l * j * j + c * v * v + cb * bus * bus);
        v += sign * q / c;
        bus += q / cb;
        let final_e = 0.5 * (c * v * v + cb * bus * bus);
        assert!(
            q >= -1e-15 && final_e + 2. * vd * q <= initial + 1e-10,
            "{p:?} {initial} {final_e} {j} {q} {x} {x_end} {sign}"
        );
        if r == 0. {
            assert!((initial - final_e - 2. * vd * q).abs() < 1e-10);
        }
        j = 0.;
        sign = -sign;
        t += end;
    }
    panic!("did not extinguish {p:?}");
}
impl Peak {
    fn add(&mut self, id: &str, p: Point) {
        let (last, zero, _) = decay(p, 2.91);
        self.count += 1;
        self.last_zero = self.last_zero.max(zero);
        if last > self.t {
            self.t = last;
            self.p = p;
            self.case = id.into();
        }
    }
    fn report(&self, label: &str) {
        let p = self.p;
        println!("{label}: {} starts. Latest 2.91 A crossing {:.2} us. Latest ideal conduction end {:.2} us.",self.count,self.t*1e6,self.last_zero*1e6);
        println!("  Last crossing case {}: L {:.3} uH R {:.4} ohm C {:.3} uF Cbus {:.2} uF I0 {:.2} A Vc0 {:.2} V bus {:.2} V Vf {:.1} V.",self.case,p.l*1e6,p.r,p.c*1e6,p.cb*1e6,p.i,p.v,p.bus,p.vd);
    }
}
fn sweep() -> [Peak; 3] {
    let mut nominal = Peak::default();
    let mut stress = Peak::default();
    let mut lifted = Peak::default();
    let mut ids = BTreeSet::new();
    for row in include_str!("pans.tsv").lines() {
        let v: Vec<_> = row.split('\t').collect();
        assert_eq!(v.len(), 7);
        assert!(ids.insert(v[0]));
        let n = |idx: usize| v[idx].parse::<f64>().unwrap();
        let crest = v[0]
            .rsplit_once('-')
            .unwrap()
            .1
            .strip_suffix('v')
            .unwrap()
            .parse::<f64>()
            .unwrap()
            * SQRT_2;
        assert!((35000.0..=60000.0).contains(&n(1)) && n(4) == 0.50 && n(5) < 59.2);
        for k in 0..18 {
            let theta = PI * k as f64 / 8.;
            // 16 quadrature synthetic phases plus two simultaneous extrema.
            let (i, vc) = match k {
                16 => (n(5), n(6)),
                17 => (n(5), -n(6)),
                _ => (n(5) * theta.cos(), n(6) * theta.sin()),
            };
            for bus in [0., 33., 106., crest] {
                let base = Point {
                    l: n(2) * 1e-6,
                    r: n(3),
                    c: 0.5e-6,
                    cb: 18.4e-6,
                    i,
                    v: vc,
                    bus,
                    vd: 0.8,
                };
                if k < 16 {
                    nominal.add(v[0], base);
                }
                for c in [0.45e-6, 0.55e-6] {
                    for cb in [16.56e-6, 20.24e-6] {
                        for vd in [0., 0.8] {
                            stress.add(v[0], Point { c, cb, vd, ..base });
                        }
                    }
                }
            }
        }
    }
    assert_eq!(ids.len(), 135);
    // Removal challenge deliberately uncouples previous current and new coil
    // impedance. This is not a model of magnetic energy transfer on removal.
    for l in [59.85e-6, 66.5e-6, 73.15e-6, 77e-6] {
        for r in [0.05, 0.116, 0.136, 0.25] {
            for c in [0.45e-6, 0.50e-6, 0.55e-6] {
                for cb in [16.56e-6, 18.4e-6, 20.24e-6] {
                    for bus in [0., 33., 106., 170., 198.] {
                        for vd in [0., 0.8] {
                            for i in [0., 5., 28., 45., 59.2] {
                                for v in [-450., -250., 0., 250., 450.] {
                                    lifted.add(
                                        "removal",
                                        Point {
                                            l,
                                            r,
                                            c,
                                            cb,
                                            i,
                                            v,
                                            bus,
                                            vd,
                                        },
                                    );
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    assert_eq!(
        (nominal.count, stress.count, lifted.count),
        (8640, 77760, 36000)
    );
    [nominal, stress, lifted]
}
fn spice(p: Point, cp: f64, step: f64) -> [f64; 6] {
    let mut deck = include_str!("bridge.cir").to_owned();
    for (key, val) in [
        ("L", p.l),
        ("R", p.r),
        ("C", p.c),
        ("CB", p.cb),
        ("I0", p.i),
        ("VC", p.v),
        ("BUS", p.bus),
        ("CP", cp),
        ("STEP", step),
    ] {
        deck = deck.replace(&format!("@{key}@"), &format!("{val:.12e}"));
    }
    assert!(!deck.contains('@'));
    fs::write("off.cir", deck).unwrap();
    let res = Command::new("ngspice")
        .args(["-n", "-b", "off.cir"])
        .output()
        .unwrap();
    let data = String::from_utf8(res.stdout).unwrap();
    let err = String::from_utf8(res.stderr).unwrap();
    assert!(
        res.status.success() && !err.contains("failed") && !err.contains("aborted"),
        "{err} {p:?}"
    );
    [
        "last_low", "last_nom", "final_i", "bus_pk", "peak_i", "res_end",
    ]
    .map(|name| {
        let row = data
            .lines()
            .find(|l| l.split_whitespace().next() == Some(name))
            .unwrap_or_else(|| panic!("{name}, {err} {p:?}"));
        let v: f64 = row.split_whitespace().nth(2).unwrap().parse().unwrap();
        assert!(v.is_finite());
        v
    })
}
fn main() {
    let [nom, stress, lift] = sweep();
    nom.report("Round 6 nominal");
    stress.report("Pan stress");
    lift.report("Lift stress");
    for p in [nom.p, stress.p, lift.p] {
        decay(Point { r: 0., ..p }, 2.91);
    }
    // Alternative shorted differential bridge: dissipative series loop with no
    // bus recovery. Envelope is rigorous only for this constant-R linear loop.
    let l = 73.15e-6;
    let c = 0.55e-6;
    let i = 59.2_f64;
    let v = 0.;
    for r in [0.05, 0.116, 0.25, 1.2135] {
        let a: f64 = r / (2. * l);
        let w = (1. / (l * c) - a * a).sqrt();
        let amplitude = i.hypot((a * i + v / l) / w);
        let limit = (amplitude / 2.91).ln() / a;
        println!(
            "Shorted-loop sensitivity {r:.4} ohm: 2.91 A envelope {:.3} ms.",
            limit * 1e3
        );
    }
    let mut table=String::from("case\tL_uH\tR_ohm\tC_uF\tCb_uF\tI0_A\tVc0_V\tbus0_V\tCp_nF_each\tlow_us\tnom_us\tlate_A\tbus_pk_V\tpeak_A\tVc399_V\n");
    let mut max_time = 0_f64;
    let mut max_dt = 0_f64;
    let mut max_tail = 0_f64;
    let mut runs = 0;
    for (id, p) in [
        ("pan", nom.p),
        ("corners", stress.p),
        ("removal", lift.p),
        (
            "low_bus",
            Point {
                bus: 33.,
                i: 59.2,
                v: -450.,
                ..lift.p
            },
        ),
        (
            "crest",
            Point {
                bus: 198.,
                i: 59.2,
                v: 450.,
                ..lift.p
            },
        ),
        (
            "low_I",
            Point {
                bus: 170.,
                i: 5.,
                v: 0.,
                ..lift.p
            },
        ),
    ] {
        for cp in [1.396e-9, 5.144e-9] {
            let fast = spice(p, cp, 5e-9);
            let coarse = spice(p, cp, 10e-9);
            let [low, nominal, late, bus, pk, end] = fast;
            assert!(low >= nominal && low > 0. && low < 300e-6 && late < 2.91);
            let dt = (low - coarse[0]).abs();
            max_time = max_time.max(low);
            max_dt = max_dt.max(dt);
            max_tail = max_tail.max(late);
            runs += 2;
            table.push_str(&format!("{id}\t{:.3}\t{:.4}\t{:.3}\t{:.2}\t{:.3}\t{:.3}\t{:.2}\t{:.3}\t{:.3}\t{:.3}\t{late:.3}\t{bus:.2}\t{pk:.3}\t{end:.2}\n",p.l*1e6,p.r,p.c*1e6,p.cb*1e6,p.i,p.v,p.bus,cp*1e9,low*1e6,nominal*1e6));
        }
    }
    fs::write("waveforms.tsv", table).unwrap();
    println!("{runs} ngspice runs. Latest 43.65 mV crossing {:.3} us, 5 vs 10 ns step difference up to {:.3} us. Max |I| in 300-400 us {:.3} A.",max_time*1e6,max_dt*1e6,max_tail);
}
