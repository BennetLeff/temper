// Fixed revisions. Harness cavities are electrical numbers, never viewing-face coordinates.
use std::{
    collections::{BTreeMap, BTreeSet},
    env,
    fmt::Write,
    fs,
};

const G: &str = "selv_gnd";
const NC: &str = "unconnected-(J4-Pad1)";
const LINE: &str = "bias_good_j16";

fn evidence(data: &str) {
    let mut pins = BTreeMap::new();
    for row in data.lines() {
        let f: Vec<_> = row.split('\t').collect();
        let &[board, pin, net, kind] = f.as_slice() else {
            panic!("bad record")
        };
        assert!(pins.insert((board, pin), (net, kind)).is_none());
    }
    let net = |board: &str, pin: &str| pins[&(board, pin)].0;
    assert_eq!(pins.len(), 321 + 1063);
    assert_eq!(pins[&("section", "PS1.4")], ("v15_selv", "power_out"));
    assert_eq!(net("section", "J4.1"), net("section", "PS1.4"));
    assert_eq!(net("section", "PS1.3"), G);
    assert_eq!(net("controller", "J4.1"), "bias_good_j4");
    assert_eq!(net("controller", "R124.1"), "bias_good_j4");
    assert_eq!(pins[&("split", "J4.1")], (NC, "passive+no_connect"));
    for i in 2..=16 {
        let pin = format!("J4.{i}");
        let expected = net("section", &pin);
        assert_eq!(expected == G, [2, 4, 15].contains(&i));
        assert_eq!(net("controller", &pin), expected);
        assert_eq!(net("split", &pin), expected);
    }
    assert_eq!(net("split", "J4.3"), "v3v3");
    assert_eq!(net("split", "J4.9"), "permit");
    assert_eq!(net("split", "J16.2"), G);
    for (name, expected) in [
        (NC, vec!["J4.1"]),
        (LINE, vec!["J16.1", "R124.1"]),
        ("BIAS_GOOD_RB", vec!["C97.1", "R123.1", "R124.2", "U4.28"]),
    ] {
        let group: Vec<_> = pins
            .iter()
            .filter_map(|(&(b, p), &(n, _))| (b == "split" && n == name).then_some(p))
            .collect();
        assert_eq!(group, expected);
    }
    assert_eq!(net("split", "C97.2"), G);
    assert_eq!(net("split", "R123.2"), G);
    cables(&|board, q| {
        let key = if q < 17 {
            format!("J4.{q}")
        } else {
            format!("J16.{}", q - 16)
        };
        net(board, &key).to_string()
    });
}

// Cable-only continuity. 17,18 are the two pair terminals, hypothetical at the remote end.
// Use edges from remote to controller. A swap with an empty cavity also moves its vacancy.
type Cable = BTreeSet<(usize, usize)>;
fn cables(net: &dyn Fn(&str, usize) -> String) {
    let old: Cable = (1..=16).map(|i| (i, i)).collect();
    let new: Cable = (2..=18).map(|i| (i, i)).collect();
    let mut out = String::from(
        "loom\tconductors\topens\tnear_swaps\tfar_swaps\tsame_ground_swaps_floating\n",
    );
    for (label, loom, n) in [("legacy", &old, 16), ("proposal", &new, 18)] {
        let valid = |c: &Cable| {
            c.len() == n - usize::from(n == 18)
                && c.iter()
                    .all(|&(p, q)| p == q && (if n == 16 { 1..=16 } else { 2..=18 }).contains(&p))
        };
        assert!(valid(loom));
        for edge in loom {
            let mut open = loom.clone();
            assert!(open.remove(edge) && !valid(&open));
        }
        let mut swapped = [0; 2];
        let mut hidden = 0;
        for i in 1..=n {
            for j in i + 1..=n {
                let flip = |x| {
                    if x == i {
                        j
                    } else if x == j {
                        i
                    } else {
                        x
                    }
                };
                for side in 0..2 {
                    let bad: Cable = loom
                        .iter()
                        .map(|&(p, q)| {
                            if side == 0 {
                                (p, flip(q))
                            } else {
                                (flip(p), q)
                            }
                        })
                        .collect();
                    assert!(!valid(&bad));
                    swapped[side] += 1;
                    // Same-net permutations are invisible at the mounted end only.
                    let ground = |x| [2, 4, 15].contains(&x) || (x == 18 && side == 0);
                    hidden += usize::from(ground(i) && ground(j));
                }
            }
        }
        writeln!(
            out,
            "{label}\t{}\t{}\t{}\t{}\t{hidden}",
            loom.len(),
            loom.len(),
            swapped[0],
            swapped[1]
        )
        .unwrap();
    }
    let destinations = |loom: &Cable, board: &str| {
        loom.iter()
            .filter(|&&(p, _)| p < 17 && net("section", p) == "v15_selv")
            .map(|&(_, q)| net(board, q))
            .collect::<Vec<_>>()
    };
    assert_eq!(destinations(&old, "controller"), ["bias_good_j4"]);
    assert_eq!(destinations(&old, "split"), [NC]);
    assert!(destinations(&new, "split").is_empty());
    for (q, dest) in [(2, G), (9, "permit"), (17, LINE), (18, G)] {
        let mut shifted = new.clone();
        assert!(shifted.remove(&(q, q)) && shifted.insert((1, q)));
        assert_eq!(destinations(&shifted, "split"), [dest]);
    }
    fs::write("cables.tsv", out).unwrap();
}

