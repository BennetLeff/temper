// Preserve the U591 detector, including its ten tolerances per channel.
#[allow(dead_code)]
mod prior {
    include!("../railwindow/window.rs");
    pub fn detector() -> [[f64; 7]; 2] {
        source::check();
        [range(true, 0.001, 100e-9), range(false, 0.001, 100e-9)]
    }
    pub fn edge(uv: bool) -> (f64, f64) {
        let c = channel(uv, if uv { 138 } else { 109 }, 0.001, 100e-9);
        (c.trip, c.ratio)
    }
}

use std::fs;
const UV: f64 = 3.190;
const OV: f64 = 3.410;
const C: f64 = 52.8; // effective minimum in uF
const ESR: f64 = 0.002; // ohm, aggregate requirement
const STEP_LO: f64 = 3.2405;
const STEP_HI: f64 = 3.3596;

fn evidence() {
    let parts = fs::read_to_string("values.tsv").unwrap();
    let nets = fs::read_to_string("pins.tsv").unwrap();
    for (s, n) in [('a', 6), ('b', 7), ('c', 8)] {
        let row = format!("c_out3{s}\tCL21A226MAQNNNE\t22uF +/- 20%");
        assert_eq!(parts.lines().filter(|l| *l == row).count(), 1, "C{n} part");
        assert!(nets.lines().any(|l| l == format!("C{n}.1\tv3v3")));
        assert!(nets.lines().any(|l| l == format!("C{n}.2\tselv_gnd")));
    }
    assert!(parts.lines().any(|l| l == "l_3v3\tSWPA6045S100MT\t"));
    assert!(nets.lines().any(|l| l == "L1.1\tsw_3v3"));
    assert!(nets.lines().any(|l| l == "L1.2\tv3v3"));
}

fn spice(log: &str, label: &str, exact: f64, tol: f64) {
    let lines: Vec<_> = log
        .lines()
        .filter(|line| line.split_whitespace().next() == Some(label))
        .collect();
    assert_eq!(lines.len(), 1);
    let v: f64 = lines[0].split_whitespace().nth(2).unwrap().parse().unwrap();
    assert!(
        (v - exact).abs() < tol,
        "SPICE disagreement {label} {v} vs {exact}"
    );
}

// Best possible symmetric FB error with zero current, ratio error and ripple.
fn limit(name: &str, lo: f64, hi: f64) {
    let gain = (lo + hi) / 1.6;
    let span = 0.8 * (hi - lo) / (hi + lo);
    let score = |s: f64, k: f64| ((0.8 - s) * k - lo).min(hi - (0.8 + s) * k);
    assert!(score(span, gain).abs() < 1e-14);
    assert!(score(span - 1e-9, gain) > 0. && score(span + 1e-9, gain) < 0.);
    assert!(score(0.016, gain) < 0.);
    println!(
        "{name}\t{lo:.7}\t{hi:.7}\t{gain:.8}\t{:.6}\t{:.6}",
        span * 1e3,
        -score(0.016, gain) * 1e3
    );
}

#[derive(Clone, Copy)]
struct Rail {
    l: f64,
    h: f64,
    swing: f64,
    di: f64,
}
fn rail(leak_na: f64, cap: f64, esr: f64, crest: f64) -> Rail {
    let dc = |s: f64| {
        let up = 10000. * (1. + s * 0.0008);
        let dn = 3200. * (1. - s * 0.0008);
        (0.800 + s * 0.012) * (1. + up / dn) + s * leak_na * 1e-9 * up
    };
    let (a, b) = (dc(-1.), dc(1.));
    let di = b * (1. - b / 15.375) / (8. * 0.45);
    let swing = di * (crest / (8. * 0.45 * cap) + esr / 2.);
    Rail {
        l: a - swing,
        h: b + swing,
        swing,
        di,
    }
}

fn crossing(mut a: f64, mut b: f64, pass: impl Fn(f64) -> bool) -> f64 {
    assert!(pass(a) && !pass(b));
    for _ in 0..60 {
        let mid = (a + b) / 2.;
        if pass(mid) {
            a = mid;
        } else {
            b = mid;
        }
    }
    assert!(pass(a) && !pass(b));
    a
}

