// Units V, A, ohm and microseconds unless labelled.
#[allow(dead_code)]
mod source {
    include!("../railsense/rail.rs");
    pub fn check() {
        identity();
    }
}
const UV: f64 = 3.190;
const OV: f64 = 3.410;
const OLD: (f64, f64, f64) = (22100., 7060., 0.0025);
const NEW: (f64, f64, f64) = (10000., 3200., 0.0004);

fn rail((rt, rb, t): (f64, f64, f64), span: f64, leak: f64) -> (f64, f64, f64) {
    let at = |s: f64| {
        (0.8 + s * span) * (1. + rt * (1. + s * t) / (rb * (1. - s * t)))
            + s * leak * rt * (1. + s * t)
    };
    let hi = at(1.);
    let ripple = hi * (1. - hi / 15.375) / (8e-6 * 450e3) / (8. * 450e3 * 26.4e-6);
    (at(-1.) - ripple / 2., hi + ripple / 2., ripple)
}
fn budget(lo: f64, hi: f64, hys: f64) -> (f64, f64) {
    let reserve = 0.030_f64.max(0.010 + hys);
    ((lo - UV - reserve) / 2., (OV - hi - reserve) / 2.)
}
fn boundary(max: f64, f: impl Fn(f64) -> bool) -> f64 {
    assert!(f(0.) && !f(max));
    let (mut l, mut r) = (0., max);
    for _ in 0..55 {
        let m = (l + r) / 2.;
        if f(m) {
            l = m
        } else {
            r = m
        }
    }
    assert!(f(l * (1. - 1e-6)) && !f(l * (1. + 1e-6)));
    l
}
#[derive(Clone, Copy)]
struct Edge {
    trip: f64,
    release: f64,
    ratio: f64,
}
fn channel(uv: bool, mask: usize, referr: f64, input: f64) -> Edge {
    let sign = |i: usize| if mask & (1usize << i) == 0 { -1. } else { 1. };
    let vr = 4.096 * (1. + referr * sign(0));
    let a = if uv { 2786. } else { 2060. } * (1. + 0.0011 * sign(1));
    let b = 10000. * (1. + 0.0011 * sign(2));
    let rs = 1000. * (1. + 0.02 * sign(3));
    let rh = if uv { 330000. } else { 560000. } * (1. + 0.02 * sign(4));
    let dv = 0.0015 * sign(5);
    let x = rs * input * sign(6);
    let rt = a * b / (a + b);
    let t = vr * b / (a + b) - rt * input * sign(7);
    let drop = 0.050 * sign(8);
    let low = 0.4 * (1. + sign(9));
    if uv {
        let k = rs / rh;
        Edge {
            trip: t + dv + (x + k * drop) / (1. + k),
            release: (1. + k) * (t + dv) + x - k * low,
            ratio: k,
        }
    } else {
        let k = rt / rh;
        Edge {
            trip: t - k * drop + (1. + k) * (x + dv),
            release: (t + k * low) / (1. + k) + x + dv,
            ratio: k,
        }
    }
}
fn range(uv: bool, referr: f64, input: f64) -> [f64; 7] {
    let mut r = [9.0_f64, 0., 9., 0., 9., 0., 0.];
    for i in 0..1024 {
        let Edge {
            trip: t,
            release: s,
            ratio: k,
        } = channel(uv, i, referr, input);
        let h = if uv { s - t } else { t - s };
        for (j, val) in [t, s, h].into_iter().enumerate() {
            r[2 * j] = r[2 * j].min(val);
            r[2 * j + 1] = r[2 * j + 1].max(val);
        }
        r[6] = r[6].max(k);
    }
    r
}
fn main() {
    source::check();
    let u = range(true, 0.001, 100e-9);
    let o = range(false, 0.001, 100e-9);
    println!("channel\ttrip_min_V\ttrip_max_V\trelease_min_V\trelease_max_V\thys_min_mV\thys_max_mV\tk_max");
    for (name, r) in [("UV", u), ("OV", o)] {
        println!(
            "{name}\t{:.7}\t{:.7}\t{:.7}\t{:.7}\t{:.4}\t{:.4}\t{:.7}",
            r[0],
            r[1],
            r[2],
            r[3],
            r[4] * 1e3,
            r[5] * 1e3,
            r[6]
        );
        assert!(r[4] > 0.006 && r[5] < 0.012);
    }
    let du = u[0] - UV;
    let d_o = (OV - o[1]) / (1. + o[6]);
    assert!(du > 0.005 && d_o > 0.005);
    let fits = |(lo, hi, _): (f64, f64, f64)| {
        lo - u[1] >= 0.030 && o[0] - hi >= 0.030 && lo - u[3] > 0.010 && o[2] - hi > 0.010
    };
    println!("rail\tFB_span_mV\tIFB_nA\tripple_pp_mV\tlo_V\thi_V\tideal_UV_half_mV\tideal_OV_half_mV\tUV_spare_mV\tOV_spare_mV\tUV_recovery_mV\tOV_recovery_mV");
    let aged = (NEW.0, NEW.1, 0.0008);
    for (name, p, v, i, pass) in [
        ("owner", OLD, 12., 0., false),
        ("old", OLD, 12., 150., false),
        ("old", OLD, 12., 300., false),
        ("old", OLD, 16., 150., false),
        ("trial", NEW, 12., 150., true),
        ("trial", NEW, 12., 300., true),
        ("aged", aged, 12., 150., true),
        ("aged", aged, 12., 300., false),
        ("trial", NEW, 16., 150., false),
    ] {
        let b = rail(p, v * 1e-3, i * 1e-9);
        let (l, h, r) = b;
        let (a, z) = budget(l, h, 0.012);
        if name == "owner" {
            assert!((l - 3.238540).abs() < 0.000001 && (h - 3.370396).abs() < 0.000001)
        }
        if name == "old" && v == 16. {
            assert!(z < 0.)
        }
        println!(
            "{name}\t{v}\t{i}\t{:.5}\t{l:.7}\t{h:.7}\t{:.4}\t{:.4}\t{:.4}\t{:.4}\t{:.4}\t{:.4}",
            r * 1e3,
            a * 1e3,
            z * 1e3,
            (l - u[1]) * 1e3,
            (o[0] - h) * 1e3,
            (l - u[3]) * 1e3,
            (o[2] - h) * 1e3
        );
        assert_eq!(fits(b), pass, "{name} {v} {i}");
    }
    let (l, h, _) = rail(OLD, 0.012, 150e-9);
    let b = budget(l, h, 0.012);
    println!("required_change\tUV_mV\tOV_mV");
    println!(
        "old_unrestricted_center_same_width\t{:.5}\t{:.5}",
        ((u[1] - u[0]) - 2. * b.0).max(0.) * 1e3,
        ((o[1] - o[0]) - 2. * b.1).max(0.) * 1e3
    );
    println!(
        "old_fixed_center_rail_shift\t{:.5}\t{:.5}",
        (u[1] + 0.03 - l).max(0.) * 1e3,
        (h + 0.03 - o[0]).max(0.) * 1e3
    );
    let f = |p| boundary(0.03, |v| fits(rail(p, v, 150e-9)));
    let leak = boundary(2e-6, |i| fits(rail(NEW, 0.012, i)));
    let rt = boundary(0.004, |t| fits(rail((NEW.0, NEW.1, t), 0.012, 150e-9)));
    println!("old_max_FB_span_mV\ttrial_max_FB_span_mV\ttrial_max_IFB_nA\ttrial_max_R_tol_ppm");
    println!(
        "{:.5}\t{:.5}\t{:.4}\t{:.4}",
        1e3 * f(OLD),
        1e3 * f(NEW),
        1e9 * leak,
        1e6 * rt
    );
    let (l, h, _) = rail(aged, 0.012, 150e-9);
    // The separate bounds are sensitivity tests. Do not stack them.
    let outer = |err: f64, current: f64| {
        let a = range(true, err, current);
        let b = range(false, err, current);
        l - a[1] >= 0.030
            && b[0] - h >= 0.030
            && l - a[3] > 0.010
            && b[2] - h > 0.010
            && a[0] - UV > 0.005
            && (OV - b[1]) / (1. + b[6]) > 0.005
    };
    let vmax = boundary(0.005, |e| outer(e, 100e-9));
    let imax = boundary(2e-6, |i| outer(0.001, i));
    let ref_ppm = 200. + 1.5 * 165. + 14. * 3. + 30.;
    let ref_ma = 4100.096 / (12060. * 0.9989) + 4100.096 / (12786. * 0.9989) + 3.5 / 548.8 + 0.0002;
    assert!(ref_ppm < 1000. && ref_ma < 1.);
    println!("ref_budget_used_ppm\tref_load_bound_mA\taged_max_ref_ppm\taged_max_pin_nA");
    println!(
        "{ref_ppm:.2}\t{ref_ma:.6}\t{:.4}\t{:.4}",
        vmax * 1e6,
        imax * 1e9
    );
    let tau_lo = 980. * 0.1485 / (1. + u[6]);
    let tau_hi = 1020. * 0.1815;
    let t = |d: f64, span: f64| tau_hi * (span / d).ln();
    let dip = 0.1 * (1. - (-50_f64 / tau_lo).exp());
    let tu = t(du - 0.005, h - UV);
    let to = t(d_o - 0.005, OV - l);
    println!("timing_rail\tlo_V\thi_V");
    println!("aged\t{l:.7}\t{h:.7}");
    println!("UV_overdrive_mV\tOV_overdrive_mV\tUV_to_5mV_us\tOV_to_5mV_us\tUV_pulse_spare_mV\tOV_pulse_spare_mV");
    println!(
        "{:.5}\t{:.5}\t{tu:.4}\t{to:.4}\t{:.5}\t{:.5}",
        1e3 * du,
        1e3 * d_o,
        1e3 * (l - u[1] - dip),
        1e3 * (o[0] - h - dip)
    );
    assert!(tu < 1000. && to < 1000. && l - u[1] > dip && o[0] - h > dip);
    assert!(tu * 1. / 0.1815 > 1000. && 0.1 * (1. - (-50_f64 / 80.).exp()) > l - u[1]);
    assert!(range(true, 0.004, 100e-9)[0] < UV && range(false, 0.001, 3e-6)[1] > OV);
    let aged_leak = boundary(2e-6, |i| fits(rail(aged, 0.012, i)));
    let cmin = -50. * (1. + u[6]) / (980. * (1. - (l - u[1]).min(o[0] - h) / 0.1).ln());
    let cmax = 0.1815 * 1000. / tu.max(to);
    assert!(cmin < 0.1485 && cmax > 0.1815);
    println!("aged_max_IFB_nA\tmin_pulse_C_nF\tmax_5mV_1ms_C_nF");
    println!(
        "{:.4}\t{:.4}\t{:.4}",
        aged_leak * 1e9,
        1e3 * cmin,
        1e3 * cmax
    );
    let a = channel(true, 138, 0.001, 100e-9);
    let b = channel(false, 109, 0.001, 100e-9);
    assert!((a.trip - u[0]).abs() < 1e-9 && (b.trip - o[1]).abs() < 1e-9);
    let step = std::fs::read_to_string("step.log").unwrap();
    for (label, exact, limit) in [
        ("uvtime", tu / (1. + a.ratio), tu),
        (
            "ovtime",
            t((OV - b.trip) / (1. + b.ratio) - 0.005, OV - l),
            to,
        ),
    ] {
        let row = step.lines().find(|s| s.starts_with(label)).unwrap();
        let measured = row
            .split_whitespace()
            .nth(2)
            .unwrap()
            .parse::<f64>()
            .unwrap()
            * 1e6;
        assert!(
            (measured - exact).abs() < 0.02 && measured <= limit + 0.02,
            "step disagreement {label} {exact} {measured}"
        );
        println!("{label}_spice_us\t{measured:.4}");
    }
    let log = std::fs::read_to_string("spice.log").unwrap();
    for (tag, uv) in [("uv", true), ("ov", false)] {
        let e = channel(uv, 1023, 0.001, 100e-9);
        for (state, val) in [("trip", e.trip), ("rel", e.release)] {
            let label = format!("{tag}{state}");
            let line = log.lines().find(|l| l.starts_with(&label)).unwrap();
            let seen: f64 = line.split_whitespace().nth(2).unwrap().parse().unwrap();
            assert!(
                (seen - val).abs() < 5.1e-6,
                "SPICE disagreement {label} {val} {seen}"
            );
            println!("{label}_spice_V\t{seen:.6}");
        }
    }
}
