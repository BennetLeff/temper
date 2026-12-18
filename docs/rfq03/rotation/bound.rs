//! Continuous rotation coverage and rigid-pose counterexamples on the U168 STEP.
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::process::{ChildStdin, ChildStdout, Command, Stdio};

const GUARD: f64 = 0.000001; // U123 numerical allowance, mm

struct Reader {
    send: ChildStdin,
    recv: BufReader<ChildStdout>,
}

struct Body<'a> {
    name: &'a str,
    radius: f64,
    edge: f64,
}

impl Reader {
    fn read<const N: usize>(&mut self) -> [f64; N] {
        let mut line = String::new();
        self.recv.read_line(&mut line).unwrap();
        let row: [f64; N] = line
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect::<Vec<_>>()
            .try_into()
            .unwrap();
        assert!(row.iter().all(|x| x.is_finite()));
        row
    }

    fn gap(&mut self, pair: [&Body; 2], [a, b]: [f64; 2], dy: f64) -> f64 {
        writeln!(self.send, "{} {} {a} {b} {dy}", pair[0].name, pair[1].name).unwrap();
        let [gap, x, y, z, u, v, w] = self.read();
        assert!(gap > 0. && ((x - u).hypot(y - v).hypot(z - w) - gap).abs() < GUARD);
        gap
    }

    // Split the angular interval contributing the larger arc until every
    // retained rectangle bounds the full range above the requested floor.
    fn cover(&mut self, pair: [&Body; 2], angle: f64, floor: f64) -> (usize, f64) {
        let mut todo = vec![([0., 0.], [angle, angle])];
        let mut worst = f64::INFINITY;
        let mut leaves = 0;
        while let Some((center, mut half)) = todo.pop() {
            let d = self.gap(pair, center, 0.);
            let arc = [0, 1].map(|i| pair[i].radius * half[i].to_radians());
            let lower = d - arc[0] - arc[1] - GUARD;
            if lower >= floor {
                worst = worst.min(lower);
                leaves += 1;
                continue;
            }
            let axis = usize::from(arc[1] > arc[0]);
            assert!(
                d > floor + GUARD && half[axis] > 1e-8 && leaves < 5000,
                "{} {} {angle} {center:?} {d} target {floor}",
                pair[0].name,
                pair[1].name
            );
            half[axis] *= 0.5;
            for sign in [-1., 1.] {
                let mut sub = center;
                sub[axis] += sign * half[axis];
                todo.push((sub, half));
            }
        }
        (leaves, worst)
    }
}

fn main() {
    let mut args = std::env::args().skip(1);
    let mut child = Command::new(args.next().unwrap())
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut rd = Reader {
        send: child.stdin.take().unwrap(),
        recv: BufReader::new(child.stdout.take().unwrap()),
    };
    let anchors = fs::read_to_string("anchors").unwrap();
    let mut bodies = Vec::new();
    let mut pivots = String::from("ref\tx_mm\ty_mm\tnominal_deg\tradius_bound_mm\n");
    for row in anchors.lines() {
        let c: Vec<_> = row.split_whitespace().collect();
        let x = c[1].parse::<f64>().unwrap() / 1e6;
        let y = c[2].parse::<f64>().unwrap() / 1e6;
        let [l, t, _, r, b, _] = rd.read();
        assert!(l < x && x < r && t < -y && -y < b);
        let radius = (x - l).max(r - x).hypot((-y - t).max(b + y)) + GUARD;
        pivots += &format!("{}\t{x:.6}\t{y:.6}\t{}\t{radius:.9}\n", c[0], c[3]);
        bodies.push(Body {
            name: c[0],
            radius,
            edge: -b - 20.,
        });
    }
    assert_eq!(
        bodies.iter().map(|p| p.name).collect::<Vec<_>>(),
        ["C42", "C43", "C44", "C45", "D2", "D3", "D4", "D5", "J3"]
    );
    fs::write("pivots.tsv", pivots).unwrap();
    let mut results = String::from("angle_deg\tpart\tother\tleaves\tlower_mm\n");
    let mut examples = String::from("D3_deg\tJ3_deg\tD3_dy_mm\tJ3_dy_mm\tgap_mm\n");
    let pair = [&bodies[5], &bodies[8]];
    for a in [0., 0.109, 0.110, 0.120, 0.250, 0.500, 1.] {
        let gap = rd.gap(pair, [a, -a], -0.1);
        assert!(if a < 0.110 {
            gap > 1. + GUARD
        } else {
            gap + GUARD < 1.
        });
        examples += &format!("{a:.3}\t{:.3}\t-0.100\t0.100\t{gap:.9}\n", -a);
    }
    fs::write("witnesses.tsv", examples).unwrap();
    println!("angle_deg\tcomparisons\tleaves\tlower_mm\tlower_at_100_mm\tsufficient_each_mm\tfailed_each_mm\twitness_part\twitness_gap_mm");
    for (a, target) in [
        (0.109_f64, 0.100),
        (0.250, 0.093),
        (0.500, 0.082),
        (1., 0.057),
    ] {
        let floor = 1. + 2. * target + 0.000030;
        let mut lower = f64::INFINITY;
        let (mut pairs, mut count) = (0, 0);
        for (i, p) in bodies[..8].iter().enumerate() {
            let edge = p.edge - p.radius * a.to_radians() - GUARD;
            results += &format!("{a:.3}\t{}\tedge\t1\t{edge:.9}\n", p.name);
            lower = lower.min(edge);
            count += 1;
            pairs += 1;
            for q in &bodies[i + 1..] {
                let (n, d) = rd.cover([p, q], a, floor);
                results += &format!("{a:.3}\t{}\t{}\t{n}\t{d:.9}\n", p.name, q.name);
                lower = lower.min(d);
                count += n;
                pairs += 1;
            }
        }
        assert!(pairs == 44 && lower > floor);
        // One more micrometre on each side. At one degree C44 turns
        // with J3 and moves down the board toward it.
        let failed = target + 0.001;
        let (part, beta, dy) = if a == 1. {
            (2, a, failed)
        } else {
            (5, -a, -failed)
        };
        let witness = rd.gap([&bodies[part], &bodies[8]], [a, beta], dy);
        assert!(witness + GUARD < 1., "{a}: {witness}");
        println!(
            "{a:.3}\t{pairs}\t{count}\t{lower:.9}\t{:.9}\t{target:.3}\t{failed:.3}\t{}\t{witness:.9}",
            lower - 0.2, bodies[part].name
        );
    }
    drop(rd);
    assert!(child.wait().unwrap().success());
    fs::write("coverage.tsv", results).unwrap();
}
