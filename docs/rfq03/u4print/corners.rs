// Read the same KiCad FreePoly definitions as the motion checker.
mod outline;
include!("polygon.rs");
fn main() {
    let raw = fs::read_to_string("new.gtp").unwrap().replace(",\n", ",");
    let (_, rings) = parse(&raw, true, false);
    println!(
        "radius_um\tindex\tmin_tangent_run_um\tconcave_growth_bound_um\tarea_mm2\tperimeter_mm"
    );
    for r in [35.0, 65.] {
        let mut bad = 0;
        for (index, ring) in rings.iter().enumerate() {
            let mut residual = f64::INFINITY;
            let mut growth = 0_f64;
            let mut cut = 0.;
            let mut wall = 0.;
            // Gerber start point and traversal can vary.
            let sign = edges(ring)
                .map(|(a, b)| a.0 * b.1 - a.1 * b.0)
                .sum::<f64>()
                .signum();
            let n = ring.len();
            let mut shifts = vec![];
            for j in 0..n {
                let a = diff(ring[j], ring[(j + n - 1) % n]);
                let b = diff(ring[(j + 1) % n], ring[j]);
                let delta = (sign * (a.0 * b.1 - a.1 * b.0)).atan2(dot(a, b));
                let q = delta.abs() / 2.;
                let t = r * q.tan();
                shifts.push(t);
                if delta < 0. {
                    growth = growth.max(r * (1. / q.cos() - 1.));
                }
                cut += delta.signum() * r * (t - r * q);
                wall += len(b) / 1000. - 2. * (t - r * q);
            }
            for (j, (a, b)) in edges(ring).enumerate() {
                residual = residual.min(len(diff(a, b)) / 1000. - shifts[j] - shifts[(j + 1) % n]);
            }
            if residual < 0. {
                bad += 1;
                println!("{r}\t{index}\t{residual:.3}\toverlap\t-\t-");
            } else {
                println!(
                    "{r}\t{index}\t{residual:.3}\t{:.3}\t{:.6}\t{:.6}",
                    (growth * 1000.).ceil() / 1000.,
                    (area(ring) as f64 / 1e6 - cut) / 1e6,
                    wall / 1000.
                );
            }
            if r == 35. {
                assert!(residual > 0. && growth < 6. && cut < 2000.);
            }
        }
        if r == 65. {
            assert!(bad > 0);
        }
    }
}
