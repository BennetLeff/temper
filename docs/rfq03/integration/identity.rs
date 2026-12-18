//! Strict KiCad 10.0.4 replay for this board. Match complete unfilled objects
//! before restoring UUIDs and serialization order. Never import copper fills.
use std::{
    collections::{BTreeMap, BTreeSet},
    env, fs,
};

struct Object<'a> {
    body: &'a str,
    ids: Vec<&'a str>,
}

// One tab starts a top-level item. Deeper lines, the header and final
// closing parenthesis stay byte-for-byte attached to their own block.
fn inventory(board: &str) -> Vec<(String, Object<'_>)> {
    assert!(board.starts_with("(kicad_pcb\n") && board.ends_with(")\n"));
    assert!(!board.contains("(filled_polygon") && !board.contains("\n\t\t(fill yes\n"));
    let mut offsets = vec![0];
    offsets.extend(board.match_indices("\n\t(").map(|(i, _)| i + 1));
    offsets.push(board.len());
    let mut seen = BTreeSet::new();
    let mut result = Vec::new();
    for span in offsets.windows(2) {
        let body = &board[span[0]..span[1]];
        let mut ids = Vec::new();
        let mut key = String::new();
        for line in body.split_inclusive('\n') {
            if let Some(tail) = line.trim_start_matches('\t').strip_prefix("(uuid \"") {
                let id = tail.strip_suffix("\")\n").expect("unexpected UUID record");
                assert!(
                    id.len() == 36
                        && id
                            .bytes()
                            .enumerate()
                            .all(|(i, b)| if matches!(i, 8 | 13 | 18 | 23) {
                                b == b'-'
                            } else {
                                b.is_ascii_hexdigit()
                            })
                );
                assert!(seen.insert(id), "duplicate UUID");
                ids.push(id);
                key.push_str(&line.replace(id, "@"));
            } else {
                key.push_str(line);
            }
        }
        result.push((key, Object { body, ids }));
    }
    assert_eq!(seen.len(), 13_127);
    assert_eq!(result.len(), 5_767);
    result
}

fn main() {
    let args: Vec<_> = env::args().collect();
    assert_eq!(args.len(), 4);
    let oracle = fs::read_to_string(&args[1]).unwrap();
    let build = fs::read_to_string(&args[2]).unwrap();
    let mut by_content = BTreeMap::<_, Vec<_>>::new();
    for (key, item) in inventory(&build) {
        by_content.entry(key).or_default().push(item);
    }
    let mut out = String::new();
    for (key, prior) in inventory(&oracle) {
        let item = by_content
            .get_mut(&key)
            .and_then(Vec::pop)
            .unwrap_or_else(|| {
                panic!(
                    "unmatched source object starting at {:?}",
                    key.lines().next()
                )
            });
        assert_eq!(item.ids.len(), prior.ids.len());
        let mut tail = item.body;
        for (from, to) in item.ids.into_iter().zip(prior.ids) {
            let (prefix, rest) = tail.split_once(from).unwrap();
            out.push_str(prefix);
            out.push_str(to);
            tail = rest;
        }
        out.push_str(tail);
    }
    assert!(by_content.values().all(Vec::is_empty));
    assert!(
        out == oracle,
        "unexpected change outside UUIDs and top-level order"
    );
    fs::write(&args[3], out).unwrap();
    println!(
        "Matched 5,767 unfilled records. Restored 13,127 unique IDs and original record order."
    );
}
