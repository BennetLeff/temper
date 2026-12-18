// Expose both existing guards at each final barrier, keeping the asynchronous
// clears and the existing trip branches. No new input to the observer itself.
fn direct(mut model: String, mode: Bypass) -> String {
    assert_eq!(model.matches("~ready_a] revised").count(), 2);
    model = model.replace("~ready_a] revised", "~ready_a ~va ~vb] revised");
    if mode != Bypass::Mask {
        assert_eq!(model.matches("ready_b] masked").count(), 1);
        model = model.replace("ready_b] masked", "ready_b va vb] masked");
    }
    model
}

pub(super) fn replay(step: f64) {
    println!("guard\tbypass\tdelay_ns\tgrant_ns\tpeak1_V\tpeak2_V\tstate\twidth1_ns\twidth2_ns");
    for guard in ["B", "A"] {
        for mode in [Bypass::None, Bypass::Dis, Bypass::Mask] {
            let mut model = direct(stages(6, mode), mode);
            // Route the measured falling input to A instead of B at the ADC bridge.
            if guard == "A" {
                assert_eq!(model.matches("va vb ca cb").count(), 1);
                model = model.replace("va vb ca cb", "vb va ca cb");
            }
            let grants = run(&model, step, None).map(|v| {
                assert!(v.edges.len() == 1 && v.last > 2.99);
                v.edges[0]
            });
            let grant = grants[0];
            assert!((grants[1] - grant).abs() < 1e-4);
            assert!(
                (grant
                    - if mode == Bypass::Mask {
                        4303.55
                    } else {
                        4560.55
                    })
                .abs()
                    < EPS
            );
            for d in [490, 495, 497, 498, 499, 500, 510, 1300] {
                let arrival = grant - 500. + f64::from(d);
                let traces = run(&model, step, Some(arrival));
                let peaks = traces.each_ref().map(|v| v.high);
                let state = match d {
                    490 => "low",
                    495 => "partial",
                    _ => "full",
                };
                let widths = traces.map(|v| {
                    assert!(v.last < 0.01);
                    match d {
                        490 => {
                            assert!(v.edges.is_empty() && v.high < 0.01);
                            "0".to_string()
                        }
                        495 => {
                            // The DAC reverses mid-transition. A rounded zero
                            // width would falsely suggest a suppressed output.
                            assert!(v.edges.len() == 2 && v.high > CROSS && v.high < 2.99);
                            "NA".to_string()
                        }
                        _ => {
                            assert!(v.edges.len() == 2 && v.high > 2.99);
                            assert!((v.edges[0] - grant).abs() < EPS);
                            assert!(
                                (v.edges[1] - arrival - 5.5).abs() < EPS,
                                "late shutdown on guard {guard}, {mode:?} at {d} ns"
                            );
                            format!("{:.1}", v.edges[1] - v.edges[0])
                        }
                    }
                });
                println!(
                    "{guard}\t{mode:?}\t{d}\t{grant:.1}\t{:.3}\t{:.3}\t{state}\t{}\t{}",
                    peaks[0], peaks[1], widths[0], widths[1]
                );
            }
        }
    }
}
