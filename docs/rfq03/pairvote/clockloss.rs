fn duration(only: Option<usize>) {
    for (k, (corner, ..)) in CORNERS.into_iter().enumerate() {
        if only.is_some_and(|i| i != k) {
            continue;
        }
        for mode in [Bypass::None, Bypass::Dis, Bypass::Mask] {
            for lane in ["a", "b", "ab"] {
                for high in [false, true] {
                    install(crate::circuit::monitor(k, mode, lane, high, false));
                    let mut t =
                        Trial::new(&[RUN, A, B, ("go_a", 16000, 17000), ("go_b", 18000, 19000)]);
                    t.expect("stopped", 10, 60, true);
                    t.expect("stopped", 200, 5900, false);
                    t.expect("stopped", 7150, 8900, true);
                    t.expect("stopped", 9600, END, false);
                    legs(&mut t, 4000, 5900, true);
                    legs(&mut t, 7200, 17999, false);
                    legs(&mut t, 18600, END, true);
                    t.run(&format!("duration_{corner}_{mode:?}_{lane}_high{high}"));
                }
            }
        }
        for (label, lane, blind) in [
            ("normal", "", false),
            ("upstream", "ab", true),
            ("fast", "", false),
        ] {
            let mut net = crate::circuit::monitor(k, Bypass::None, lane, false, blind);
            if label == "fast" {
                for period in [250, 263] {
                    let pat = format!("100n {period}n");
                    assert_eq!(net.matches(&pat).count(), 1);
                    net = net.replace(&pat, "50n 125n");
                }
            }
            install(net);
            let mut t = Trial::new(&[RUN, A, B]);
            t.expect("stopped", 10, 60, true);
            t.expect("stopped", 200, END, false);
            legs(&mut t, 4000, END, true);
            t.run(&format!("duration_{corner}_{label}"));
        }
    }
}
