//! Follow the D33 negative-rail test, with U858 resistor values and the candidate C6.
use std::{
    collections::{BTreeMap, BTreeSet},
    env,
    fmt::Write,
    fs,
    process::Command,
    sync::atomic::{AtomicUsize, Ordering},
};
const HEADER:&str="id\tbulk_uF\tlocal_uF\tseries_ohm\tgm\tp1\tp2\tbanks\tspan_V\thot_mA\tleak_uA_per_bank\tf_Hz\tstep_ns\twindow_max_V\tglobal_max_V\tmin_V\tshunt_min_A\tshunt_max_A\tbulk_min_V\tbulk_max_V\tbranch_rms_A";
#[derive(Copy, Clone)]
struct Case {
    id: usize,
    bulk: f64,
    local: f64,
    r: f64,
    gm: f64,
    p1: f64,
    p2: f64,
    n: f64,
    span: f64,
    hot: f64,
    hz: usize,
}
fn cases() -> Vec<Case> {
    let mut jobs = vec![];
    for i in 0..256 {
        let select = |k: usize, a: f64, b: f64| if i & (1usize << k) == 0 { a } else { b };
        let n = select(0, 1., 2.);
        for (span, hot) in [(15.5, 0.), (19., 30.)] {
            if hot > 0. && n == 1. {
                continue;
            }
            for hz in [33000, 60000, 80000] {
                jobs.push(Case {
                    id: jobs.len(),
                    bulk: select(6, 140.8, 316.8),
                    local: select(5, 10., 24.),
                    r: select(4, 0.67, 1.1),
                    gm: select(3, 2., 8.),
                    p1: select(2, 0.5, 2.),
                    p2: select(1, 0.5, 2.),
                    n,
                    span,
                    hot,
                    hz,
                });
            }
        }
    }
    assert_eq!(jobs.len(), 1152);
    jobs
}
fn deck(c: Case, step: usize) -> String {
    let Case {
        bulk,
        local,
        r,
        gm,
        p1,
        p2,
        n,
        span,
        hot,
        hz,
        ..
    } = c;
    let period = 1. / hz as f64;
    let start = 1e-5 + period / 2.;
    let amp = 8. * n;
    format!(
        r#"Temper Bench 1 negative split, one or two identical reservoir banks
.include models/rail-1.2188-{gm}-{p1}-{p2}.lib
Vspan raw n {span}
Ispan p n {load}
Rsp raw p 1
Cspan p n {span_c}u
Rbleed p 0 {feed}
Rtop 0 fb 6193.8
Rbot fb n 10010
Rmonitoruv 0 n 14420
Rmonitorov 0 n 17680
Rhold 0 n {gate}
Ipolymer 0 n {leak}u
Ihot p 0 {hot}m
Xsh n cath fb TLVH431
Vsense 0 cath 0
Lbulk n be {bl}n
Rbulk be bc {br}
Cbulk bc 0 {bc}u
Llocal n le {ll}n
Rlocal le lc {lr}
Clocal lc 0 {lc}u
Lmid n me {ll}n
Rmid me mc {mr}
Cmid mc 0 {mc}u
Lhf n he {hl}n
Rhf he hc {hr}
Chf hc 0 {hc}u
Ipull p 0 PULSE(0 {amp} 10u 5n 5n 87.5n {period})
Idump 0 n PULSE(0 {amp} {start} 5n 5n 87.5n {period})
.options method=gear reltol=1e-3 abstol=1e-9 vntol=1e-6 itl4=1000 gmin=1e-10
.save v(n) v(bc) i(Vsense) i(Lbulk)
.tran 5n 4m 0 {step}n
.control
run
let phase = time-{start}-floor((time-{start})/{period})*{period}
let partner = (v(n)+10)*(phase ge 391n)*(phase le 1.248u)*(time gt {start})-10
let voltage = -v(bc)
let branch = i(Lbulk)/{n}
meas tran win MAX partner
meas tran vmax MAX v(n) from=10u to=4m
meas tran vmin MIN v(n) from=10u to=4m
meas tran imin MIN i(Vsense) from=10u to=4m
meas tran imax MAX i(Vsense) from=10u to=4m
meas tran cmin MIN voltage from=10u to=4m
meas tran cmax MAX voltage from=10u to=4m
meas tran arms RMS branch from=10u to=4m
quit
.endc
.end
"#,
        load = 0.014 + 0.0044 * n,
        span_c = 10. * n,
        feed = 4990. / n,
        gate = 10000. / n,
        leak = leakage(c) * n,
        bl = 10. / n,
        br = r / n,
        bc = bulk * n,
        ll = 0.5 / n,
        lr = 0.04 / n,
        lc = local * n,
        mr = 0.1 / n,
        mc = local * n / 10.,
        hl = 0.1 / n,
        hr = 0.05 / n,
        hc = 0.32 * n
    )
}
fn run(c: Case, step: usize) -> [f64; 8] {
    let f = format!("rail-{}-{step}.cir", c.id);
    fs::write(&f, deck(c, step)).unwrap();
    let q = Command::new("ngspice").args(["-b", &f]).output().unwrap();
    let log = format!(
        "{}\n{}",
        String::from_utf8_lossy(&q.stdout),
        String::from_utf8_lossy(&q.stderr)
    );
    assert!(
        q.status.success()
            && !["aborted", "failed", "timestep too small", "error:"]
                .iter()
                .any(|w| log.to_lowercase().contains(w)),
        "{f} {log}"
    );
    let mut hits = BTreeMap::new();
    for l in log.lines() {
        if let Some((k, v)) = l.split_once('=') {
            if let Some(x) = v
                .split_whitespace()
                .next()
                .and_then(|s| s.parse::<f64>().ok())
            {
                hits.insert(k.trim(), x);
            }
        }
    }
    let out = [
        "win", "vmax", "vmin", "imin", "imax", "cmin", "cmax", "arms",
    ]
    .map(|k| *hits.get(k).unwrap_or_else(|| panic!("{f} {k} {log}")));
    fs::remove_file(f).unwrap();
    out
}
fn leakage(c: Case) -> f64 {
    if c.id < 576 {
        0.
    } else {
        704.
    }
}
fn prefix(c: Case, step: usize) -> String {
    let leak = leakage(c);
    let Case {
        id,
        bulk,
        local,
        r,
        gm,
        p1,
        p2,
        n,
        span,
        hot,
        hz,
    } = c;
    format!(
        "{id}\t{bulk}\t{local}\t{r}\t{gm}\t{p1}\t{p2}\t{n}\t{span}\t{hot}\t{leak}\t{hz}\t{step}"
    )
}
fn sweep(jobs: &[Case], step: usize, live: bool, path: &str) -> Vec<[f64; 8]> {
    let mut data = vec![];
    if live {
        let next = AtomicUsize::new(0);
        let (tx, rx) = std::sync::mpsc::channel();
        std::thread::scope(|s| {
            for _ in 0..4 {
                let tx = tx.clone();
                let next = &next;
                s.spawn(move || loop {
                    let i = next.fetch_add(1, Ordering::SeqCst);
                    if i >= jobs.len() {
                        break;
                    }
                    tx.send((i, run(jobs[i], step))).unwrap();
                    if i % 64 == 0 {
                        eprintln!("step {step} ns job {i}");
                    }
                });
            }
        });
        drop(tx);
        let results: BTreeMap<_, _> = rx.into_iter().collect();
        let mut t = format!("{HEADER}\n");
        for (i, c) in jobs.iter().enumerate() {
            t += &prefix(*c, step);
            for x in results[&i] {
                write!(t, "\t{x:e}").unwrap()
            }
            t.push('\n');
        }
        fs::write(path, t).unwrap();
    }
    let raw = fs::read_to_string(path).unwrap();
    let mut lines = raw.lines();
    assert_eq!(lines.next(), Some(HEADER));
    for &c in jobs {
        let l = lines
            .next()
            .unwrap()
            .strip_prefix(&(prefix(c, step) + "\t"))
            .expect("rail case drift");
        let a: [f64; 8] = l
            .split('\t')
            .map(|x| x.parse().unwrap())
            .collect::<Vec<_>>()
            .try_into()
            .unwrap();
        assert!(
            a.iter().all(|v| v.is_finite())
                && a[0] <= a[1] + 1e-5
                && a[2] < a[0]
                && a[3] < a[4]
                && a[5] < a[6]
                && a[7] > 0.,
            "invalid result {l}"
        );
        data.push(a);
    }
    assert!(lines.next().is_none());
    data
}
fn main() {
    let jobs = cases();
    let mode = env::args().nth(1).unwrap();
    if mode == "probe" {
        println!("{:?}", run(jobs[0], 40));
        return;
    }
    assert!(mode == "live" || mode == "saved");
    let data = sweep(&jobs, 40, mode == "live", "periodic.tsv");
    let mut pick = BTreeSet::new();
    for hot in [0., 30.] {
        for k in [0, 1, 2, 3, 4, 5, 6, 7] {
            let sign = if [2, 3, 5].contains(&k) { -1. } else { 1. };
            let i = (0..jobs.len())
                .filter(|&i| jobs[i].hot == hot)
                .max_by(|&i, &j| (data[i][k] * sign).total_cmp(&(data[j][k] * sign)))
                .unwrap();
            pick.insert(i);
        }
    }
    let selected: Vec<_> = pick.into_iter().map(|i| jobs[i]).collect();
    let fine = sweep(&selected, 5, mode == "live", "refine.tsv");
    for (name, set) in [("grid", &data), ("fine", &fine)] {
        let mut maxima = [f64::NEG_INFINITY; 8];
        let mut minima = [f64::INFINITY; 8];
        for a in set {
            for i in 0..8 {
                maxima[i] = maxima[i].max(a[i]);
                minima[i] = minima[i].min(a[i])
            }
        }
        let miss = set
            .iter()
            .filter(|a| {
                a[0] >= -1.6
                    || a[3] <= 0.
                    || a[4] >= 0.07
                    || a[5] <= 0.
                    || a[6] >= 16.
                    || a[7] >= 0.603
            })
            .count();
        println!("{name} n={} outside screen={miss}, worst window {} V, global {}..{} V, shunt {}..{} A, bulk {}..{} V, {} A rms max",set.len(),maxima[0],minima[2],maxima[1],minima[3],maxima[4],minima[5],maxima[6],maxima[7]);
        assert_eq!(miss, 0, "periodic hold");
    }
}
