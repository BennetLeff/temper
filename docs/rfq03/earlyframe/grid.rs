// Times are in microseconds. Products with a clock
// scale use hundredths of a microsecond to avoid rounding near boundaries.
type Pair = (i32, i32);
fn up(us100: i32) -> i32 {
    10 * ((us100 + 999) / 1000)
}
fn down(us100: i32) -> i32 {
    10 * us100.div_euclid(1000)
}
fn interval(us: i32, start_late: i32, end_late: i32) -> Pair {
    (
        down(99 * us - 100 * start_late),
        up(101 * us + 100 * end_late),
    )
}
fn pairs(rise: i32, fall: i32) -> Vec<Pair> {
    // A phase >690 us already exceeds the sampled maximum at nominal speed.
    let fits = |(lo, hi): Pair| lo >= 140 && hi <= 690;
    let mut result = Vec::new();
    for high in (10..=690).step_by(10) {
        if !fits(interval(high, rise, fall)) {
            continue;
        }
        for low in (10..=690).step_by(10) {
            if fits(interval(low, fall, rise)) {
                result.push((high, low));
            }
        }
    }
    result
}
type Trial = [i32; 4];
fn search(extra: i32, rise_gate: i32, fall_gate: i32) -> (usize, usize, i32, Vec<Trial>) {
    let rise = 180 + extra;
    let pairs = pairs(rise, 50 + extra);
    let (mut long, mut short, mut best) = (0, 0, 0);
    let mut fits = vec![];
    for &(a, b) in &pairs {
        let x = interval(a + b, rise, rise);
        for &(c, d) in &pairs {
            let p = a + b + c + d;
            // 50 us to PERMIT, 50 us to qualify and 30 us common to all edges.
            if up(101 * p + 100 * (130 + rise)) > rise_gate || 99 * (p + a) <= 200900 {
                continue;
            }
            if up(101 * (p + a) + 100 * (180 + extra)) > fall_gate {
                continue;
            }
            let y = interval(c + d, rise, rise);
            let gap = (x.0 - y.1).max(y.0 - x.1);
            if gap <= 0 {
                continue;
            }
            if x.0 > y.1 {
                long += 1;
            } else {
                short += 1;
            }
            if gap > best {
                fits.clear();
                best = gap;
            }
            if gap == best {
                fits.push([a, b, c, d]);
            }
        }
    }
    (long, short, best, fits)
}
fn peak(t: Trial) -> i32 {
    t.into_iter()
        .enumerate()
        .map(|(i, width)| up(101 * width + if i % 2 == 0 { 5400 } else { 18400 }))
        .max()
        .unwrap()
}
fn main() {
    let prepared = 2000 - 72 - 48 - 10;
    assert_eq!(prepared, 1870);
    let (long, short, best, fits) = search(4, prepared, 2350);
    assert_eq!((long, short, best, fits.len()), (606, 0, 90, 10));
    let next_fall = |t: &&Trial| t.iter().sum::<i32>() + t[0];
    let &selected = fits.iter().max_by_key(next_fall).unwrap();
    let &fast = fits.iter().min_by_key(|t| peak(**t)).unwrap();
    println!("Grid with rise by 1870 and fall by 2350 us: {long} long-first, {short} short-first. Best gap {best} us at {} schedules.",fits.len());
    println!("Ties {fits:?}.");
    println!(
        "Smallest maximum width among ties: {} us at {fast:?}.",
        peak(fast)
    );
    println!(
        "Latest minimum fall among ties: {selected:?}, maximum width {} us.",
        peak(selected)
    );
    assert_eq!(selected, [600, 410, 330, 200]);
    assert_eq!(peak(selected), 660);
    let (_, _, previous, _) = search(4, 1930, 2390);
    assert_eq!(previous, 150);
    let [a, b, c, d] = selected;
    let period = a + b + c + d;
    let next = 99 * (period + a);
    let latest = 101 * period + 31400;
    assert_eq!((next, latest), (211860, 186940));
    println!(
        "Latest rise {}.{:02}, earliest next fall {}.{:02} us.",
        latest / 100,
        latest % 100,
        next / 100,
        next % 100
    );
    assert_eq!(interval(a, 184, 54), (410, 660));
    assert_eq!(interval(b, 54, 184), (350, 600));
    assert_eq!(interval(c, 184, 54), (140, 390));
    assert_eq!(interval(d, 54, 184), (140, 390));
    assert_eq!(interval(a + b, 184, 184), (810, 1210));
    assert_eq!(interval(c + d, 184, 184), (340, 720));
    let offsets = [0, a, a + b, a + b + c, period, period + a];
    let last = std::array::from_fn::<_, 6, _>(|i| {
        up(101 * offsets[i] + if i % 2 == 0 { 31400 } else { 18400 })
    });
    let early = offsets.map(|t| up(99 * t).max(10));
    assert_eq!(early, [10, 600, 1000, 1330, 1530, 2120]);
    assert_eq!(last, [320, 790, 1340, 1540, 1870, 2350]);
    let common = std::array::from_fn::<_, 6, _>(|i| {
        last[i] * 100 - 101 * offsets[i] - if i % 2 == 0 { 28400 } else { 15400 }
    });
    println!("Common delay ceiling from each fixed edge gate in 0.01 us: {common:?}.");
    assert_eq!(common, [3600, 3000, 3590, 3260, 3060, 3460]);
    assert_eq!(up(101 * (period + a) + 15000), 2320);
    assert_eq!(up(101 * period + 31500), 1880);
    // Elapsed time over full periods, using two post-startup rising edges.
    // This is a diagnostic bound, not part of either implemented observer.
    let separates = |n| interval(1540 * n, 184, 184).1 < interval(1600 * n, 184, 184).0;
    let n = (1..=100).find(|&n| separates(n)).unwrap();
    assert_eq!(n, 14);
    println!(
        "First disjoint elapsed-time bound after {n} full periods: {} vs {} us.",
        interval(1540 * n, 184, 184).1,
        interval(1600 * n, 184, 184).0
    );
}
