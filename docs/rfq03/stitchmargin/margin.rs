// Reuse the pinned polygon, drill and path solver including its geometry tests.
#[allow(dead_code)]
mod geometry {
    include!("../stitchpaths/paths.rs");
    pub(super) mod margin {
        use super::*;
        include!("study.rs");
    }
}
fn main() {
    geometry::margin::run();
}