// Bit order J4.2, J4.4, J4.15, J16.2, J16.1, J4.3. Only model metallic
// return wires and the path across a hypothetical asserted sink.
const J4: u8 = 7;
const RETURN: u8 = 8;
const SIGNAL: u8 = 16;
const RAIL: u8 = 32;
fn graph(mask: u8, shared: bool, reversed: bool, on: bool) -> (bool, bool) {
    // Nodes 0=controller ground, 1=power ground, 2=receiver wire,
    // 3=remote signal, 4=remote return. A closed switch includes its limiter.
    let mut edges = Vec::new();
    for bit in [1, 2, 4] {
        if mask & bit != 0 {
            edges.push((0, 1));
        }
    }
    if mask & RETURN != 0 {
        edges.push((0, if reversed { 3 } else { 4 }));
    }
    if mask & SIGNAL != 0 {
        edges.push((2, if reversed { 4 } else { 3 }));
    }
    if shared {
        edges.push((1, 4));
    }
    if on {
        edges.push((3, 4));
    }
    let mut reach = [true, false, false, false, false];
    for _ in 0..4 {
        for &(a, b) in &edges {
            reach[a] |= reach[b];
            reach[b] |= reach[a];
        }
    }
    (reach[1], reach[2])
}

fn opens() {
    let mut table = String::from(
        "open_J4.2_4_15_J16.2\tshared_ground\tshared_sink\tfloating_ground\tfloating_sink\n",
    );
    for lost in 0..16 {
        let mask = 63 ^ lost;
        let (a, b) = graph(mask, true, false, true);
        let (c, d) = graph(mask, false, false, true);
        writeln!(
            table,
            "{}{}{}{}\t{a}\t{b}\t{c}\t{d}",
            lost & 1,
            (lost >> 1) & 1,
            (lost >> 2) & 1,
            lost >> 3
        )
        .unwrap();
    }
    fs::write("opens.tsv", table).unwrap();
    for mask in 0..64 {
        for shared in [true, false] {
            for on in [true, false] {
                let main = mask & J4 != 0;
                let ret = mask & RETURN != 0;
                let sig = mask & SIGNAL != 0;
                let expected = (
                    main || (shared && ret),
                    sig && on && (ret || (shared && main)),
                );
                assert_eq!(graph(mask, shared, false, on), expected);
                // Reversing an ideal bidirectional floating closure is graph-invisible.
                let rev = (
                    main || (shared && ret && on),
                    sig && ((shared && main) || (ret && on)),
                );
                assert_eq!(graph(mask, shared, true, on), rev);
            }
        }
    }
}

fn orders(mask: u8, prior: [bool; 3], shared: bool, counts: &mut [usize; 4]) {
    let (link, sink) = graph(mask, shared, false, true);
    let mut hit = prior;
    hit[0] |= mask & RAIL != 0 && mask & J4 == 0 && link;
    hit[1] |= mask & RAIL != 0 && !link;
    hit[2] |= mask & RAIL == 0 && sink;
    if mask == 63 {
        counts[0] += 1;
        for i in 0..3 {
            counts[i + 1] += usize::from(hit[i]);
        }
        return;
    }
    for bit in [1, 2, 4, RETURN, SIGNAL, RAIL] {
        if mask & bit == 0 {
            orders(mask | bit, hit, shared, counts);
        }
    }
}

fn main() {
    evidence(&fs::read_to_string(env::args().nth(1).unwrap()).unwrap());
    opens();
    let mut rows = String::from("sink\torders\trail_GH_only\trail_no_return\tsink_before_rail\n");
    for shared in [true, false] {
        let mut n = [0; 4];
        orders(0, [false; 3], shared, &mut n);
        let label = if shared { "shared" } else { "floating" };
        let [total, only, none, early] = n;
        assert_eq!(
            (total, only, none),
            if shared {
                (720, 72, 144)
            } else {
                (720, 0, 180)
            }
        );
        writeln!(rows, "{label}\t{total}\t{only}\t{none}\t{early}").unwrap();
    }
    fs::write("orders.tsv", rows).unwrap();
}
