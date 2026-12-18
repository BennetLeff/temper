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
fn search(extra: i32, fall_gate: i32) -> (usize, usize, i32, Vec<Trial>) {
    let rise = 180 + extra;
    let pairs = pairs(rise, 50 + extra);
    let (mut long, mut short, mut best) = (0, 0, 0);
    let mut fits = vec![];
    for &(a, b) in &pairs {
        let x = interval(a + b, rise, rise);
        for &(c, d) in &pairs {
            let p = a + b + c + d;
            // 50 us to PERMIT, 50 us to qualify and 30 us common to all edges.
            if up(101 * p + 100 * (130 + rise)) > 1980 || 99 * (p + a) <= 200900 {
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
    let (long, short, best, fits) = search(4, 2390);
    println!("Grid with fall by 2390 us: {long} long-first, {short} short-first; best gap {best} us, ties {fits:?}.");
    assert_eq!((long, short, best), (2487, 88, 150));
    assert_eq!(fits, [[570, 500, 330, 200], [580, 490, 330, 200]]);
    assert_eq!((peak(fits[0]), peak(fits[1])), (690, 680));
    let (_, _, wide, winners) = search(4, 2470);
    assert_eq!(wide, 190);
    assert_eq!(winners, [[610, 500, 330, 200], [620, 490, 330, 200]]);
    println!("Grid with fall by 2470 us: best gap {wide} us, ties {winners:?}.");
    // The tight deadline and 150 us separation cannot absorb one more
    // microsecond on both delay bounds within this grid and these screens.
    let (_, _, next_gap, _) = search(5, 2390);
    assert_eq!(next_gap, 140);
    println!("Gap with 185/55 us delays and 2390 us deadline: {next_gap} us.");
    let &[a, b, c, d] = fits.iter().min_by_key(|t| peak(**t)).unwrap();
    let period = a + b + c + d;
    let next = 99 * (period + a);
    let latest = 101 * period + 31400;
    assert_eq!((next, latest), (215820, 193000));
    println!(
        "Selected {a}/{b}/{c}/{d} us. Latest rise {}.{:02}, earliest next fall {}.{:02} us.",
        latest / 100,
        latest % 100,
        next / 100,
        next % 100
    );
    assert_eq!(interval(a, 184, 54), (390, 640));
    assert_eq!(interval(b, 54, 184), (430, 680));
    assert_eq!(interval(c, 184, 54), (140, 390));
    assert_eq!(interval(d, 54, 184), (140, 390));
    assert_eq!(interval(a + b, 184, 184), (870, 1270));
    assert_eq!(interval(c + d, 184, 184), (340, 720));
    let offsets = [0, a, a + b, a + b + c, period, period + a];
    let last = std::array::from_fn::<_, 6, _>(|i| {
        up(101 * offsets[i] + if i % 2 == 0 { 31400 } else { 18400 })
    });
    let early = offsets.map(|t| up(99 * t).max(10));
    assert_eq!(early, [10, 580, 1060, 1390, 1590, 2160]);
    assert_eq!(last, [320, 770, 1400, 1600, 1930, 2390]);
    let common = std::array::from_fn::<_, 6, _>(|i| {
        last[i] * 100 - 101 * offsets[i] - if i % 2 == 0 { 28400 } else { 15400 }
    });
    assert_eq!(common, [3600, 3020, 3530, 3200, 3000, 3420]);
    println!("Common delay ceiling from each fixed edge gate in 0.01 us: {common:?}.");
    assert_eq!(up(101 * (period + a) + 15000), 2360);
    assert_eq!(up(1680 * 101 + 31400), 2020);
    assert_eq!(99 * (1680 + 350) - 200900, 70);
    assert_eq!(up(101 * period + 28400 + 8000), 1980);
    assert_eq!(up(101 * period + 28400 + 8100), 1990);
    // Keeping 400/200 first leaves at most a 50 us interval gap.
    assert!(up(101 * 1650 + 31400) > 1980);
    assert_eq!(interval(1040, 184, 184).0 - interval(600, 184, 184).1, 50);
}
