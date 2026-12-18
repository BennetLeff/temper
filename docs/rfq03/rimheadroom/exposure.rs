// Prepend the same conductor model used for the earlier U310 screen.
fn exposure(input: &str, stage: &str) -> std::collections::BTreeMap<&'static str, f64> {
    let items = parse(input);
    let traces: Vec<_> = items
        .iter()
        .filter(|w| w.name == "RIM_SENSE" && w.layer == "B.Cu")
        .collect();
    assert_eq!(traces.len(), 10);
    let length: f64 = traces.iter().map(|t| (t.a - t.b).len()).sum();
    let mut result = std::collections::BTreeMap::new();
    for (name, nets) in [
        ("SPI", SPI.as_slice()),
        ("UI", UI.as_slice()),
        ("FAN_TACH", &["FAN_TACH"][..]),
        ("RTD_RAIL_OK", &["RTD_RAIL_OK"][..]),
        ("v3v3", &["v3v3"][..]),
        ("RTD_AVDD", &["RTD_AVDD"][..]),
        ("selv_gnd", &["selv_gnd"][..]),
        ("any", &[][..]),
    ] {
        let mut gap = f64::INFINITY;
        let mut close = 0.;
        let mut parallel = 0.;
        let mut near = 0.;
        let mut peer = "";
        for &t in &traces {
            let mut a = Vec::new();
            let mut b = Vec::new();
            let mut c = Vec::new();
            for q in items.iter().filter(|q| {
                q.name != t.name
                    && (q.layer == t.layer || q.via())
                    && (nets.is_empty() || nets.contains(&q.name))
            }) {
                let d = t.gap(q);
                if d < gap {
                    gap = d;
                    peer = q.name;
                }
                if d < 0.5 {
                    clip(t, q, 0.5, &mut a, &mut b);
                }
                if d < 1. {
                    clip(t, q, 1., &mut c, &mut Vec::new());
                }
            }
            close += union(a);
            parallel += union(b);
            near += union(c);
        }
        assert!(gap.is_finite() && gap > 0.150);
        println!(
            "{stage}\t{name}\t{length:.9}\t{peer}\t{gap:.9}\t{close:.9}\t{parallel:.9}\t{near:.9}"
        );
        assert!(result.insert(name, gap).is_none());
    }
    result
}
fn model(old: &str, vertices: &[(i64, i64)], offset: &[i64]) -> String {
    let changes: std::collections::BTreeMap<_, _> = vertices
        .iter()
        .copied()
        .zip(offset)
        .map(|(p, dx)| (p, p.0 + dx * 1000))
        .collect();
    assert_eq!(changes.len(), 3);
    let mut touched = BTreeSet::new();
    let mut changed = String::new();
    let mut total = 0;
    for (i, line) in old.lines().enumerate() {
        let mut r: Vec<_> = line.split('\t').map(String::from).collect();
        for j in [2, 4] {
            let key = (r[j].parse().unwrap(), r[j + 1].parse().unwrap());
            if let Some(&x) = changes.get(&key) {
                assert_eq!(
                    (&r[0][..], &r[1][..], &r[6][..], &r[8][..]),
                    ("RIM_SENSE", "B.Cu", "150000", "0")
                );
                touched.insert(i);
                total += 1;
                r[j] = x.to_string();
            }
        }
        changed.push_str(&r.join("\t"));
        changed.push('\n');
    }
    assert_eq!((touched.len(), total), (5, 6));
    changed
}
fn main() {
    let old = fs::read_to_string("balanced/geometry.tsv").unwrap();
    let (mut vertices, mut chosen) = (Vec::new(), Vec::new());
    for line in fs::read_to_string("moves.tsv").unwrap().lines() {
        let v: Vec<_> = line
            .split_whitespace()
            .map(|n| n.parse::<i64>().unwrap())
            .collect();
        assert_eq!(v.len(), 4);
        assert_eq!(v[1], v[3]);
        assert_eq!((v[2] - v[0]) % 1000, 0);
        vertices.push((v[0], v[1]));
        chosen.push((v[2] - v[0]) / 1000);
    }
    assert_eq!(vertices.len(), 3);
    let mut samples = std::collections::BTreeMap::<Vec<i64>, Vec<usize>>::new();
    for row in fs::read_to_string("projections.tsv")
        .unwrap()
        .lines()
        .skip(1)
    {
        let r: Vec<_> = row.split('\t').collect();
        let offset = r[..3].iter().map(|n| n.parse::<i64>().unwrap()).collect();
        let values = samples.entry(offset).or_default();
        assert_eq!(r[3].parse::<usize>().unwrap(), 130000 + 1000 * values.len());
        values.push(r[4].parse().unwrap());
    }
    assert_eq!(samples.len(), 12);
    println!("case\tgroup\trear_mm\tclosest\tgap_mm\twithin_0.5_mm\tparallel_0.5_mm\twithin_1_mm");
    let prior = exposure(&old, "U324");
    let mut viable = Vec::new();
    for (offset, values) in samples {
        assert_eq!(values.len(), 22);
        if values[..16].iter().any(|n| *n != 0) {
            continue;
        }
        let changed = model(&old, &vertices, &offset);
        let label = format!("{},{},{}", offset[0], offset[1], offset[2]);
        let gaps = exposure(&changed, &label);
        let retained = prior
            .iter()
            .all(|(key, &baseline)| gaps[key] + 1e-10 >= baseline);
        if retained && gaps["v3v3"] >= 0.350 && gaps["RTD_AVDD"] >= 0.350 {
            let motion: i64 = offset.iter().map(|n| n.abs()).sum();
            viable.push((motion, offset));
        }
    }
    viable.sort();
    assert!(viable.len() > 1 && viable[0].0 < viable[1].0);
    assert_eq!(viable[0].1, chosen);
    eprintln!("Retained motion and offsets in um {viable:?}");
    fs::write("projected.tsv", model(&old, &vertices, &chosen)).unwrap();
}
