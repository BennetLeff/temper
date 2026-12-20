// Local copper separation screen. Independent of the KiCad DRC engine.
// KiCad exports outer approximations at 1 um. Report misses without applying
// the project's component and bounded escape exemptions.
use std::{collections::BTreeMap, env, fs};
type Pt = (f64, f64);
type Box4 = [f64; 4];
struct Shape<'a> {
    tag: &'a str,
    net: &'a str,
    layer: &'a str,
    p: Vec<Pt>,
    bb: Box4,
}
fn bb(a: Pt, b: Pt) -> Box4 {
    [a.0.min(b.0), a.1.min(b.1), a.0.max(b.0), a.1.max(b.1)]
}
pub(crate) fn close(a: Box4, b: Box4, d: f64) -> bool {
    a[0] <= b[2] + d && a[1] <= b[3] + d && b[0] <= a[2] + d && b[1] <= a[3] + d
}
fn sub(a: Pt, b: Pt) -> Pt {
    (a.0 - b.0, a.1 - b.1)
}
fn cross(a: Pt, b: Pt) -> f64 {
    a.0 * b.1 - a.1 * b.0
}
fn dot(a: Pt, b: Pt) -> f64 {
    a.0 * b.0 + a.1 * b.1
}
fn project(a: Pt, b: Pt, c: Pt) -> f64 {
    let v = sub(b, a);
    let u = sub(c, a);
    let t = (dot(u, v) / dot(v, v).max(1e-20)).clamp(0., 1.);
    let d = sub(u, (v.0 * t, v.1 * t));
    dot(d, d).sqrt()
}
fn pairs(p: &[Pt]) -> impl Iterator<Item = (Pt, Pt)> + '_ {
    p.iter().copied().zip(p.iter().copied().cycle().skip(1))
}
fn inside(p: Pt, poly: &[Pt]) -> bool {
    pairs(poly)
        .filter(|(a, b)| {
            (a.1 > p.1) != (b.1 > p.1) && p.0 < a.0 + (p.1 - a.1) * (b.0 - a.0) / (b.1 - a.1)
        })
        .count()
        % 2
        == 1
}
pub(crate) fn dist(p: &[Pt], q: &[Pt], limit: f64) -> f64 {
    if inside(p[0], q) || inside(q[0], p) {
        return 0.;
    }
    let mut best = limit;
    for (a, b) in pairs(p) {
        let ab = bb(a, b);
        for (c, d) in pairs(q) {
            if !close(ab, bb(c, d), best) {
                continue;
            }
            if close(ab, bb(c, d), 0.)
                && cross(sub(a, b), sub(a, c)) * cross(sub(a, b), sub(a, d)) <= 0.
                && cross(sub(c, d), sub(c, a)) * cross(sub(c, d), sub(c, b)) <= 0.
            {
                return 0.;
            }
            best = best
                .min(project(a, b, c))
                .min(project(a, b, d))
                .min(project(c, d, a))
                .min(project(c, d, b));
        }
    }
    best
}
fn group(n: &str) -> &str {
    match n {
        "l_f" | "l_filt" => "line",
        "ac_n_in" | "n_filt" => "neutral",
        "n_ls" | "v24_raw" | "hv_ret" | "leg_ret" | "ocp_kelvin_n" | "ocp_kelvin_p" | "v15_ls"
        | "ref25" | "hot5" | "vsense_in" | "ocp_node" | "ocp_thresh" | "hot5_ok_hot"
        | "hot5_uv_raw" | "hot5_uv_sense" | "outb" | "bus_fault_hot" | "ocp_ok_hot"
        | "ovp_ok_hot" | "ovp_thresh" | "u_hot5_schmitt-nc" | "u_ldo-nc" | "u_ref-nc" => "return",
        "sw_a" | "coil_feed" | "n_ha" => "a",
        "sw_b" | "n_hb" => "b",
        _ => n,
    }
}
fn rule(a: &str, b: &str) -> f64 {
    if [a, b]
        .iter()
        .any(|n| matches!(*n, "selv_gnd" | "v3v3" | "pe"))
    {
        8.
    } else if [a, b]
        .iter()
        .any(|n| *n == "res_a" || n.starts_with("crbleed"))
    {
        5.
    } else if group(a) == group(b) {
        0.20
    } else {
        3.2
    }
}
fn main() {
    let text = fs::read_to_string(env::args().nth(1).unwrap()).unwrap();
    let mut all = vec![];
    for line in text.lines() {
        let mut c = line.split('\t');
        let (tag, net, layer) = (c.next().unwrap(), c.next().unwrap(), c.next().unwrap());
        let mut bounds: Box4 = [500., 500., -500., -500.];
        let p: Vec<Pt> = c
            .map(|x| {
                let (a, b) = x.split_once(',').unwrap();
                let v = (
                    a.parse::<f64>().unwrap() * 1e-6,
                    b.parse::<f64>().unwrap() * 1e-6,
                );
                bounds = bb(
                    (bounds[0].min(v.0), bounds[1].min(v.1)),
                    (bounds[2].max(v.0), bounds[3].max(v.1)),
                );
                v
            })
            .collect();
        if close(bounds, [108., 0., 229., 50.], 8.) {
            all.push(Shape {
                tag,
                net,
                layer,
                p,
                bb: bounds,
            })
        }
    }
    let mut results = BTreeMap::new();
    for (i, a) in all.iter().enumerate() {
        for b in &all[..i] {
            if a.net == b.net || a.layer != b.layer || !close(a.bb, b.bb, 8.) {
                continue;
            }
            if ![a, b].iter().any(|s| {
                s.tag == "PS2."
                    || (s.tag != "zone"
                        && close(s.bb, [109., 0., 229., 50.], 0.)
                        && matches!(
                            s.net,
                            "l_filt"
                                | "tco_l"
                                | "n_ls"
                                | "v24_raw"
                                | "n_filt"
                                | "crbleed_1"
                                | "crbleed_2"
                                | "crbleed_3"
                                | "res_a"
                                | "sw_b"
                                | "bus_p"
                                | "hv_ret"
                                | "rect_p"
                                | "rect_n"
                        ))
            }) {
                continue;
            }
            let d = dist(&a.p, &b.p, 9.);
            let mut key = [(a.net, a.tag), (b.net, b.tag)];
            key.sort();
            let x = results.entry((a.layer, key)).or_insert(9_f64);
            *x = x.min(d);
        }
    }
    for ((layer, [(n1, t1), (n2, t2)]), gap) in results {
        let floor = rule(n1, n2);
        let status = if n1 == "-" || n2 == "-" {
            "hole"
        } else if gap + 0.003 < floor {
            "review"
        } else {
            "screen"
        };
        if gap < 8.01 {
            println!("{status}\t{layer}\t{n1}\t{t1}\t{n2}\t{t2}\t{gap:.3}\t{floor:.1}");
        }
    }
}
