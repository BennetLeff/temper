use super::net::pins;
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    fs,
};
fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
pub fn baseline() -> Map<String, String> {
    let old = read("old.tsv");
    let mut expected = pins(&read("native-21/frozen/default.net"), &old, 194);
    assert_eq!(expected.len(), 1011);
    let mut touched = Set::new();
    let mut moved = Map::new();
    for line in include_str!("delta.tsv").lines() {
        let (endpoint, net) = line.split_once('\t').unwrap();
        assert!(touched.insert(endpoint));
        if let Some(previous) = expected.insert(endpoint.into(), net.into()) {
            moved.insert(endpoint, previous);
        }
    }
    assert_eq!(
        moved,
        Map::from([
            ("J4.1", "v15_selv".into()),
            ("R6.1", "permit".into()),
            ("R14.1", "permit".into())
        ])
    );
    assert_eq!(touched.len(), 174);
    assert_eq!(expected.len(), 1182);
    expected
}
