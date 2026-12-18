// Run with the unmodified U177 reader, pivots and interval bounds.
// A five-field interval request uses the +0.054 mm X alternative.
fn alternate(rd: &mut Reader, bodies: &[Body]) {
    let pair = [&bodies[0], &bodies[8]];
    assert_eq!(pair[0].name, "C42");
    assert_eq!(pair[1].name, "J3");
    assert!((pair[0].edge - 1.210).abs() < GUARD);
    let (leaves, lower) = rd.cover(pair, 0.250, 1.200405);
    assert!(lower > 1.200405);
    println!("dx_mm\tangle_deg\tleaves\tlower_mm\tafter_100_mm");
    println!("0.054\t0.250\t{leaves}\t{lower:.9}\t{:.9}", lower - 0.200);
    let mut rows =
        String::from("dx_mm\tC42_deg\tJ3_deg\tC42_tx_mm\tC42_ty_mm\tJ3_tx_mm\tJ3_ty_mm\tgap_mm\n");
    for dx in [0.054, 0.055, 0.058, 0.059, 0.060] {
        for (tx, ty) in [(0.0_f64, 0.0_f64), (0.060, 0.080)] {
            assert!(tx.hypot(ty) <= 0.100);
            writeln!(rd.send, "C42 J3 -0.25 0.25 {ty} {dx} {tx}").unwrap();
            let [gap, x, y, z, u, v, w] = rd.read();
            assert!(((x - u).hypot(y - v).hypot(z - w) - gap).abs() < GUARD);
            if tx == 0. {
                assert_eq!(gap > 1.200405, dx == 0.054);
            } else {
                assert_eq!(gap > 1., dx < 0.059);
                assert!((gap - 1.).abs() > GUARD);
            }
            rows += &format!(
                "{dx:.3}\t-0.250\t0.250\t{tx:.3}\t{ty:.3}\t{:.3}\t{:.3}\t{gap:.9}\n",
                -tx, -ty
            );
        }
    }
    fs::write("right.tsv", rows).unwrap();
}
