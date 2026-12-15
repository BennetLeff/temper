//! Historical F2 series-loop sensitivity only. SI units throughout.
//! Exact sinusoidal RL response within each of two constant-offset intervals.
//! Stop at the first current zero after the specified pre-arc integral.
use std::f64::consts::{PI, TAU};

const PEAK: f64 = 139.7 * std::f64::consts::SQRT_2;
const W: f64 = TAU * 60.0;

#[derive(Clone, Copy, Debug)]
pub struct Case {
    pub r: f64,
    pub l: f64,
    pub phase: f64,
    pub melt: f64,
    pub arc: f64,
}

// i(t) = a sin(wt + b) + c + d exp(-kt), with t local to this interval.
struct Wave {
    a: f64,
    b: f64,
    c: f64,
    d: f64,
    k: f64,
}
impl Wave {
    fn new(x: Case, phase: f64, drop: f64, initial: f64) -> Self {
        let a = PEAK / x.r.hypot(W * x.l);
        let b = phase - (W * x.l).atan2(x.r);
        let c = -drop / x.r;
        Self {
            a,
            b,
            c,
            d: initial - a * b.sin() - c,
            k: x.r / x.l,
        }
    }
    fn current(&self, t: f64) -> f64 {
        self.a * (W * t + self.b).sin() + self.c + self.d * (-self.k * t).exp()
    }
    fn action(&self, t: f64) -> f64 {
        let Self { a, b, c, d, k } = *self;
        let end = W * t + b;
        let e = (-k * t).exp();
        let sine_sq = t / 2. - ((2. * end).sin() - (2. * b).sin()) / (4. * W);
        let sine = (b.cos() - end.cos()) / W;
        let sine_exp =
            (k * b.sin() + W * b.cos() - e * (k * end.sin() + W * end.cos())) / (k * k + W * W);
        a * a * sine_sq
            + c * c * t
            + d * d * (1. - e * e) / (2. * k)
            + 2. * (a * c * sine + a * d * sine_exp + c * d * (1. - e) / k)
    }
}
fn first(mut hi: f64, reached: impl Fn(f64) -> bool) -> f64 {
    assert!(reached(hi));
    let mut lo = 0.;
    for _ in 0..46 {
        let mid = (lo + hi) * 0.5;
        if reached(mid) {
            hi = mid;
        } else {
            lo = mid;
        }
    }
    hi
}
impl Case {
    pub fn solve(self) -> f64 {
        let pre = Wave::new(self, self.phase, 0., 0.);
        let tm = first(1. / 60., |t| pre.action(t) >= self.melt);
        let i = pre.current(tm);
        // Orient the second interval in the direction at melt. In late
        // starts the first current zero can precede melting.
        if i.abs() < 1e-8 {
            return self.melt;
        }
        let phase = (self.phase + W * tm + if i < 0. { PI } else { 0. }).rem_euclid(TAU);
        let post = Wave::new(self, phase, self.arc, i.abs());
        // d(i*exp(kt))/dt has the sign of v_source - v_arc. Split at
        // those sign changes so a later positive lobe cannot skip a zero.
        let mut ends = Vec::with_capacity(5);
        if self.arc < PEAK {
            let a = (self.arc / PEAK).asin();
            for angle in [a, PI - a, TAU + a, TAU + PI - a] {
                if angle > phase && angle < phase + TAU {
                    ends.push((angle - phase) / W);
                }
            }
        }
        ends.push(TAU / W);
        let hi = ends
            .into_iter()
            .find(|&t| post.current(t) <= 0.)
            .expect("no zero");
        let dt = first(hi, |t| post.current(t) <= 0.);
        let extra = post.action(dt);
        assert!(extra.is_finite() && extra >= -1e-7);
        self.melt + extra.max(0.)
    }
}

#[cfg(test)]
mod numerical {
    use super::*;
    // Solve the differential equations directly by fourth-order Runge-Kutta
    // with sub-step localization of each event. No trigonometric integral.
    fn independent(x: Case) -> f64 {
        let (mut t, mut i, mut j) = (0., 0., 0.);
        for pre in [true, false] {
            let dir = if i < 0. { -1. } else { 1. };
            let drop = if pre { 0. } else { dir * x.arc };
            let slope = |t: f64, i: f64| (PEAK * (x.phase + W * t).sin() - x.r * i - drop) / x.l;
            loop {
                assert!(t < 0.05);
                let step = |h: f64| {
                    let a = slope(t, i);
                    let y = i + h * a / 2.;
                    let b = slope(t + h / 2., y);
                    let z = i + h * b / 2.;
                    let c = slope(t + h / 2., z);
                    let u = i + h * c;
                    let d = slope(t + h, u);
                    (
                        i + h * (a + 2. * b + 2. * c + d) / 6.,
                        j + h * (i * i + 2. * y * y + 2. * z * z + u * u) / 6.,
                    )
                };
                let done = |(v, s): (f64, f64)| if pre { s >= x.melt } else { dir * v <= 0. };
                let h = 0.1e-6;
                let next = step(h);
                if done(next) {
                    let dt = first(h, |s| done(step(s)));
                    (i, j) = step(dt);
                    t += dt;
                    break;
                }
                (i, j) = next;
                t += h;
            }
        }
        j
    }
    #[test]
    fn independent_integrator_and_polarity() {
        let mut count = 0;
        for (r, melt) in [(0.1425, 39.), (0.15 + 0.175 / 3.15, 39.), (0.17825, 43.255)] {
            for l in [2e-6, 10e-6] {
                for angle in [0., 63., 90., 130., 159., 179.] {
                    for arc in [0., 150., 175., 200., 300.] {
                        let x = Case {
                            r,
                            l,
                            phase: angle * PI / 180.,
                            melt,
                            arc,
                        };
                        let actual = x.solve();
                        let oracle = independent(x);
                        assert!(
                            (actual - oracle).abs() < 1e-4,
                            "{x:?}: {actual} vs {oracle}"
                        );
                        assert!(
                            (actual
                                - Case {
                                    phase: x.phase + PI,
                                    ..x
                                }
                                .solve())
                            .abs()
                                < 1e-6
                        );
                        count += 1;
                    }
                }
            }
        }
        assert_eq!(count, 180);
    }
}
