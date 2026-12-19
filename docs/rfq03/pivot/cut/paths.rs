// Independent static path oracle. These are binary source-presence indicators.
use std::collections::BTreeMap;
use std::fs;

type Pins<'a> = BTreeMap<&'a str, &'a str>;

fn parse(text: &str) -> Pins<'_> {
    let mut pins = Pins::new();
    for row in text.lines() {
        let (pin, net) = row.split_once('\t').expect("expected endpoint and net");
        assert!(!pin.is_empty() && !net.is_empty() && !net.contains('\t'));
        assert!(pins.insert(pin, net).is_none(), "duplicate {pin}");
    }
    pins
}

// Check both the named terminals and the complete membership of each split,
// each return, the thermal loop and the two sides of the rectifier output.
fn verify_ports(pins: &Pins) -> bool {
    for (net, expected) in [
        ("bridge_feed", "BR1.2"),
        ("bias_feed", "J3.1"),
        ("l_filt", "C2.1 C3.1 L1.4 PS1.1 R67.1"),
        ("n_filt", "BR1.3 C2.2 C4.1 L1.3 PS1.2 PS2.2 R70.2"),
        ("tco_l", "J3.2 PS2.1"),
        ("rect_p", "BR1.1 J7.1"),
        ("rect_n", "BR1.4 J9.1"),
    ] {
        let on_net = pins.iter().filter_map(|(&p, &n)| (n == net).then_some(p));
        if !on_net.eq(expected.split_whitespace()) {
            return false;
        }
    }
    [
        ("PS1.3", "selv_gnd"),
        ("PS1.4", "v15_selv"),
        ("PS2.3", "n_ls"),
        ("PS2.4", "v24_raw"),
        ("J6.1", "pe"),
        ("J8.1", "bus_p"),
        ("J10.1", "hv_ret"),
        ("U1.5", "leg_a-driver_dis"),
        ("U2.5", "leg_b-driver_dis"),
    ]
    .iter()
    .all(|(p, n)| pins.get(p) == Some(n))
}

fn verify_rows(text: &str) -> Vec<[bool; 9]> {
    let mut rows = Vec::new();
    for (index, line) in text.lines().enumerate() {
        let values: Vec<f64> = line
            .split_whitespace()
            .map(|v| v.parse().unwrap())
            .collect();
        assert_eq!(values.len(), 10);
        assert_eq!(values[0], index as f64);
        let bit = |mask: usize| index & mask != 0;
        let (line, br, ps, tco) = (bit(1), bit(2), bit(4), bit(8));
        let (links, ext) = (bit(16) && bit(32), bit(64));
        let bridge = line && br;
        let bias = line && ps;
        // An external source can also appear on the rectifier side of closed links.
        let expected = [
            line,
            line && tco,
            line || ext && links,
            ext || line && links,
            bridge,
            bias,
            bias && tco,
            bridge || ext && links,
            ext || bridge && links,
        ];
        for (n, on) in expected.iter().enumerate() {
            let level = values[n + 1];
            let target = f64::from(u8::from(*on));
            assert!(
                (level - target).abs() < 1e-4,
                "case {index}, output {n}: {level} vs {target}"
            );
        }
        rows.push(std::array::from_fn(|n| values[n + 1] > 0.5));
    }
    assert_eq!(rows.len(), 128);
    rows
}

fn main() {
    let input = fs::read_to_string("endpoints.tsv").unwrap();
    let mut pins = parse(&input);
    assert!(
        verify_ports(&pins),
        "unexpected feed, return, thermal or link pin assignment"
    );
    for (pin, wrong) in [
        ("BR1.2", "l_filt"),
        ("J3.1", "l_filt"),
        ("PS1.1", "bridge_feed"),
        ("PS2.1", "bias_feed"),
        ("BR1.3", "l_filt"),
        ("J9.1", "rect_p"),
        ("J10.1", "bus_p"),
        ("U1.5", "bridge_feed"),
        ("U2.5", "leg_a-driver_dis"),
        ("EXTRA.1", "bridge_feed"),
    ] {
        let old = pins.insert(pin, wrong);
        assert!(!verify_ports(&pins), "accepted {pin} on {wrong}");
        if let Some(net) = old {
            pins.insert(pin, net);
        } else {
            pins.remove(pin);
        }
    }
    let rows = verify_rows(&fs::read_to_string("paths.dat").unwrap());
    println!("Cutoff study matched 128 ngspice states against 9 source indicators each. Rejected 10 endpoint mutations.");
    println!("Case                   request actual TCO links ext   PS1 BR1 PS2 RECT BUS");
    // Request is an annotation. Actual contact positions select the electrical solve.
    for (case, request, actual, tco, links, ext) in [
        ("Original", "--", 3, 1, 3, 0),
        ("Bias startup", "01", 2, 1, 3, 0),
        ("Both closed", "11", 3, 1, 3, 0),
        ("Stop", "00", 0, 1, 3, 0),
        ("Bridge welded", "00", 1, 1, 3, 0),
        ("Bias welded", "00", 2, 1, 3, 0),
        ("Both welded", "00", 3, 1, 3, 0),
        ("Bridge failed open", "11", 2, 1, 3, 0),
        ("Bias failed open", "11", 1, 1, 3, 0),
        ("TCO alone open", "11", 3, 0, 3, 0),
        ("External, linked", "00", 0, 1, 3, 1),
        ("External, unlinked", "00", 0, 1, 0, 1),
    ] {
        let r = rows[1 + 2 * actual + 8 * tco + 16 * links + 64 * ext];
        let (pos, br, ps, rect, bus) = if request == "--" {
            ("--", r[0], r[1], r[2], r[3])
        } else {
            (["00", "10", "01", "11"][actual], r[4], r[6], r[7], r[8])
        };
        let [selv, b, p, r, u] = [r[0], br, ps, rect, bus].map(u8::from);
        println!("{case:23}  {request}     {pos}    {tco}    {links:02b}   {ext}     {selv}   {b}   {p}    {r}   {u}");
    }
    println!(
        "Positions are imposed independently of DIS. Absence of a source cannot prove discharge."
    );
}
