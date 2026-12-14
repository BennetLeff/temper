//! Offline stock reconciliation for the pinned RFQ. This does not allocate inventory.
use std::collections::{BTreeMap, BTreeSet};

type Rows<'a> = Vec<Vec<&'a str>>;
const REQ: &str = include_str!("requirements.tsv");
const STOCK: &str = include_str!("jlc.tsv");
const PRIOR: &str = include_str!("previous.tsv");

fn rows(s: &str, n: usize) -> Rows<'_> {
    s.lines()
        .skip(1)
        .map(|l| {
            let f: Vec<_> = l.split('\t').collect();
            assert_eq!(f.len(), n);
            f
        })
        .collect()
}
fn num(s: &str) -> u32 {
    s.parse().unwrap()
}
fn reconcile(stock: &str) -> String {
    let mut catalog = BTreeMap::new();
    let mut daily = BTreeSet::new();
    let mut live = BTreeSet::new();
    for r in rows(stock, 8) {
        let id = r[2];
        let direct = match r[0] {
            "live" => {
                live.insert(id);
                true
            }
            "daily" | "daily_missing" => {
                assert_eq!(r[1], id);
                assert!(daily.insert(id));
                if r[0] == "daily_missing" {
                    assert_eq!(r[6], "-");
                    continue;
                }
                false
            }
            _ => panic!("unknown stock method"),
        };
        // Only the two recorded dates and their UTC encodings are accepted.
        let date = r[7];
        assert!(date.starts_with(if direct {
            "2026-12-14T05:01:"
        } else {
            "2026-12-13T11:52:"
        }));
        let record = (r[3], r[4], num(r[6]), direct, date);
        let selected = catalog.entry(id).or_insert(record);
        assert_eq!(
            (record.0, record.1),
            (selected.0, selected.1),
            "stock identity {id}"
        );
        if (direct, date) == (selected.3, selected.4) {
            assert_eq!(record.2, selected.2, "conflict {id}");
        }
        if (direct, date) > (selected.3, selected.4) {
            *selected = record;
        }
    }
    let mut need = BTreeMap::new();
    let mut jobs = BTreeMap::new();
    let mut seen = BTreeSet::new();
    let mut faces = 0;
    let mut job_codes = BTreeSet::new();
    for r in rows(REQ, 17) {
        let (job, id) = (r[0], r[1]);
        assert!(job_codes.insert((job, id)));
        let count = match job {
            "r8" => 3,
            "ui" => 2,
            "tab" => 4,
            _ => panic!("unexpected job"),
        };
        assert_eq!(count, num(r[6]));
        let mut tally = 0;
        for component in r[5].split(',') {
            assert!(!component.is_empty() && seen.insert((job, component)));
            tally += count;
        }
        assert_eq!(tally, num(r[7]));
        assert_eq!(num(r[8]) + num(r[9]), tally);
        for i in [8, 9] {
            let populated = num(r[i]) > 0;
            assert_eq!(r[i + 2], if populated { "?" } else { "-" });
            if populated {
                faces += 1;
            }
        }
        assert_eq!(&r[12..], &["-"; 5]);
        assert_eq!(
            (catalog[id].0, catalog[id].1),
            (r[4], r[2]),
            "RFQ identity {id}"
        );
        *need.entry(id).or_insert(0u32) += tally;
        *jobs.entry(job).or_insert(0u32) += tally;
    }
    assert_eq!(
        jobs,
        BTreeMap::from([("r8", 1029), ("ui", 94), ("tab", 24)])
    );
    assert_eq!(
        (seen.len(), job_codes.len(), need.len(), faces),
        (396, 119, 110, 124)
    );
    assert_eq!(daily, need.keys().copied().collect());
    let mut prior = BTreeMap::new();
    for r in rows(PRIOR, 5) {
        assert_eq!((catalog[r[0]].0, catalog[r[0]].1), (r[1], r[2]));
        assert!(live.contains(r[0]));
        assert!(prior.insert(r[0], r[3]).is_none());
    }
    assert_eq!(prior.len(), 9);
    let mut out = String::from(
        "Code\tModel\tFitted_min\tStock\tBefore_loss_balance\tMethod\tObserved_UTC\tU26_stock\n",
    );
    for (id, qty) in need {
        let (model, _, value, direct, date) = catalog[id];
        let balance = i64::from(value) - i64::from(qty);
        let method = if direct { "live" } else { "daily" };
        let before = prior.get(id).copied().unwrap_or("-");
        out.push_str(&format!(
            "{id}\t{model}\t{qty}\t{value}\t{balance}\t{method}\t{date}\t{before}\n"
        ));
    }
    out
}
fn main() {
    print!("{}", reconcile(STOCK));
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn old_positive_count_cannot_mask_empty_live_check() {
        let reversed = std::iter::once(STOCK.lines().next().unwrap())
            .chain(STOCK.lines().skip(1).collect::<Vec<_>>().into_iter().rev())
            .collect::<Vec<_>>()
            .join("\n");
        let report = reconcile(&reversed);
        assert_eq!(report, reconcile(STOCK));
        let short: Vec<_> = rows(&report, 8)
            .into_iter()
            .filter(|r| r[4].starts_with('-'))
            .map(|r| (r[0], r[2], r[3], r[7]))
            .collect();
        assert_eq!(
            short,
            [("C495329", "3", "0", "10"), ("C702191", "3", "0", "0")]
        );
    }
    #[test]
    #[should_panic]
    fn lost_live_row_is_not_zero_or_a_daily_fallback() {
        reconcile(
            &STOCK
                .lines()
                .filter(|s| !s.starts_with("live\t") || !s.contains("\tC702191\t"))
                .collect::<Vec<_>>()
                .join("\n"),
        );
    }
    #[test]
    #[should_panic(expected = "RFQ identity")]
    fn different_watchdog_is_rejected() {
        reconcile(&STOCK.replace("TPS3823A-33DBVR\t", "TPS3823-33DBVR\t"));
    }
    #[test]
    fn shared_references_must_be_summed() {
        let report = reconcile(STOCK);
        let r = rows(REQ, 17);
        let mut shared = 0;
        for item in rows(&report, 8) {
            let contributors: Vec<_> = r.iter().filter(|x| x[1] == item[0]).collect();
            if contributors.len() > 1 {
                shared += 1;
                assert_eq!(
                    num(item[2]),
                    contributors.iter().map(|x| num(x[7])).sum::<u32>()
                );
            }
        }
        assert!(shared > 0);
    }
}
