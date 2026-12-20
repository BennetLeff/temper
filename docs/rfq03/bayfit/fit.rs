// Keep the transforms and decisions here. The STEP reader only runs OCP queries.
use std::{
    collections::BTreeMap,
    env, fs,
    io::{BufRead, BufReader, Write},
    process::{Command, Stdio},
};
type Box3 = [f64; 6];
type Pose = [f64; 3];
const POWER: Pose = [-141., 236., 26.];
const ZERO: Pose = [0.; 3];
fn shift(b: Box3, p: Pose) -> Box3 {
    std::array::from_fn(|i| b[i] + p[i % 3])
}
fn overlap(a: Box3, b: Box3) -> bool {
    (0..3).all(|i| a[i] < b[i + 3] + 1e-5 && b[i] < a[i + 3] + 1e-5)
}
fn numbers<const N: usize>(s: &str) -> [f64; N] {
    let v: Vec<f64> = s.split_whitespace().map(|x| x.parse().unwrap()).collect();
    assert!(v.iter().all(|x| x.is_finite()));
    v.try_into().unwrap()
}
fn main() {
    let mut args = env::args().skip(1);
    let mut child = Command::new(args.next().unwrap())
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .spawn()
        .unwrap();
    let mut rx = BufReader::new(child.stdout.take().unwrap())
        .lines()
        .map(Result::unwrap);
    let mut tx = child.stdin.take().unwrap();
    let mut boxes = BTreeMap::<String, Box3>::new();
    loop {
        let line = rx.next().unwrap();
        if line == "ready" {
            break;
        }
        let (name, b) = line.split_once(' ').unwrap();
        assert!(boxes.insert(name.into(), numbers(b)).is_none());
    }
    let pcb = shift(boxes["power/PCB"], POWER);
    assert_eq!(pcb, [-141., 46., 26., 149., 236., 27.493]);
    assert_eq!(boxes["ctrl/PCB"], [20., -96., 0., 226., -20., 1.51]);
    assert_eq!(boxes.keys().filter(|k| k.starts_with("ctrl/")).count(), 344);
    let placed = fs::read_to_string("placed").unwrap();
    let stud = fs::read_to_string("supports").unwrap();
    let mut supports = vec![];
    for row in stud.lines() {
        let (name, bb) = row.split_once(' ').unwrap();
        let [x, y, _, u, v, z] = numbers(bb);
        if let Some(h) = name.strip_prefix("electronics_native21_standoff_") {
            let pad = format!("P - {h}.- X ");
            let [a, b, dx, dy, _] =
                numbers(placed.lines().find_map(|r| r.strip_prefix(&pad)).unwrap());
            assert_eq!(
                [a + POWER[0], POWER[1] - b, POWER[2], dx, dy],
                [(x + u) / 2., (y + v) / 2., z, 3.2, 3.2]
            );
        } else {
            supports.push(((x + u) / 2., (y + v) / 2.));
        }
    }
    let holes = fs::read_to_string("holes").unwrap();
    assert_eq!(
        (stud.lines().count(), supports.len(), holes.lines().count()),
        (13, 6, 6)
    );
    for row in holes.lines() {
        let [x, y, r] = numbers(row);
        assert_eq!(r, 2.);
        let i = supports
            .iter()
            .position(|&p| p == (x - 58., 110. - y))
            .unwrap();
        supports.remove(i);
    }
    println!("pose\tfirst\tsecond\tgap_mm\tcommon_mm3");
    let mut check = |label: &str, a: &str, b: &str, p: Pose| {
        writeln!(
            tx,
            "{a} {} {} {} {b} {} {} {}",
            POWER[0], POWER[1], POWER[2], p[0], p[1], p[2]
        )
        .unwrap();
        let [gap, volume] = numbers(&rx.next().unwrap());
        assert!(gap >= 0. && volume >= -1e-7);
        println!("{label}\t{a}\t{b}\t{gap:.5}\t{volume:.5}");
        (gap, volume)
    };
    let barrier = "electronics_J13_barrier";
    assert!(check("fixed", "power/PCB", barrier, ZERO).1 > 150.);
    // Negative control away from the board, and the blower body as an independent check.
    assert!(check("control", "power/PCB", barrier, [0., 0., 60.]).0 > 30.);
    assert!(
        check(
            "fixed",
            "power/PCB",
            "electronics_blower_Delta_BFB1012VH",
            ZERO
        )
        .0 > 63.
    );
    for (label, y) in [("original", 110.), ("forward", 107.5)] {
        let ctrl = [-58., y, 23.];
        let mut hits = vec![];
        for (n, bb) in boxes.iter().filter(|(k, _)| k.starts_with("ctrl/")) {
            let b = shift(*bb, ctrl);
            if overlap(pcb, b) && check(label, "power/PCB", n, ctrl).1 > 1e-5 {
                hits.push(n.as_str());
            }
            if overlap(shift(boxes["power/U70"], POWER), b) {
                check(label, "power/U70", n, ctrl);
            }
        }
        assert!(hits.contains(&"ctrl/J13") && hits.contains(&"ctrl/J4"));
        eprintln!("{label}: {} R8-VIA parts intersect power PCB", hits.len());
    }
    drop(tx);
    assert!(child.wait().unwrap().success());
}
