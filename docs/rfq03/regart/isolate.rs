// Counterfactual body-only control. Keep all drill and mask inputs from
// the routed board, including the newly moved C42 mask.
fn isolate(b: &Board, obs: &mut [Obstacle]) {
    let late = (0..512).find(|&m| delayed(m) == "J10,J15").unwrap();
    let count = |items: &[Obstacle]| {
        let spans = possible_windows(b, items, true, late, 6., 0.20);
        minimum_count(f64::from(b.width), &spans)
    };
    assert_eq!(count(obs), None);
    let changed: Vec<_> = obs
        .iter_mut()
        .filter(|o| o.kind == Part && o.label == "C42 Bottom")
        .collect();
    assert_eq!(changed.len(), 1);
    let f = &mut changed.into_iter().next().unwrap().shape;
    assert!((f.x - 203.175).abs() < 1e-6 && (f.y - 21.655).abs() < 1e-6);
    f.x = 204.325;
    f.y = 21.610;
    assert_eq!(count(obs), Some(5));
    eprintln!(
        "Restoring only the C42 body recovered the 6 mm upper pattern with J10 and J15 deferred."
    );
}
