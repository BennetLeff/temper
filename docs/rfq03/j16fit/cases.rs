use std::fs;
fn inspect(board: &str) {
    let flat = board.split_whitespace().collect::<Vec<_>>().join(" ");
    let x = flat
        .split_once("(footprint \"Connector_JST:JST_GH_BM02B-GHS-TBT_1x02-1MP_P1.25mm_Vertical\"")
        .unwrap()
        .1
        .split_once("(footprint ")
        .unwrap()
        .0;
    assert!(x.starts_with(" (layer \"F.Cu\")"));
    for needle in [
        "(at 221.225 72.2)",
        "(property \"Reference\" \"J16\"",
        "(start -2.875 -2.5) (end 2.875 -2.5)",
        "(start 2.875 1.75) (end 2.875 -2.5)",
    ] {
        assert!(x.contains(needle));
    }
    let mut pads = 0;
    for p in x.split("(pad ").skip(1) {
        let (pos, net) = match pads {
            0 => (
                "\"1\" smd roundrect (at -0.625 1.95) (size 0.6 1.7)",
                "(net \"bias_good_j16\")",
            ),
            1 => (
                "\"2\" smd roundrect (at 0.625 1.95) (size 0.6 1.7)",
                "(net \"selv_gnd\")",
            ),
            2 => ("\"MP\" smd roundrect (at -2.475 -1.4) (size 1 2.8)", ""),
            3 => ("\"MP\" smd roundrect (at 2.475 -1.4) (size 1 2.8)", ""),
            _ => panic!("unexpected pad"),
        };
        assert!(p.starts_with(pos) && p.contains(net));
        if pads >= 2 {
            assert!(!p.contains("(net "));
        }
        pads += 1;
    }
    assert_eq!(pads, 4);
}
fn main() {
    let data = fs::read_to_string(std::env::args().nth(1).unwrap()).unwrap();
    inspect(&data);
    std::panic::set_hook(Box::new(|_| {}));
    for (before, after) in [
        ("bias_good_j16", "selv_gnd"),
        ("221.225 72.2", "221.225 77.2"),
        ("2.475 -1.4", "2.375 -1.4"),
        ("-0.625 1.95", "0.625 1.95"),
    ] {
        if std::panic::catch_unwind(|| inspect(&data.replace(before, after))).is_ok() {
            std::process::exit(1)
        }
    }
    // The F.Fab profile spans local Y [-2.50, 1.75].
    let (x, y) = (221.225 - 58., 110. - 72.2 + 0.375);
    let z = 24.51;
    for (name, dx, dy, h, pad) in [
        ("seated", 3.75, 4.35, 7.30, 0.),
        ("withdraw", 3.75, 4.35, 37.30, 0.),
        ("expanded", 5.75, 4.35, 37.30, 0.5),
        ("tool", 12., 12., 37.30, 0.),
    ] {
        let start = if name == "tool" { 4.25 } else { 1.6 - pad };
        println!(
            "{name} box {x} {y} {} {} {} {}",
            z + start,
            dx + 2. * pad,
            dy + 2. * pad,
            h + pad - start
        );
    }
    // Circumscribed pair. 1 mm OD conductors at 1.25 pitch, plus
    // 0.375 radius placement allowance and 0.004 mm chord error.
    for (name, dir, end) in [("inboard", -1., 138.), ("outboard", 1., 190.)] {
        print!("{name} line 1.504 {x} {y} {}", z + 7.30);
        for i in 0..=32 {
            let a = f64::from(i) * std::f64::consts::FRAC_PI_2 / 32.;
            print!(
                " {} {y} {}",
                x + dir * 10. * (1. - a.cos()),
                40. + 10. * a.sin()
            );
        }
        println!(" {end} {y} 50");
    }
}