#[derive(Clone, Copy)]
struct Poles {
    s: f64,
    f: f64,
    z: f64,
}
fn poles(r1: f64, r2: f64, c1: f64, c2: f64, gh: f64) -> Poles {
    let a = (1. / r1 + 1. / r2) / c1;
    let b = 1. / (r2 * c1);
    let c = 1. / (r2 * c2);
    let d = c + gh / c2;
    let gap = ((a - d).powi(2) + 4. * b * c).sqrt();
    let p = Poles {
        s: (a + d - gap) / 2.,
        f: (a + d + gap) / 2.,
        z: gh / c2,
    };
    assert!(p.f > p.s && p.s > p.z && p.z >= 0.);
    p
}
impl Poles {
    // Step residual in the time domain. Times in us, capacitances in uF.
    fn q(self, t: f64) -> f64 {
        let Self { s, f, z } = self;
        ((f - z) * (-s * t).exp() - (s - z) * (-f * t).exp()) / (f - s)
    }
    fn peak(self) -> (f64, f64) {
        let Self { s, f, z } = self;
        let t = (f * (s - z) * (-50. * f).exp_m1() / (s * (f - z) * (-50. * s).exp_m1())).ln()
            / (f - s);
        assert!(t > 0.);
        (t, self.q(t) - self.q(t + 50.))
    }
    fn time(self, span: f64, drive: f64) -> f64 {
        crossing(0., 2000., |t| self.q(t) * span > drive - 0.005)
    }
}

