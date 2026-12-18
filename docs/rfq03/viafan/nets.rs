// Match all openings within the displacement budget, including second-nearest
// pads. The physical drill center, not a rounded native lookup key, drives gaps.
include!("shapes.rs");
fn main() {
    let art = fs::read_to_string("rim.art").unwrap();
    let src = fs::read_to_string("rim.nm").unwrap();
    let mut pads = BTreeMap::new();
    let mut vias = BTreeMap::new();
    for line in src.lines() {
        let r: Vec<_> = line.split('\t').collect();
        let p: Point = (r[2].parse().unwrap(), r[3].parse().unwrap());
        match r[0] {
            "hole" => assert!(vias.insert(p, r[1]).is_none()),
            "contact" | "smd" => assert!(pads.insert((r[7], p), (r[8], r[1])).is_none()),
            _ => panic!("unknown native row"),
        }
    }
    let mut hits = BTreeSet::new();
    let mut masks = BTreeSet::new();
    for line in art.lines() {
        let r: Vec<_> = line.split('\t').collect();
        match r[..] {
            ["ViaDrill", "Plated", x, y, "300000"] => {
                assert!(hits.insert((x.parse().unwrap(), y.parse().unwrap())))
            }
            ["Mask", side, part, _, _, _, _, _] => {
                assert!(masks.insert((side, part, shape(&r, 3))))
            }
            ["Paste", ..] | ["ComponentDrill", ..] => (),
            _ => panic!("unknown artwork"),
        }
    }
    assert_eq!(
        (pads.len(), vias.len(), hits.len(), masks.len()),
        (1009, 1328, 1328, 1129)
    );
    let mut totals = [0; 3];
    println!("x_nm\ty_nm\tnet\tface\tpad\tmask_net\tfirst_budget_um");
    for hit in hits {
        let mut matching = vias.keys().copied().filter(|&p| near(p, hit));
        let p = matching.next().unwrap();
        assert!(matching.next().is_none());
        let net = vias.remove(&p).unwrap();
        assert!(!net.is_empty());
        for &(side, part, m) in &masks {
            if let Some((index, r)) = [0, 50, 100]
                .into_iter()
                .enumerate()
                .find(|(_, r)| m.expanded(*r * 1000).touches(hit, 300000))
            {
                let &(id, padnet) = pads.get(&(side, m.at)).expect("no matching surface land");
                assert_eq!(id.split_once('.').unwrap().0, part);
                assert_eq!(net, padnet, "different nets {id} {hit:?}");
                println!("{}\t{}\t{net}\t{side}\t{id}\t{padnet}\t{r}", hit.0, hit.1);
                totals[index] += 1;
            }
        }
    }
    assert!(vias.is_empty());
    eprintln!("U309 matched same-net openings at 0, 50 and 100 um, incremental pairs {totals:?}.");
}
