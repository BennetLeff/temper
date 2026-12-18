    // Insert into the U565 calculation, retaining its exact equations and loading.
    pub fn recovery() {
        let mut n = 0;
        let mut worst = [f64::INFINITY; 4];
        for pf in [0., 15., 50., 100.] {
            for resistance in [f64::INFINITY, 10e6, 1e6] {
                for k in 1..=40 {
                    let load = Load { pf, resistance };
                    for (i, us) in [18., 47., 48., 68.].into_iter().enumerate() {
                        let (margin, _) = edge(load, 100. * k as f64, us * 1e-6, true);
                        assert!(margin.is_finite());
                        worst[i] = worst[i].min(margin);
                    }
                    n += 1920;
                }
            }
        }
        assert_eq!(n, 921600);
        assert!(worst[0] < 0. && worst[1] < 0. && worst[2] > 0. && worst[3] > worst[2]);
        println!("{} falling corners at each time", n);
        println!("elapsed_us\tmin_LOW_margin_V");
        for (i, t) in [18, 47, 48, 68].into_iter().enumerate() {
            println!("{}\t{:.6}", t, worst[i]);
        }
    }
