fn main() {
    let src = std::fs::read_to_string("measured.txt").unwrap();
    let mut rows = src.lines();
    let carrier: Vec<_> = rows.next().unwrap().split_whitespace().collect();
    assert_eq!(carrier.len(), 4);
    assert_eq!(&carrier[..3], ["carrier", "1", "1"]);
    let volume = carrier[3].parse::<f64>().unwrap();
    assert!((17199.0..17199.2).contains(&volume));
    fn check(rows: &mut std::str::Lines<'_>, key: &str, lo: f64, intersect: bool) {
        let row: Vec<_> = rows.next().unwrap().split_whitespace().collect();
        assert_eq!(row.len(), 3);
        assert_eq!(row[0], key);
        let d = row[1].parse::<f64>().unwrap();
        let v = row[2].parse::<f64>().unwrap();
        assert!(v.is_finite() && d.is_finite());
        if intersect {
            assert!(d == 0. && v > lo, "expected conflict {key}");
        } else {
            assert!(v == 0. && d >= lo, "clearance {key}");
        }
    }
    check(&mut rows, "a_offset", 7.5, true);
    check(&mut rows, "a_guard", 33., true);
    check(&mut rows, "a_trim", 1., false);
    for n in 0..4 {
        check(&mut rows, &format!("a_head{n}"), 1.1, false)
    }
    check(&mut rows, "b_offset", 1., false);
    check(&mut rows, "b_guard", 0.4, false);
    check(&mut rows, "b_trim", 1.6, false);
    for n in 0..4 {
        check(&mut rows, &format!("b_head{n}"), 1.6, false)
    }
    check(&mut rows, "J4_half", 0.36, false);
    check(&mut rows, "J4_one", 0.37, true);
    let foot: Vec<_> = rows.next().unwrap().split_whitespace().collect();
    assert_eq!(foot.len(), 4);
    assert_eq!(&foot[..3], ["foot", "1", "1"]);
    assert!((381.47..381.49).contains(&foot[3].parse::<f64>().unwrap()));
    check(&mut rows, "c_one", 0.46, false);
    check(&mut rows, "c_turn", 0.37, true);
    check(&mut rows, "c_over", 0.37, true);
    check(&mut rows, "c_neg", 4.19, false);
    check(&mut rows, "c_pos", 0.93, false);
    check(&mut rows, "c_web", 0.36, false);
    assert!(rows.next().is_none());
    // Integer micrometres. Arc length bounds displacement for either rotation.
    let turn = (9600.0 * 2_f64.to_radians()).ceil() as i32;
    let drift = 500;
    let patch = 490;
    assert!(9600 + drift <= 10100 && 5000 - turn - drift >= 4160);
    assert!(6300 - patch - turn >= 5200, "bearing patch enters channel");
    assert!(9400. - 6300_f64.hypot(6300.) > patch as f64);
    let depths = (500, 700);
    let web_min = 1500 - depths.1;
    assert!(web_min >= 800 && depths.0 - 1000 >= -500);
    println!("Reproduced E6 and E6b clashes, E6c swept gaps and misalignment controls.");
}
