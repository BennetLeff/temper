// 30 ticks/ms. A 60 Hz full-wave rectifier sees a crest every 250 ticks.
const MS: i32 = 30;
const HALF: i32 = 250;
const TRAVEL: [i32; 4] = [5, 10, 20, 30];

#[derive(Clone, Copy, Debug)]
enum Arc {
    None,
    Plus2ms,
    ToZero,
}
const ARCS: [Arc; 3] = [Arc::None, Arc::Plus2ms, Arc::ToZero];

fn extinction(phase: i32, motion_ms: i32, arc: Arc) -> i32 {
    let parting = motion_ms * MS;
    parting
        + match arc {
            Arc::None => 0,
            Arc::Plus2ms => 2 * MS,
            Arc::ToZero => (-(phase + parting)).rem_euclid(HALF),
        }
}

// None denotes a persistent feed. Return BR1 feed end and first bias loss.
fn events(
    mains_lost: bool,
    bridge: Option<i32>,
    ps2: Option<i32>,
    hold_ms: i32,
) -> (Option<i32>, Option<i32>) {
    let (br, ps) = if mains_lost {
        (Some(0), Some(0))
    } else {
        (bridge, ps2)
    };
    (br, ps.map(|t| t + hold_ms * MS))
}

// Crests strictly after the command, counting a tie at feed extinction.
fn crests(phase: i32, end: i32) -> (i32, Option<i32>) {
    let offset = phase + HALF / 2;
    let n = (offset + end) / HALF - offset / HALF;
    let last = end - (offset + end) % HALF;
    (n, (last > 0).then_some(last))
}

#[derive(Default)]
struct Counts {
    cases: usize,
    early: usize,
    peak: usize,
    max_gap: i32,
}

impl Counts {
    fn sample(&mut self, (br, bias): (Option<i32>, Option<i32>), last: Option<i32>) {
        let (end, loss) = (br.unwrap(), bias.unwrap());
        self.cases += 1;
        self.early += usize::from(loss <= end);
        self.peak += usize::from(last.is_some_and(|t| loss <= t));
        self.max_gap = self.max_gap.max(end - loss);
        assert!(self.peak <= self.early);
    }
}

fn main() {
    assert_eq!(crests(125, 249), (0, None));
    assert_eq!(crests(125, 250), (1, Some(250)));
    assert_eq!(extinction(100, 5, Arc::ToZero), 150);
    assert_eq!(extinction(101, 5, Arc::ToZero), 399);
    let holds = [0, 10, 50, 200];
    let mut both = holds.map(|_| Counts::default());
    let mut thermal = holds.map(|_| Counts::default());
    println!("60 Hz, 250 phases per rectified period. All times in ms.");
    println!(
        "BR1 parting | arc assumption | feed end range | crest count | latest crest | no crest"
    );
    for travel in TRAVEL {
        for arc in ARCS {
            let mut ends = Vec::new();
            let mut peaks = Vec::new();
            let mut latest = 0;
            for phase in 0..HALF {
                let end = extinction(phase, travel, arc);
                let (n, last) = crests(phase, end);
                let reference: Vec<_> = (1..=end)
                    .filter(|t| (phase + t) % HALF == HALF / 2)
                    .collect();
                assert_eq!(
                    (n as usize, last),
                    (reference.len(), reference.last().copied())
                );
                ends.push(end);
                peaks.push(n);
                latest = latest.max(last.unwrap_or(0));

                for (i, &hold) in holds.iter().enumerate() {
                    let br = Some(end);
                    assert_eq!(events(false, br, None, hold), (br, None));
                    assert_eq!(events(false, None, br, hold), (None, Some(end + hold * MS)));
                    for bridge in [br, None] {
                        for ps2 in [br, None] {
                            let (off, bias) = events(true, bridge, ps2, hold);
                            assert_eq!((off, bias), (Some(0), Some(hold * MS)));
                            assert_eq!(crests(phase, off.unwrap()), (0, None));
                        }
                    }
                    thermal[i].sample(events(false, br, Some(0), hold), last);
                    for delay in TRAVEL {
                        for tail in ARCS {
                            let ps2 = Some(extinction(phase, delay, tail));
                            both[i].sample(events(false, br, ps2, hold), last);
                        }
                    }
                }
            }
            println!(
                "{travel:>11} | {:>14} | {:>6.2}..{:>6.2} | {}..{}         | {:>12.2} | {}",
                format!("{arc:?}"),
                ms(*ends.iter().min().unwrap()),
                ms(*ends.iter().max().unwrap()),
                peaks.iter().min().unwrap(),
                peaks.iter().max().unwrap(),
                ms(latest),
                peaks.iter().filter(|&&n| n == 0).count()
            );
        }
    }
    println!("PS2 loss scenario | hold | cases | loss <= BR1 end | loss <= last crest | max positive gap");
    for (name, rows) in [("Both commanded", both), ("PS2 AC lost at 0", thermal)] {
        for (hold, row) in holds.into_iter().zip(rows) {
            println!(
                "{name:>17} | {hold:>4} | {:>5} | {:>15} | {:>18} | {:>16.2}",
                row.cases,
                row.early,
                row.peak,
                ms(row.max_gap)
            );
        }
    }
    println!("BR1 only with intact live PS2 feed gives no modeled bias loss.");
    println!("Welded sole BR1 contact on live mains leaves crest opportunities unbounded.");
    println!("Mains lost at command ends both feeds at zero even with a weld. Bias loss then follows assumed hold.");
    println!("Illustrative event ordering only. No electrical or safety bound.");
}

fn ms(ticks: i32) -> f64 {
    f64::from(ticks) / f64::from(MS)
}
