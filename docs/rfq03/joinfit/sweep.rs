// The U91 plug envelope is the union of all poses over a straight +Z lift.
// All dimensions remain integer micrometres until requested by OpenCascade.
fn main() {
    println!("header");
    let base = 24510 + 9800 - 7750;
    let height = 7750 + 30000;
    for (name, e) in [
        ("lift", 0),
        ("expanded", 500),
        ("plus600", 600),
        ("plus610", 610),
    ] {
        let [z, w, d, h] = [base - e, 9800 + 2 * e, 5700 + 2 * e, height + 2 * e]
            .map(|value| f64::from(value) / 1000.);
        println!("{name} {z} {w:?} {d} {h}");
    }
}
