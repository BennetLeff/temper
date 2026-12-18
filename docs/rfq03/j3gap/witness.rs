    let cap = [&bodies[2], &bodies[8]];
    let mut poses = String::from("angle_deg\tC44_J3_mm\n");
    for a in [0.250,0.327,0.500] {
        let gap=rd.gap(cap, [a,a], 0.100);
        if a<0.5 {
            assert!(gap>1.+GUARD);
        } else {
            assert!(gap+GUARD<1.);
        }
        poses+=&format!("{a:.3}\t{gap:.9}\n");
    }
    fs::write("poses.tsv",poses).unwrap();
    cover_all(&mut rd,&bodies,&widths);
    drop(rd);
    assert!(child.wait().unwrap().success());
}
