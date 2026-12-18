//! Check the disjoint union of the two frozen edit sets by KiCad item identity.
use std::{collections::BTreeMap, fs};

fn owner(before: &str, mask: &str, relief: &str, actual: &str) -> usize {
    let (index, expected) = match (before != mask, before != relief) {
        (true, true) => panic!("both edits touch the same item"),
        (true, false) => (1, mask),
        (false, true) => (2, relief),
        (false, false) => (0, before),
    };
    assert_eq!(actual, expected);
    index
}

fn main() {
    let raw = ["register", "maskfit", "rescue", "joined"]
        .map(|board| fs::read_to_string(format!("{board}.items")).unwrap());
    let [base, mask, relief, actual] = raw.each_ref().map(|text| {
        let mut m = BTreeMap::new();
        for line in text.lines() {
            let (id, value) = line.rsplit_once('\t').unwrap();
            assert!(m.insert(id, value).is_none(), "duplicate {id}");
        }
        assert_eq!(m.len(), 8447);
        m
    });
    let mut counts = BTreeMap::new();
    for (id, before) in base {
        let k = owner(before, mask[id], relief[id], actual[id]);
        let (kind, _) = id.split_once('\t').unwrap();
        counts.entry(kind).or_insert([0; 3])[k] += 1;
    }
    println!("item\tunchanged\tmaskfit_only\trelief_only\tjoined_changes");
    for (kind, [fixed, a, b]) in counts {
        println!("{kind}\t{fixed}\t{a}\t{b}\t{}", a + b);
    }
}

#[test]
fn valid() {
    assert_eq!(owner("a", "a", "a", "a"), 0);
    assert_eq!(owner("a", "b", "a", "b"), 1);
    assert_eq!(owner("a", "a", "b", "b"), 2);
}
#[test]
#[should_panic]
fn overlap_even_if_identical() {
    owner("a", "b", "b", "b");
}
#[test]
#[should_panic]
fn missing_relief() {
    owner("a", "a", "b", "a");
}
#[test]
#[should_panic]
fn unrequested_change() {
    owner("a", "a", "a", "b");
}
