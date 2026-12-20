// A box-only exclusion test on the exact stage15b outline. Integer nanometres.
type Box2 = [i64; 4];
const MM: i64 = 1_000_000;
fn fits(boxes: &[Box2], width: i64, height: i64, margin: i64) -> Vec<Box2> {
    let mut out = Vec::new();
    for (w, h) in [(width, height), (height, width)] {
        let w = w + 2 * margin;
        let h = h + 2 * margin;
        // Every feasible axis-aligned packing of one item admits a left/down
        // translation onto some obstacle's right edge and some obstacle's top.
        let mut xs = vec![0];
        xs.extend(boxes.iter().map(|r| r[2]));
        xs.sort();
        xs.dedup();
        for x in xs.into_iter().filter(|&x| x >= 0 && x + w <= 290 * MM) {
            let top = 140 * MM;
            let mut spans: Vec<_> = boxes
                .iter()
                .filter(|b| b[0] < x + w && x < b[2])
                .map(|b| (b[1], b[3]))
                .collect();
            spans.sort();
            let mut y = 0;
            for (lo, hi) in spans.into_iter().chain([(top, top)]) {
                if y + h <= lo.min(top) {
                    out.push([x, y, x + w, y + h]);
                }
                y = y.max(hi);
            }
        }
    }
    out
}
fn main() {
    let (mut edges, mut bodies) = (Vec::new(), Vec::new());
    for line in include_str!("../series/boxes.tsv").lines() {
        let mut v = line.split_whitespace();
        let part = v.next().unwrap();
        let b: Box2 = std::array::from_fn(|_| v.next().unwrap().parse().unwrap());
        assert!(v.next().is_none());
        if part == "edge" {
            edges.push(b)
        } else {
            assert!(b[0] < b[2] && b[1] < b[3]);
            if part != "PS2" {
                bodies.push(b);
            }
        }
    }
    assert_eq!(bodies.len(), 397);
    assert_eq!(
        edges,
        [
            [0, 0, 290, 0],
            [0, 190, 0, 0],
            [91, 140, 91, 190],
            [91, 190, 0, 190],
            [290, 0, 290, 140],
            [290, 140, 91, 140]
        ]
        .map(|b| b.map(|x| x * MM))
    );
    println!("Stage15b only. 397 other footprint boxes on both faces, 6 outline edges. Exclude the 91 x 50 mm SELV tongue.");
    for (model, width, height) in [("MPM-20", 52400, 27200), ("MPM-30", 69500, 39000)] {
        for margin in [0, 1000] {
            let free = fits(&bodies, width * 1000, height * 1000, margin * 1000);
            if let Some(a) = free.first() {
                println!("{model} + {margin} um per side: empty rectangle found at [{:.2}, {:.2}, {:.2}, {:.2}] mm.",a[0] as f64/1e6,a[1] as f64/1e6,a[2] as f64/1e6,a[3] as f64/1e6);
            } else {
                println!("{model} + {margin} um per side: no empty rectangle without redistribution in this projection.");
            }
        }
    }
    // Fewest intersected footprint boxes. Overlap count can only decrease when
    // a trailing edge passes an obstacle or increase as a leading edge meets one.
    let mut points = Vec::new();
    for line in include_str!("../series/boxes.tsv").lines() {
        let mut v = line.split_whitespace();
        let name = v.next().unwrap();
        if !matches!(name, "PS2" | "edge") {
            let b: Box2 = std::array::from_fn(|_| v.next().unwrap().parse().unwrap());
            points.push((name, b));
        }
    }
    for margin in [0, MM] {
        let mut best = usize::MAX;
        let mut witness = vec![];
        let mut corner = [0; 4];
        for (w, h) in [(69500000, 39000000), (39000000, 69500000)] {
            let (w, h) = (w + margin * 2, h + margin * 2);
            for x in std::iter::once(0).chain(bodies.iter().map(|b| b[2])) {
                if x < 0 || x + w > 290 * MM {
                    continue;
                }
                let top = 140 * MM;
                for y in std::iter::once(0).chain(bodies.iter().map(|b| b[3])) {
                    if y < 0 || y + h > top {
                        continue;
                    }
                    let overlap = |b: &Box2| b[0] < x + w && b[2] > x && b[1] < y + h && b[3] > y;
                    let count = bodies.iter().filter(|b| overlap(b)).take(best).count();
                    if count < best {
                        best = count;
                        corner = [x, y, x + w, y + h];
                        witness = points
                            .iter()
                            .filter(|(_, b)| overlap(b))
                            .map(|(id, _)| *id)
                            .collect();
                    }
                }
            }
        }
        assert_eq!(best, witness.len());
        println!(
            "MPM-30 + {} mm, minimum intersections {best}, sample bounds {:?} mm, refs {:?}.",
            margin / MM,
            corner.map(|v| v as f64 / 1e6),
            witness
        );
    }
    // Keep the original PS2 box centre x and start the body at the top of the main board.
    let nearby: Vec<_> = points
        .iter()
        .filter(|(_, b)| b[0] < 221250000 && b[2] > 151750000 && b[1] < 39000000 && b[3] > 0)
        .map(|(n, _)| *n)
        .collect();
    println!(
        "MPM-30 body at x=151.75..221.25 y=0..39 mm overlaps {nearby:?} before adding clearance."
    );
}
