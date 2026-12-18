mod circuit;

// Retain the exact stimulus and extrema checks used for U680–684.
// Only the earlier main and its private test cases are unused here.
#[allow(dead_code)]
mod u684 {
    include!("../dualveto/traces.rs");
    pub(super) mod suite {
        include!("suite.rs");
    }
}
fn main() {
    assert!(matches!(
        std::env::args().nth(1).as_deref(),
        Some("--coarse" | "--fine")
    ));
    assert!(
        !std::path::Path::new("runner.rs").exists(),
        "run in a scratch directory"
    );
    u684::suite::run();
}
