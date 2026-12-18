// Keep every mask opening and nominal contact. For the bound, remove only
// the 18 currently clear hits that are both reachable and unlocked.
fn rounded(x: i64) -> i64 {
    assert!(x > 0 && x % 1000 != 500);
    (x + 500) / 1000 * 1000
}
fn center(row: &[&str], i: usize) -> Point {
    (
        rounded(row[i].parse().unwrap()),
        rounded(row[i + 1].parse().unwrap()),
    )
}
fn simulate(holes: &mut BTreeSet<Point>, input: &str) {
    let targets = fs::read_to_string("targets.tsv").unwrap();
    let geometry = fs::read_to_string("initial.tsv").unwrap();
    let mut via = BTreeMap::new();
    for l in geometry.lines() {
        let r: Vec<_> = l.split('\t').collect();
        if r[1] == "via" {
            assert!(via.insert((r[2], r[3]), (r[0], r[8])).is_none());
        }
    }
    let mut free = BTreeMap::new();
    let mut rail = [0; 2];
    for l in targets.lines() {
        let r: Vec<_> = l.split('\t').collect();
        let p = center(&r, 0);
        let &(net, lock) = via.get(&(r[0], r[1])).unwrap();
        assert!(holes.contains(&p));
        match (net, lock) {
            ("selv_gnd", "1") => rail[0] += 1,
            ("v3v3", "1") => rail[1] += 1,
            (_, "0") => assert!(free.insert(p, (net, r[3])).is_none()),
            _ => panic!("unexpected locked via"),
        }
    }
    assert_eq!((rail, free.len()), ([125, 76], 18));
    if input.lines().count() == 27 {
        for p in free.keys() {
            assert!(holes.remove(p));
        }
    } else {
        for l in input.lines().skip(27) {
            let r: Vec<_> = l.split('\t').collect();
            let (p, q) = (center(&r, 2), center(&r, 4));
            assert_eq!(free.remove(&p), Some((r[1], r[0])));
            assert!(holes.remove(&p) && holes.insert(q));
        }
        assert_eq!(holes.len(), 1328);
    }
}
#[test]
fn r121() {
    assert_eq!(
        (rounded(132964590), rounded(47702083)),
        (132965000, 47702000)
    );
    assert_eq!(
        (rounded(132614590), rounded(48152083)),
        (132615000, 48152000)
    );
}
#[test]
#[should_panic]
fn tie() {
    rounded(132964500);
}
