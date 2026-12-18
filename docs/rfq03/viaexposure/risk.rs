use std::collections::BTreeMap;
fn switching(n: &str) -> bool {
    SPI.contains(&n)
        || UI.contains(&n)
        || n.starts_with("pwm_")
        || n.starts_with("sw_")
        || matches!(
            n,
            "CM_CLK_HA"
                | "CM_CLK_LA"
                | "FAN_PWM"
                | "FAN2_PWM"
                | "J15_PWM"
                | "USB_DN"
                | "USB_DP"
                | "UART0_TX"
                | "IL_WDI"
                | "clk"
                | "reset_clock"
                | "dout"
                | "bst"
                | "bst_12"
                | "bst_3v3"
                | "ct_zc"
                | "cm_zc_pol"
                | "line_zc"
                | "CT_ZC_MCU"
                | "LINE_ZC_MCU"
                | "CM_ZC"
                | "runaway_healthy"
                | "rtd_pan.high_window-out"
                | "rtd_pan.low_window-out"
        )
}

#[derive(Default)]
struct Metric {
    gap: Option<f64>,
    near: Vec<Interval>,
    parallel: Vec<Interval>,
    reverse: f64,
}
impl Metric {
    fn add(&mut self, t: &Wire, q: &Wire) {
        if t.name == q.name || (!t.via() && !q.via() && t.layer != q.layer) {
            return;
        }
        let d = t.gap(q);
        assert!(d > 0.);
        self.gap = Some(d.min(self.gap.unwrap_or(f64::INFINITY)));
        if d <= 0.5 + 1e-10 {
            if !t.via() {
                clip(t, q, 0.5, &mut self.near, &mut self.parallel);
            } else if !q.via() {
                let mut rev = vec![];
                clip(q, t, 0.5, &mut rev, &mut vec![]);
                self.reverse += union(rev);
            }
        }
    }
    fn result(self) -> [f64; 4] {
        let n = union(self.near);
        let p = union(self.parallel);
        assert!(p <= n + 1e-9);
        [self.gap.unwrap_or(f64::INFINITY), n, p, self.reverse]
    }
}
type Key<'a> = (&'a str, &'a str, &'a str, &'a str);
fn score<'a>(g: &'a str, other: &str, moves: &'a str, idx: usize) -> BTreeMap<Key<'a>, [f64; 4]> {
    let wires = parse(g);
    let set: BTreeSet<_> = other.lines().collect();
    assert_eq!(wires.len(), 7022);
    let changed: Vec<_> = g
        .lines()
        .zip(&wires)
        .filter(|(row, _)| !set.contains(row))
        .map(|(_, w)| w)
        .collect();
    assert_eq!(changed.len(), moves.lines().count() * 3);
    for n in SPI.iter().chain(&UI) {
        assert!(wires.iter().any(|t| t.name == *n));
    }
    let mut out = BTreeMap::new();
    for row in moves.lines() {
        let f: Vec<_> = row.split('\t').collect();
        let target = P(
            f[idx].parse::<f64>().unwrap() / 1e6,
            f[idx + 1].parse::<f64>().unwrap() / 1e6,
        );
        for layer in ["F.Cu", f[8], "via"] {
            let matched: Vec<_> = changed
                .iter()
                .filter(|t| {
                    t.name == f[1]
                        && t.layer == layer
                        && ((t.a - target).len() == 0. || (t.b - target).len() == 0.)
                })
                .collect();
            assert_eq!(matched.len(), 1, "{} {}", f[0], layer);
            let t = matched[0];
            let mut map = BTreeMap::<&str, Metric>::new();
            for q in &wires {
                if t.name == q.name || !(q.via() || t.via() || t.layer == q.layer) {
                    continue;
                }
                map.entry(q.name).or_default().add(t, q);
            }
            for (peer, m) in map {
                assert!(out.insert((f[0], f[1], layer, peer), m.result()).is_none());
            }
        }
    }
    out
}
fn main() {
    let moves = fs::read_to_string("moves.tsv").unwrap();
    let a = fs::read_to_string("before.tsv").unwrap();
    let b = fs::read_to_string("after.tsv").unwrap();
    let x = score(&a, &b, &moves, 2);
    let y = score(&b, &a, &moves, 4);
    assert_eq!(x.len(), y.len());
    println!("pad\tnet\tpart\tpeer\tswitch_pair\tgap_before\tgap_after\tnear_before\tnear_after\tparallel_before\tparallel_after\tpeer_at_via_before\tpeer_at_via_after");
    for (k, m) in &x {
        let n = y[k];
        let (pad, net, part, peer) = *k;
        if m[0].min(n[0]) > 1. + 1e-10 {
            continue;
        }
        println!("{pad}\t{net}\t{part}\t{peer}\t{}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}\t{:.6}",u8::from(switching(peer)||switching(net)),m[0],n[0],m[1],n[1],m[2],n[2],m[3],n[3]);
    }
}
#[cfg(test)]
mod checks {
    use super::*;
    #[test]
    fn names() {
        for n in ["UI_MISO", "RTD_SCK", "ct_zc", "pwm_ha_mcu", "clk", "IL_WDI"] {
            assert!(switching(n));
        }
        for n in ["RTD_AVDD", "ref2v5", "COIL_REF", "myclk"] {
            assert!(!switching(n));
        }
    }
    fn item(name: &'static str, layer: &'static str, length: f64, y: f64) -> Wire<'static> {
        Wire {
            name,
            layer,
            a: P(0., y),
            b: P(length, y),
            r: 0.1,
        }
    }
    #[test]
    fn same_and_other_layer() {
        let t = item("RTD_AVDD", "In3.Cu", 2., 0.);
        let mut m = Metric::default();
        m.add(&t, &item("RTD_SCK", "B.Cu", 2., 0.35));
        m.add(&t, &item("RTD_AVDD", "In3.Cu", 2., 0.4));
        assert_eq!(m.result(), [f64::INFINITY, 0., 0., 0.]);
        let mut m = Metric::default();
        m.add(&t, &item("RTD_SCK", "In3.Cu", 2., 0.45));
        let [gap, n, p, rev] = m.result();
        assert!((gap - 0.25).abs() < 1e-9);
        assert_eq!((n, p, rev), (2., 2., 0.));
    }
    #[test]
    fn via_crosses_layers() {
        let v = item("RTD_AVDD", "via", 0., 0.);
        let mut m = Metric::default();
        for layer in ["F.Cu", "B.Cu"] {
            m.add(&v, &item("RTD_SCK", layer, 1., 0.42));
        }
        let [gap, n, p, rev] = m.result();
        assert_eq!((n, p), (0., 0.));
        assert!((gap - 0.22).abs() < 1e-9 && (rev - 1.12).abs() < 1e-9);
    }
}
