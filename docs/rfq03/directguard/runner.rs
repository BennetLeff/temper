// Use the full waveform reader from the earlier two-leg race test.
#[allow(dead_code)]
mod trial {
    include!("../grantrace/race.rs");
    include!("direct.rs");
}

fn main() {
    let step = match std::env::args().nth(1).as_deref() {
        Some("coarse") => 1.,
        Some("fine") => 0.25,
        _ => panic!("choose a step"),
    };
    trial::replay(step);
}
