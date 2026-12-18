// Millimetres in KiCad, whole micrometres in the contour definition.
pub fn outline(i: usize) -> Vec<(i64, i64)> {
    let (col, row) = (i / 3, i % 3);
    let (u, v, p, q) = match (col == 1, row == 1) {
        (false, false) => (114, 201, 69, 245),
        (true, false) => (145, 260, 150, 300),
        (false, true) => (152, 262, 220, 398),
        (true, true) => (180, 324, 254, 432),
    };
    let (l, r, t, b) = (
        if col == 0 { -461 } else { -495 },
        if col == 2 { 461 } else { 495 },
        if row == 0 { -396 } else { -495 },
        if row == 2 { 396 } else { 495 },
    );
    let mut pts = vec![(l, t)];
    if row > 0 {
        pts.extend([(-q, t), (-p, -396), (p, -396), (q, t)]);
    }
    pts.push((r, t));
    if col < 2 {
        pts.extend([(r, -v), (461, -u), (461, u), (r, v)]);
    }
    pts.push((r, b));
    if row < 2 {
        pts.extend([(q, b), (p, 396), (-p, 396), (-q, b)]);
    }
    pts.push((l, b));
    if col > 0 {
        pts.extend([(l, v), (-461, u), (-461, -u), (l, -v)]);
    }
    pts
}
