//! Pin-derived R43 clearances. All calculations are in integer micrometres.
//! No inference of latch position from a generic outer dimension.
use std::{env, fs};

fn main() {
    let input = fs::read_to_string(env::args().nth(1).unwrap()).unwrap();
    let rows: Vec<_> = input
        .lines()
        .map(|line| line.split('\t').collect::<Vec<_>>())
        .collect();
    assert_eq!(rows.len(), 14);
    assert!(rows.iter().all(|r| r.len() == 9 && r[0] != "PS1"));
    let world = |refdes: &str, pin: &str, net: &str, angle: &str| {
        let mut it = rows.iter().filter(|r| r[0] == refdes && r[1] == pin);
        let row = it.next().unwrap();
        assert!(it.next().is_none());
        assert_eq!((row[2], row[7]), (net, angle));
        if refdes.starts_with('J') {
            assert_eq!(
                (&row[5..7], row[8]),
                (&["1700000", "1700000"][..], "B2P3-VH(LF)(SN)")
            );
        } else {
            assert_eq!(row[8], "3403.0279.23");
        }
        let um = |s: &str| {
            let n = s.parse::<i32>().unwrap();
            assert_eq!(n % 1000, 0);
            n / 1000
        };
        (um(row[3]) - 141000, 236000 - um(row[4]))
    };
    let a = world("J11", "1", "blw_lr", "0.0");
    let b = world("J11", "2", "n_filt", "0.0");
    let c = world("J3", "1", "l_filt", "90.0");
    let d = world("J3", "2", "tco_l", "90.0");
    assert_eq!((b.0 - a.0, b.1 - a.1), (7920, 0));
    assert_eq!((d.0 - c.0, d.1 - c.1), (0, 7920));
    let j11 = ((a.0 + b.0) / 2, a.1);
    let j3 = (c.0, (c.1 + d.1) / 2);
    assert_eq!(j11, (125500, 110750));
    assert_eq!(j3, (76650, 228150));
    let f = world("F2", "1", "l_filt", "0.0");
    let g = world("F2", "2", "blw_l", "0.0");
    assert_eq!((g.0 - f.0, g.1 - f.1), (13750, 0));
    let old_body_x = 129460;
    assert_eq!(old_body_x - j11.0, 3960);
    println!("World pin midpoints (um)    J3 {j3:?}    J11 {j11:?}    old J11 X error +3960");

    // Positions independently checked against the pinned STEP boxes and courtyards.
    let ps2 = j3.0 - 71782; // conservative archive AABB
    let exact_ps2 = j3.0 - 71700; // STEP face, verified by sweep.py
    let f1 = 82705 - j3.0;
    let f2 = f.1 - 2700 - j11.1; // centered 5.40 mm maximum-width rectangular body
    let fin_old = j11.1 - 104850;
    let fin_new = j11.1 - 102750;
    let depth = 10500;
    let gap = 1000;
    let min = 3700;
    let max = depth - 4800;
    let ranges = |name: &str, near: i32, far: i32| {
        // x is projection toward PS2 on J3, toward F2 on J11.
        let lo = min.max(depth + gap - far);
        let hi = max.min(near - gap);
        for x in min..=max {
            assert_eq!(
                near - x >= gap && far - (depth - x) >= gap,
                (lo..=hi).contains(&x)
            );
        }
        println!(
            "{name:28}    lower {lo}    upper {hi}    {}",
            if lo > hi {
                "no interval"
            } else {
                "conditional interval"
            }
        );
        (lo, hi)
    };
    assert_eq!(ranges("J3 incl. F1 reservation", ps2, f1), (5445, 3868));
    assert_eq!(ranges("J3 without F1 body", ps2, i32::MAX), (3700, 3868));
    assert_eq!(ranges("J11 original fin", f2, fin_old), (5600, 3950));
    assert_eq!(ranges("J11 trial fin", f2, fin_new), (3700, 3950));
    // Joint conditional interval before fit/thermal/assembly error.
    assert_eq!(
        ranges("J3 exact PS2, F1 absent", exact_ps2, i32::MAX),
        (3700, 3950)
    );
    let jointly = (ps2.min(f2) - gap) - min;
    assert_eq!(jointly, 168);
    println!(
        "Header-only rectangular gaps (um)    PS2 {}    F2 {}    joint remaining allowance {}",
        ps2 - min,
        f2 - min,
        jointly
    );
}
