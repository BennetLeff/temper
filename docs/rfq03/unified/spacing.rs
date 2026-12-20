// Compare saved copper polygons in all four layers. The inherited DRC has
// other, more specific rules and also checks features omitted here.
#[allow(dead_code)]
#[path = "../recovery/copper.rs"]
mod copper;
use std::{collections::BTreeMap, fs};
struct Shape<'a> {
    item: &'a str,
    net: &'a str,
    layer: &'a str,
    domain: &'a str,
    p: Vec<(f64, f64)>,
    bounds: [f64; 4],
}
fn main() {
    let tags = fs::read_to_string("domains").unwrap();
    let domains: BTreeMap<_, _> = tags.lines().map(|l| l.split_once(' ').unwrap()).collect();
    let text = fs::read_to_string("polys").unwrap();
    let mut all = vec![];
    for line in text.lines() {
        let mut row = line.split_whitespace();
        let (item, net, layer) = (
            row.next().unwrap(),
            row.next().unwrap(),
            row.next().unwrap(),
        );
        if net == "-" && item != "PS2." {
            continue;
        }
        let domain = if net == "-" { "hole" } else { domains[net] };
        let mut bb = [500f64, 500., -1., -1.];
        let p: Vec<_> = row
            .map(|s| {
                let (x, y) = s.split_once(',').unwrap();
                let (x, y) = (
                    x.parse::<f64>().unwrap() / 1e6,
                    y.parse::<f64>().unwrap() / 1e6,
                );
                bb[0] = bb[0].min(x);
                bb[1] = bb[1].min(y);
                bb[2] = bb[2].max(x);
                bb[3] = bb[3].max(y);
                (x, y)
            })
            .collect();
        all.push(Shape {
            item,
            net,
            layer,
            domain,
            p,
            bounds: bb,
        });
    }
    let mut worst = BTreeMap::new();
    let mut flags = 0;
    for (i, a) in all.iter().enumerate() {
        for b in &all[..i] {
            if a.layer != b.layer || a.net == b.net || !copper::close(a.bounds, b.bounds, 8.1) {
                continue;
            }
            let mut pair = [a.domain, b.domain];
            pair.sort();
            let high = |n: &str| {
                matches!(
                    n,
                    "obs_div_a" | "obs_div_b" | "obs_div_c" | "obs_in" | "obs_hvin" | "obs_hldo"
                )
            };
            let (class, floor) = match pair {
                _ if pair.contains(&"hole") => ("PS2 reservation", 3.25),
                ["hot", "hot"]
                    if high(a.net) != high(b.net) && ![a.net, b.net].contains(&"hv_ret") =>
                {
                    ("observer/HOT", 3.2)
                }
                ["hot", "hot"]
                    if [a.net, b.net].contains(&"bus_p") && [a.net, b.net].contains(&"hv_ret") =>
                {
                    ("bus/return", 3.2)
                }
                ["field", "logic"] => ("field/logic", 4.),
                ["field", "hot"] | ["hot", "logic"] | ["hot", "pe"] => ("hot/isolated", 8.),
                ["hot", "hot"] if [a.net, b.net].contains(&"bridge_feed") => ("bridge break", 3.2),
                ["hot", "hot"]
                    if [a.net, b.net].contains(&"bus_p")
                        && [a.net, b.net]
                            .iter()
                            .any(|n| matches!(*n, "l_filt" | "n_filt")) =>
                {
                    ("bus/AC", 3.2)
                }
                _ => ("other", 0.2),
            };
            let check = floor + if class == "other" { 0.01 } else { 0.75 };
            if !copper::close(a.bounds, b.bounds, check) {
                continue;
            }
            if a.item == "zone" && b.item == "zone" && class == "other" {
                continue;
            }
            let (p, q) = if a.p.len() > b.p.len() {
                (&a.p, &b.p)
            } else {
                (&b.p, &a.p)
            };
            let d = copper::dist(p, q, check);
            if d < check {
                let v = worst.entry(class).or_insert((9., a.net, b.net));
                if d < v.0 {
                    *v = (d, a.net, b.net)
                }
            }
            if d + 0.003 < floor {
                if flags < 45 {
                    println!(
                        "review {} {} {} {} {} {d:.4} {floor}",
                        a.layer, a.net, a.item, b.net, b.item
                    )
                }
                flags += 1;
            }
        }
    }
    for (k, (d, a, b)) in worst {
        println!("{k} minimum in screen {d:.4} mm on {a} and {b}")
    }
    println!("{} polygons, {flags} flagged pairs.", all.len());
}
