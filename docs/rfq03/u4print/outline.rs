// Positions in integer micrometres relative to the nine U357 flashes.
pub fn outline(i: usize) -> Vec<(i64, i64)> {
    assert!(i < 9);
    let (col, row) = (i / 3, i % 3);
    let (x, y) = (441, 376);
    let (h, k, u, v, p, q) = match (col == 1, row == 1) {
        (false, false) => (570, 567, 198, 296, 126, 291),
        (true, false) => (519, 520, 141, 275, 112, 271),
        (false, true) => (490, 490, 199, 313, 94, 245),
        (true, true) => (490, 490, 145, 259, 168, 318),
    };
    let left = if col == 0 { -x } else { -h };
    let right = if col == 2 { x } else { h };
    let top = if row == 0 { -y } else { -k };
    let bottom = if row == 2 { y } else { k };
    let mut pts = vec![(left, top)];
    if row > 0 {
        pts.extend([(-q, top), (-p, -y), (p, -y), (q, top)]);
    }
    pts.push((right, top));
    if col < 2 {
        pts.extend([(right, -v), (x, -u), (x, u), (right, v)]);
    }
    pts.push((right, bottom));
    if row < 2 {
        pts.extend([(q, bottom), (p, y), (-p, y), (-q, bottom)]);
    }
    pts.push((left, bottom));
    if col > 0 {
        pts.extend([(left, v), (-x, u), (-x, -u), (left, -v)]);
    }
    pts
}
