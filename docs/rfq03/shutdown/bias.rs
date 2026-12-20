// Steady-state allocation, not a thermal qualification or a converter macromodel.
// Read component values from the freshly verified resolver, not from the test output.
use std::{collections::BTreeMap, fs};
type Bom = BTreeMap<String, (String, String)>;
fn value(b: &Bom, id: &str) -> f64 {
    let s = &b[id].1;
    if let Some(n) = s.strip_suffix("kohm") {
        n.parse::<f64>().unwrap() * 1e3
    } else {
        s.strip_suffix("ohm").unwrap().parse().unwrap()
    }
}
fn expect(b: &Bom, ids: &str, mpn: &str) {
    for id in ids.split_whitespace() {
        assert_eq!(b[id].0, mpn, "{id}");
    }
}
fn inventory() -> Bom {
    let file = fs::read_to_string("new.tsv").unwrap();
    let b: Bom = file
        .lines()
        .map(|row| {
            let p: Vec<_> = row.split('\t').collect();
            (p[0].to_string(), (p[1].to_string(), p[3].to_string()))
        })
        .collect();
    assert_eq!(b.len(), 483);
    for (ids, mpn) in [
        ("PS2", "MPM-20-24"),
        ("Q2 Q3 Q5 Q6", "IPW65R018CFD7"),
        ("U1 U2", "UCC21550BDWKR"),
        ("U41 U42", "R24C2T25/R-R"),
        ("U26", "TPS7A4700RGWR"),
        ("U4", "AMC1311BDWVR"),
        ("U29 U30 U31", "LM339BIDR"),
        ("U3 U37 U38 U39", "TPS70950DBVR"),
        ("U9 U32 U33 U34", "ISO7710DWR"),
        ("C55 C56 C62 C63", "C0603C102J5GACTU"),
        ("R190 R191", "0603WAF3301T5E"),
        ("R185", "RT0603BRD0771K5L"),
        ("R127 R129", "0603WAF2002T5E"),
    ] {
        expect(&b, ids, mpn);
    }
    for group in [
        "R59 R63 R65",
        "R71 R72 R74 R75",
        "R11 R13 R19 R21",
        "R85 R103 R118",
        "R86 R104 R119",
        "R87 R105 R120",
        "R88 R106 R121",
        "R91 R109 R124",
        "R92 R94",
        "R93 R61",
        "R62 R128",
        "R127 R129",
    ] {
        let mut r = group.split_whitespace().map(|s| value(&b, s));
        let first = r.next().unwrap();
        assert!(r.all(|x| x == first));
    }
    b
}
fn controls(b: &Bom) {
    let r = |id| value(b, id);
    for lower in [27000., r("R127")] {
        let max = |v: f64| v * lower * 1.01 / (r("R62") * 0.99 + lower * 1.01);
        let min = (21. - 10e-6 * r("R62") * 1.01) * lower * 0.99 / (r("R62") * 1.01 + lower * 0.99);
        println!(
            "CTRL {:.0} kOhm: min at 21 V {:.3} V, max at 27 V {:.3} V, max at 32 V {:.3} V.",
            lower / 1e3,
            min,
            max(27.),
            max(32.)
        );
        assert!(min > 2.1);
        assert_eq!(max(27.) < 5.5, lower == 20000.);
    }
    for (top, tol) in [
        (75000., 0.01),
        (60400., 0.01),
        (62000., 0.01),
        (r("R185"), 0.001),
    ] {
        let mut band = (f64::INFINITY, 0_f64);
        for mask in 0..16 {
            let pick = |i, a, b| if mask & (1 << i) == 0 { a } else { b };
            let rt = top * (1. + pick(0, -tol, tol));
            let rb = r("R186") * pick(1, 0.999, 1.001);
            let trip = pick(2, 2.436, 2.554) * (1. + rt / rb) + pick(3, 0., 6.5e-6) * rt;
            band.0 = band.0.min(trip);
            band.1 = band.1.max(trip);
        }
        println!("Field {:.1} kOhm: {:.3}..{:.3} V, static margins vs 19.2 and 22.8 V {:+.3} / {:+.3} V.",top/1000.,band.0,band.1,band.0-19.2,22.8-band.1);
        if top == r("R185") {
            assert!(band.0 > 19.2 && band.1 < 21.5);
        }
        if top <= 62000. {
            assert!(band.1 < 19.2);
        }
    }
    let i = 1.65 / (r("R189") + r("R190"));
    println!(
        "R190/R191 nominal {:.3} uA, {:.3} uW each.",
        i * 1e6,
        i * i * r("R190") * 1e6
    );
}
#[derive(Clone, Copy)]
struct Case {
    q_nc: f64,
    driver_ma: f64,
    cmp_ma: f64,
    iso_ma: f64,
    hot_ma: f64,
    ldo_ma: f64,
    duty: f64,
    v: f64,
    efficiency: f64,
}
struct Supply {
    hs: f64,
    hs_input: f64,
    ls_input: f64,
    ldo_heat: f64,
    ctrl: f64,
    total: f64,
}
fn supply(b: &Bom, c: Case, khz: f64) -> Supply {
    let r = |id| value(b, id);
    let shunt = 1.24 * (1. + r("R77") / r("R78"));
    let vh = 2.5 * (1. + r("R92") / r("R93"));
    let vl = 17.;
    // Only P-rail branches. The half-reference and notice currents share R59.
    // Negative rail dividers and shunt draw from the split, not an extra P feed.
    let monitor = |v: f64| {
        (v - 2.495) / r("R59")
            + v / (r("R85") + r("R86"))
            + v / (r("R87") + r("R88"))
            + (c.cmp_ma + c.iso_ma + 0.010) * 1e-3
            + 5. / r("R91")
    };
    let channel = |v: f64| {
        c.q_nc * khz * 1e-6
            + c.driver_ma * 1e-3
            + (v - shunt) / r("R71")
            + c.duty * (v - shunt) / r("R11")
    };
    let hs = vh * (channel(vh) + monitor(vh) + vh / (r("R92") + r("R93")));
    // Efficiency is all-in. Do not add the no-load draw to the loaded input.
    let hs_input = (hs / c.efficiency).max(0.035 * c.v);
    let ls = 2. * channel(vl) + monitor(vl) + c.hot_ma * 1e-3;
    let ls_input = c.v * (ls + c.ldo_ma * 1e-3);
    let ldo_heat = ls_input - vl * ls;
    let ctrl = 2. * c.v * (c.v + 10e-6 * r("R127")) / (r("R62") + r("R127"));
    let total = ls_input + 2. * hs_input + ctrl;
    Supply {
        hs,
        hs_input,
        ls_input,
        ldo_heat,
        ctrl,
        total,
    }
}
fn available(air: f64) -> f64 {
    let t = air + 3.5;
    let fraction = match t {
        -35.0..=55.0 => 1.,
        55.0..=60.0 => 1. - 0.06 * (t - 55.),
        60.0..=70.0 => 0.7 - 0.02 * (t - 60.),
        70.0..=85.0 => 0.5 - (t - 70.) / 75.,
        _ => panic!("outside MPM-20 chart"),
    };
    21.6 * 0.90 * fraction
}
fn main() {
    let b = inventory();
    controls(&b);
    let edge = include_str!("edges.tsv")
        .lines()
        .map(|row| row.split_once('\t').unwrap().1.parse::<f64>().unwrap() * 1e9)
        .fold(0_f64, f64::max);
    assert!((edge - 661.205).abs() < 0.001 && 1.1 * edge < 740.);
    // Nominal components and load sensitivities. The sizing row uses D33 driver
    // and HOT5 allowances. Driver and pull-down maxima are deliberately concurrent.
    let base = Case {
        q_nc: edge,
        driver_ma: 1.5,
        cmp_ma: 1.,
        iso_ma: 1.6,
        hot_ma: 12.,
        ldo_ma: 1.,
        duty: 0.5,
        v: 24.,
        efficiency: 0.50,
    };
    let high = Case {
        q_nc: 740.,
        driver_ma: 4.4,
        cmp_ma: 1.6,
        iso_ma: 2.4,
        hot_ma: 30.,
        ldo_ma: 10.,
        duty: 1.,
        v: 24.66,
        efficiency: 0.45,
    };
    println!(
        "Max simulated edge proxy {edge:.3} nC. Sizing 740 nC. HS span {:.3} V.",
        2.5 * (1. + value(&b, "R92") / value(&b, "R93"))
    );
    println!(
        "MPM-20-24 at 3000 m, reserve 10%, 61/70/76 C local air: {:.3}/{:.3}/{:.3} W.",
        available(61.),
        available(70.),
        available(76.)
    );
    let mut rows=String::from("case\tkHz\tgate_W_17V\tHS_out_W_each\tHS_in_W_each\tHS_loss_W_each\tLS_in_W\tU26_heat_W\tCTRL_pair_W\tPS2_W\tPS2_A\tmargin_76C_W\tair_limit_C\tMPM30_min_fraction\n");
    for (name, c) in [
        ("edge", base),
        ("sizing", high),
        (
            "lower_eff",
            Case {
                efficiency: 0.40,
                ..high
            },
        ),
        (
            "higher_eff",
            Case {
                efficiency: 0.53,
                ..high
            },
        ),
    ] {
        let mut last = 0.;
        for f in [35., 40., 50., 60., 80.] {
            let x = supply(&b, c, f);
            assert!(x.total > last && x.hs < 2. && x.hs_input > x.hs);
            last = x.total;
            let air = (0..=8150)
                .rev()
                .find(|i| available(*i as f64 / 100.) >= x.total)
                .unwrap() as f64
                / 100.;
            let gate = c.q_nc * f * 1e-6 * 4. * 17.;
            let m = available(76.) - x.total;
            let fraction = x.total / (31.2 * 0.9);
            rows.push_str(&format!("{name}\t{f:.0}\t{gate:.4}\t{:.4}\t{:.4}\t{:.4}\t{:.4}\t{:.4}\t{:.4}\t{:.4}\t{:.4}\t{m:.4}\t{air:.2}\t{fraction:.4}\n",x.hs,x.hs_input,x.hs_input-x.hs,x.ls_input,x.ldo_heat,x.ctrl,x.total,x.total/c.v));
            if f == 60. || (name == "sizing" && f == 80.) {
                println!("{name} {f:.0} kHz: PS2 {:.3} W, {:.3} A. HS {:.3} W output each. U26 heat {:.3} W. Margin {m:+.3} W at 76 C, max air {air:.2} C.",x.total,x.total/c.v,x.hs,x.ldo_heat);
            }
        }
    }
    fs::write("loads.tsv", rows).unwrap();
    let x = supply(&b, high, 60.);
    println!("For 60 kHz sizing at 76 C, MPM-20 needs {:.1}% all-in HS efficiency. MPM-30 needs {:.1}% of nameplate at the assumed 45% efficiency.",200.*x.hs/(available(76.)-x.ctrl-x.ls_input),100.*x.total/(31.2*0.9));
}
