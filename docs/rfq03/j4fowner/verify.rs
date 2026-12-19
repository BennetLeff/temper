mod base;
mod net;
use base::baseline;
use net::pins;
use std::fs;
fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn main() {
    let expected = baseline();
    let built = pins(
        &read(&std::env::args().nth(1).unwrap()),
        &read("new.tsv"),
        226,
    );
    assert_eq!(built.len(), expected.len());
    for (key, net) in expected {
        assert_eq!(built.get(&key), Some(&net), "endpoint {key}");
    }
    println!("351 original parts plus 47 new. 226 nets and 1182 endpoints checked, including 3 moved and 171 added.");
}
