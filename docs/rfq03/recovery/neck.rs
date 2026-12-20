// Sample the layer at 50 um and find the widest contiguous square corridor.
// Restrict the search to one high-current pour and omit extra pad copper.
use std::{collections::VecDeque, env, fs};
fn test(
    src: &str,
    net: &str,
    layer: &str,
    start: (f64, f64),
    end: (f64, f64),
    x0: f64,
    x1: f64,
    y1: f64,
) -> f64 {
    let w = ((x1 - x0) * 20.) as usize;
    let h = (y1 * 20.) as usize;
    let mut free = vec![0usize; w * h];
    for line in src.lines().filter(|r| r.starts_with("zone\t")) {
        let mut fields = line.split('\t').skip(1);
        if fields.next() != Some(net) || fields.next() != Some(layer) {
            continue;
        }
        let pts: Vec<_> = fields
            .map(|s| {
                let (x, y) = s.split_once(',').unwrap();
                (
                    x.parse::<f64>().unwrap() * 1e-6,
                    y.parse::<f64>().unwrap() * 1e-6,
                )
            })
            .collect();
        for j in 0..h {
            let y = (j as f64 + 0.5) / 20.;
            let mut crossings = vec![];
            for (&(a, b), &(c, d)) in pts.iter().zip(pts.iter().cycle().skip(1)) {
                if (b > y) != (d > y) {
                    crossings.push(a + (y - b) * (c - a) / (d - b));
                }
            }
            crossings.sort_by(f64::total_cmp);
            assert_eq!(crossings.len() % 2, 0);
            for pair in crossings.chunks_exact(2) {
                let index = |x: f64| (((x - x0) * 20. - 0.5).ceil() as usize).min(w);
                for i in index(pair[0])..index(pair[1]) {
                    free[j * w + i] = usize::MAX;
                }
            }
        }
    }
    // Chessboard distance (a square probe), clipped at window edges.
    for i in 0..w * h {
        if i % w == 0 || i % w == w - 1 || i < w || i >= w * (h - 1) {
            free[i] = 0;
            continue;
        }
        if free[i] != 0 {
            free[i] = 1 + free[i - w - 1]
                .min(free[i - w])
                .min(free[i - w + 1])
                .min(free[i - 1]);
        }
    }
    for i in (w + 1..w * (h - 1) - 1).rev() {
        free[i] = free[i].min(
            1 + free[i + w - 1]
                .min(free[i + w])
                .min(free[i + w + 1])
                .min(free[i + 1]),
        );
    }
    let index = |(x, y): (f64, f64)| ((x - x0) * 20.) as usize + (y * 20.) as usize * w;
    let connected = |size: usize| {
        let mut seen = vec![false; w * h];
        let mut todo = VecDeque::from([index(start)]);
        while let Some(i) = todo.pop_front() {
            if seen[i] || free[i] < size {
                continue;
            }
            seen[i] = true;
            if i == index(end) {
                return true;
            }
            for n in [i - 1, i + 1, i - w, i + w] {
                if !seen[n] && free[n] >= size {
                    todo.push_back(n)
                }
            }
        }
        false
    };
    let (mut l, mut r) = (0, 200);
    while r - l > 1 {
        let m = (l + r) / 2;
        if connected(m) {
            l = m
        } else {
            r = m
        }
    }
    l as f64 / 10.
}
fn main() {
    for name in env::args().skip(1) {
        let s = fs::read_to_string(&name).unwrap();
        let x = s
            .lines()
            .find(|l| l.starts_with("body\tJ10\t"))
            .unwrap()
            .split('\t')
            .nth(2)
            .unwrap()
            .parse::<f64>()
            .unwrap()
            / 1e6;
        // J10 pad bank to HV trunk. Source placed on the trunk side of the stud.
        let ret = test(
            &s,
            "hv_ret",
            "4",
            (x + 4.5, 6.5),
            (155., 30.),
            100.,
            172.,
            44.,
        );
        let neutral = test(&s, "n_filt", "0", (99., 6.), (206., 30.), 90., 220., 40.);
        println!("J10 at {x:.2} mm. HV_RET {ret:.2} mm. N_FILT {neutral:.2} mm.");
    }
}
