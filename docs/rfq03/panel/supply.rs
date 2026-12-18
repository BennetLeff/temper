// One code may appear on different jobs. Count each populated face separately.
fn reconcile(stock: &str) -> String {
    let req = fs::read_to_string("requirements.tsv").unwrap();
    let mut need = BTreeMap::new();
    for r in rows(&req) {
        assert_eq!(r.len(), 17);
        let k = need.entry(r[1]).or_insert((r[4], r[2], 0i32, 0i32));
        assert_eq!((k.0, k.1), (r[4], r[2]));
        let q = r[7].parse::<i32>().unwrap();
        assert_eq!(
            q,
            r[5].split(',').count() as i32 * r[6].parse::<i32>().unwrap()
        );
        assert_eq!(
            q,
            r[8].parse::<i32>().unwrap() + r[9].parse::<i32>().unwrap()
        );
        k.2 += q;
        k.3 += r[10..12].iter().filter(|&&s| s == "?").count() as i32;
    }
    assert_eq!(need.len(), 110);
    assert_eq!(need.values().map(|v| v.2).sum::<i32>(), 1147);
    assert_eq!(need.values().map(|v| v.3).sum::<i32>(), 124);
    let old = fs::read_to_string("old.tsv").unwrap();
    let mut prev: BTreeMap<_, _> = rows(&old).map(|v| (v[0], v)).collect();
    let mut output=String::from("Code\tModel\tFitted\tJob_faces\tPrevious_stock\tStock\tBalance_before_loss\tMax_equal_extra_per_face\n");
    let mut direct = 0;
    for s in rows(stock) {
        assert_eq!(s.len(), 7);
        let id = s[0];
        let (model, maker, qty, faces) = need.remove(id).unwrap();
        let prior = prev.remove(id).unwrap();
        assert_eq!((model, maker), (s[1], s[2]));
        assert_eq!(prior[1], model);
        assert_eq!(prior[2].parse::<i32>().unwrap(), qty);
        assert_eq!(s[5], prior[5]);
        match s[5] {
            "daily" => assert_eq!(s[6], "2026-12-14T13:39:00Z"),
            "live" => {
                direct += 1;
                assert!(s[6].starts_with("2026-12-15T02:1") && s[6].ends_with("+00:00"))
            }
            _ => panic!("unknown stock source"),
        }
        let count = s[4].parse::<i32>().unwrap();
        assert!(count >= 0 && faces > 0);
        let delta = count - qty;
        let extra = if delta < 0 {
            "short".into()
        } else {
            (delta / faces).to_string()
        };
        writeln!(
            output,
            "{id}\t{model}\t{qty}\t{faces}\t{}\t{count}\t{delta}\t{extra}",
            prior[3]
        )
        .unwrap();
    }
    assert!(need.is_empty() && prev.is_empty() && direct == 7);
    output
}