fn main() {
    evidence();
    let [u, o] = prior::detector();
    for r in [u, o] {
        assert!(r[4] > 0.006 && r[5] < 0.012);
    }
    let du = u[0] - UV;
    let dov = (OV - o[1]) / (1. + o[6]);
    assert!(du > 0.005 && dov > 0.005);
    println!("detector\tlow_required_V\thigh_allowed_V\tbest_gain\tmax_FB_mV\twide_deficit_mV");
    limit("fixed", u[1] + 0.030, o[0] - 0.030);
    // Optimistically assume unit OV transfer and free centre placement.
    limit(
        "recenter",
        UV + 0.005 + u[1] - u[0] + 0.030,
        OV - 0.005 - (o[1] - o[0]) - 0.030,
    );

    let log = fs::read_to_string("ripple.log").unwrap();
    let pp = 0.72 / (8. * 0.45 * 26.4);
    // With the initial capacitor voltage set to zero, D=0.2.
    for (key, v) in [
        ("vmean", 0.4 * pp),
        ("vlow", -0.2 * pp),
        ("vhigh", 0.8 * pp),
    ] {
        spice(&log, key, v, 1e-8);
    }
    let gap = |r: Rail| (r.l - u[1]).min(o[0] - r.h) - 0.030;
    let passes = |r: Rail| gap(r) >= 0. && r.l - u[3] > 0.010 && o[2] - r.h > 0.010;
    println!("model\tIFB_nA\tCmin_uF\tESR_mohm\tcrest\tpeak_mV\tlow_V\thigh_V\tUV_margin_mV\tOV_margin_mV\tUV_release_mV\tOV_release_mV\tbeyond_30_mV");
    for (name, i, c, e, k, pass) in [
        ("U591", 150., 26.4, 0., 0.50, true),
        ("U591", 300., 26.4, 0., 0.50, false),
        ("crest", 150., 26.4, 0., 0.60, true),
        ("esr", 150., 26.4, ESR, 0.60, false),
        ("trial", 150., C, ESR, 0.60, true),
        ("trial", 300., C, ESR, 0.60, true),
        ("trial", 350., C, ESR, 0.60, false),
        ("loss", 300., 44., ESR, 0.60, false),
    ] {
        let r = rail(i, c, e, k);
        assert_eq!(passes(r), pass);
        if name == "U591" && i == 150. {
            assert!((gap(r) * 1e3 - 0.8481).abs() < 0.0001);
        }
        println!("{name}\t{i}\t{c}\t{:.1}\t{k:.2}\t{:.6}\t{:.8}\t{:.8}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}",e*1e3,r.swing*1e3,r.l,r.h,(r.l-u[1])*1e3,(o[0]-r.h)*1e3,(r.l-u[3])*1e3,(o[2]-r.h)*1e3,gap(r)*1e3);
    }
    let r = rail(300., C, ESR, 0.60);
    assert!(r.l > STEP_LO && r.h < STEP_HI);
    let fb = crossing(0., 1000., |i| passes(rail(i, C, ESR, 0.60)));
    let esr = crossing(0., 0.010, |e| passes(rail(300., C, e, 0.60)));
    let cmin = 1.
        / crossing(1. / 100., 1. / 10., |x| {
            passes(rail(300., 1. / x, ESR, 0.60))
        });
    println!("IL_pp_A\tmax_IFB_nA\tmax_ESR_mohm\tmin_effective_C_uF");
    println!("{:.7}\t{fb:.5}\t{:.6}\t{cmin:.5}", r.di, esr * 1e3);

    let slow = poles(102., 918., 0.825, 0.0825, 0.);
    let fast = poles(98., 882., 0.675, 0.0675, 1. / 323400.);
    let weight = fast.z / slow.f;
    let (_, p) = Poles { z: 0., ..fast }.peak();
    let pulse = 0.100 * (weight + (1. - weight) * p);
    let pulse_gap = [
        STEP_LO - u[1] - pulse,
        (o[0] - STEP_HI) / (1. + o[6]) - pulse,
    ];
    let times = [slow.time(STEP_HI - UV, du), slow.time(OV - STEP_LO, dov)];
    assert!(times.iter().all(|t| *t < 600.) && pulse_gap.iter().all(|v| *v > 0.002));
    // Corner controls supplement the continuous eigenvalue bounds.
    let mut count = 0;
    for mask in 0..32 {
        let side = |bit: usize, t: f64| {
            if mask & (1usize << bit) == 0 {
                1. - t
            } else {
                1. + t
            }
        };
        for gh in [0., 1. / (330000. * side(4, 0.02))] {
            let x = poles(
                100. * side(0, 0.02),
                900. * side(1, 0.02),
                0.75 * side(2, 0.1),
                0.075 * side(3, 0.1),
                gh,
            );
            assert!(
                x.s >= slow.s - 1e-14
                    && x.s <= fast.s + 1e-14
                    && x.f >= slow.f - 1e-14
                    && x.f <= fast.f + 1e-14
            );
            assert!(x.peak().1 * 0.1 <= pulse && x.z / x.f <= weight);
            assert!(x.time(STEP_HI - UV, du) <= times[0] + 1e-8);
            count += 1;
        }
    }
    assert_eq!(count, 64);
    println!("slow_min_per_us\tfast_min_per_us\tslow_max_per_us\tfast_max_per_us\tweight_upper\tpulse_max_mV");
    println!(
        "{:.9}\t{:.9}\t{:.9}\t{:.9}\t{weight:.9}\t{:.6}",
        slow.s,
        slow.f,
        fast.s,
        fast.f,
        pulse * 1e3
    );
    println!("channel\tbound_us\tremaining_us\tpulse_spare_mV\tstep_example_us\tpulse_end_mV\tpulse_peak_mV\tpeak_after_end_us");
    let log = fs::read_to_string("step.log").unwrap();
    for (j, tag) in ["uv", "ov"].into_iter().enumerate() {
        let uv = j == 0;
        let (trip, k) = prior::edge(uv);
        let (span, drive, g) = if uv {
            (STEP_HI - UV, trip - UV, 1. / 323400.)
        } else {
            (OV - STEP_LO, (OV - trip) / (1. + k), 0.)
        };
        let t = poles(102., 918., 0.825, 0.0825, g).time(span, drive);
        let ladder = poles(98., 882., 0.675, 0.0675, g);
        let end = (1. - ladder.q(50.)) * 0.100;
        let (lag, level) = ladder.peak();
        assert!(t <= times[j] + 1e-8 && level * 0.1 <= pulse && level * 0.1 > end);
        spice(&log, &format!("{tag}time"), t * 1e-6, 2e-8);
        spice(&log, &format!("{tag}peak"), level * 0.1, 1e-6);
        spice(&log, &format!("{tag}end"), end, 1e-6);
        println!(
            "{tag}\t{:.5}\t{:.5}\t{:.6}\t{t:.5}\t{:.6}\t{:.6}\t{lag:.5}",
            times[j],
            1000. - times[j],
            pulse_gap[j] * 1e3,
            end * 1e3,
            level * 100.
        );
    }
    // Explicit bad cases: faster capacitors cause a pulse crossing and slower ones miss the time limit.
    assert!(poles(98., 882., 0.54, 0.054, 1. / 323400.).peak().1 * 0.1 > STEP_LO - u[1]);
    assert!(poles(102., 918., 1.65, 0.165, 1. / 323400.).time(STEP_HI - UV, du) > 1000.);
}
