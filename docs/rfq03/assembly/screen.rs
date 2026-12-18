//! Registration sensitivity of plated via disks to individual exported openings.
//! Run only on the pinned stencil replay. All coordinates and thresholds in nm.
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::{self, File},
    io::Write,
};

type XY = (i64, i64);
const DRILL_R: i64 = 150_000;

#[derive(Debug, Copy, Clone)]
struct Opening<'a> {
    layer: &'a str,
    side: &'a str,
    id: &'a str,
    net: &'a str,
    at: XY,
    core: XY,
    radius: i64,
}
impl Opening<'_> {
    // Offset from the nearest point of the rectangular core to the via center.
    fn offset(self, p: XY) -> XY {
        let residual = |d: i64, h: i64| d - d.clamp(-h, h);
        (
            residual(p.0 - self.at.0, self.core.0),
            residual(p.1 - self.at.1, self.core.1),
        )
    }
    fn squared(self, p: XY) -> i64 {
        let (x, y) = self.offset(p);
        x * x + y * y
    }
    // Tangency counts. Inflate the relative translation disk for a radial sweep.
    fn touches(self, p: XY, radial: i64) -> bool {
        self.squared(p) <= (DRILL_R + self.radius + radial).pow(2)
    }
    // Inside the core a via center must reach the nearest side before
    // traversing the rounded shell. Outside it, erode the shell directly.
    fn inset(self, p: XY) -> i64 {
        (self.core.0 - (p.0 - self.at.0).abs())
            .min(self.core.1 - (p.1 - self.at.1).abs())
            .max(0)
    }
    fn always_touches(self, p: XY, radial: i64) -> bool {
        let remaining = DRILL_R + self.radius + self.inset(p) - radial;
        remaining >= 0 && self.squared(p) <= remaining.pow(2)
    }
    // Rounded for presentation only. A negative value is the translation
    // to external tangency, not a physical penetration into the substrate.
    fn gap(self, p: XY) -> f64 {
        (self.squared(p) as f64).sqrt() - (DRILL_R + self.radius + self.inset(p)) as f64
    }
}
type Vias<'a> = BTreeMap<XY, &'a str>;

// Independent coordinate check only. IPC-D-356 shortens long net names.
// These KiCad records use 0.0001 inch increments. Bound roundoff by
// half an IPC cell plus half a 1 um Excellon cell, separately on each axis.
fn ipc_check(ipc: &str, vias: &Vias, openings: &mut [Opening]) -> i64 {
    assert!(ipc.starts_with("P  CODE 00\nP  UNITS CUST 0\nP  arrayDim   N\n"));
    let mut seen = BTreeSet::new();
    let mut identified = BTreeSet::new();
    let mut largest = 0;
    for row in ipc.lines().filter(|r| r.starts_with("317")) {
        assert_eq!(row.len(), 73);
        assert_eq!((&row[41..43], &row[49..51]), ("X+", "Y-"));
        let x = row[43..49].parse::<i64>().unwrap() * 2540;
        let y = row[51..57].parse::<i64>().unwrap() * 2540;
        let delta = |(u, v): XY| (x - u).abs().max((y - v).abs());
        if &row[20..23] == "VIA" {
            assert_eq!(&row[31..41], "MD0118PA00");
            let mut found = vias
                .range((x - 1770, i64::MIN)..=(x + 1770, i64::MAX))
                .map(|(&p, _)| p)
                .filter(|&p| delta(p) <= 1770);
            let p = found.next().expect("IPC via missing from drill map");
            assert!(
                found.next().is_none() && seen.insert(p),
                "ambiguous IPC via"
            );
            largest = largest.max(delta(p));
        } else {
            // Only these two through-hole mask openings enter the radial sweep.
            let part = row[20..26].trim();
            let (id, net) = match (part, row[26..31].trim()) {
                ("J7", "-2") => ("J7.2", "v3v3"),
                ("J12", "-2") => ("J12.2", "selv_gnd"),
                _ => continue,
            };
            assert_eq!(row[3..20].trim(), net.to_ascii_uppercase(), "pin net");
            for a in openings
                .iter_mut()
                .filter(|a| a.id == part && delta(a.at) <= 1270)
            {
                assert!(a.layer == "Mask" && identified.insert((id, a.side)));
                a.id = id;
                a.net = net;
            }
        }
    }
    assert_eq!(seen.len(), vias.len(), "IPC via census");
    assert_eq!(identified.len(), 4, "connector mask identity");
    largest
}

fn read<'a>(art: &'a str, nm: &'a str) -> (Vias<'a>, Vec<Opening<'a>>) {
    let num = |v: &str| v.parse::<i64>().unwrap();
    let mut holes = BTreeMap::new();
    let mut pads = BTreeMap::new();
    for line in nm.lines() {
        let row: Vec<_> = line.split('\t').collect();
        let at = (num(row[2]), num(row[3]));
        match row[..] {
            ["hole", net, ..] => assert!(holes.insert(at, net).is_none()),
            ["smd" | "contact", net, _, _, _, _, _, side, id] => {
                assert!(pads.insert((side, at), (id, net)).is_none())
            }
            _ => panic!("{line}"),
        }
    }
    let mut vias = BTreeMap::new();
    let mut apertures = Vec::new();
    for line in art.lines() {
        let row: Vec<_> = line.split('\t').collect();
        match row[..] {
            ["ViaDrill", "Plated", x, y, "300000"] => {
                let p = (num(x), num(y));
                let mut candidates = holes
                    .range((p.0 - 500, i64::MIN)..=(p.0 + 500, i64::MAX))
                    .filter(|((_, y), _)| (*y - p.1).abs() <= 500);
                let (&key, &net) = candidates.next().expect("missing drill");
                assert!(candidates.next().is_none() && vias.insert(p, net).is_none());
                holes.remove(&key);
            }
            ["ComponentDrill", ..] => continue,
            [layer @ ("Mask" | "Paste"), side, part, x, y, w, h, r] => {
                let at = (num(x), num(y));
                // U4's nine islands share a single land. Through-hole openings
                // are the only ones without a native SMD or connector center.
                let key = if layer == "Paste" && part == "U4" && w == "900000" && h == "900000" {
                    (206_500_000, 49_410_000)
                } else {
                    at
                };
                let (id, net) = pads.get(&(side, key)).copied().unwrap_or((part, ""));
                assert!(id.split('.').next() == Some(part));
                assert!(layer == "Mask" || !net.is_empty());
                let radius = num(r);
                assert!(num(w) % 2 == 0 && num(h) % 2 == 0);
                apertures.push(Opening {
                    layer,
                    side,
                    id,
                    net,
                    at,
                    core: (num(w) / 2 - radius, num(h) / 2 - radius),
                    radius,
                });
            }
            _ => panic!("{line}"),
        }
    }
    assert!(holes.is_empty());
    assert_eq!(apertures.len(), 1129 + 1004);
    assert_eq!(
        apertures.iter().filter(|a| !a.id.contains('.')).count(),
        120
    );
    (vias, apertures)
}

#[derive(Clone, Copy)]
struct Pair<'a> {
    via: XY,
    net: &'a str,
    a: Opening<'a>,
}
impl Pair<'_> {
    fn nominal(self) -> bool {
        self.a.touches(self.via, 0)
    }
    fn shifted(self, dx: i64, dy: i64) -> bool {
        self.a
            .touches((self.via.0 - dx * 1000, self.via.1 - dy * 1000), 0)
    }
    fn different(self) -> bool {
        !self.a.net.is_empty() && self.net != self.a.net
    }
    fn report(self, f: &mut File, board: &str) {
        let a = self.a;
        let gap = format!("{:.6}", a.gap(self.via) / 1e6);
        writeln!(
            f,
            "{board}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{gap}\t{}",
            a.side,
            a.layer,
            a.id,
            a.at.0,
            a.at.1,
            a.net,
            self.via.0,
            self.via.1,
            self.net,
            if a.net.is_empty() {
                "unknown"
            } else if self.different() {
                "different"
            } else {
                "same"
            },
            u8::from(self.shifted(60, 80))
        )
        .unwrap();
    }
}
fn count(v: &[Pair]) -> usize {
    v.iter().map(|p| p.via).collect::<BTreeSet<_>>().len()
}
fn sweep(f: &mut File, board: &str, face: &str, layer: &str, pairs: &[Pair]) {
    let nominal: Vec<_> = pairs.iter().copied().filter(|p| p.nominal()).collect();
    let baseline: BTreeSet<_> = nominal.iter().map(|p| p.via).collect();
    for radius in [
        0, 25000, 50000, 75000, 95605, 95606, 99999, 100000, 125000, 150000,
    ] {
        let new: Vec<_> = pairs
            .iter()
            .copied()
            .filter(|p| !p.nominal() && p.a.touches(p.via, radius))
            .collect();
        let thermal: Vec<_> = new.iter().copied().filter(|p| p.a.id == "U4.41").collect();
        let previously_clear: Vec<_> = new
            .iter()
            .copied()
            .filter(|p| !baseline.contains(&p.via))
            .collect();
        writeln!(
            f,
            "{board}\t{face}\t{layer}\t{radius}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            nominal.len(),
            baseline.len(),
            new.len(),
            count(&new),
            count(&previously_clear),
            count(&thermal),
            new.iter().filter(|p| p.different()).count(),
            nominal
                .iter()
                .filter(|p| p.a.always_touches(p.via, radius))
                .count()
        )
        .unwrap();
    }
}

fn translate(f: &mut File, board: &str, face: &str, layer: &str, pairs: &[Pair]) {
    for (dx, dy) in [
        (100, 0),
        (-100, 0),
        (0, 100),
        (0, -100),
        (60, 80),
        (60, -80),
        (-60, 80),
        (-60, -80),
    ] {
        let added: Vec<_> = pairs
            .iter()
            .copied()
            .filter(|p| !p.nominal() && p.shifted(dx, dy))
            .collect();
        let lost = pairs
            .iter()
            .filter(|p| p.nominal() && !p.shifted(dx, dy))
            .count();
        let thermal: Vec<_> = added
            .iter()
            .copied()
            .filter(|p| p.a.id == "U4.41")
            .collect();
        let family = |prefix| added.iter().filter(|p| p.a.id.starts_with(prefix)).count();
        writeln!(
            f,
            "{board}\t{face}\t{layer}\t{dx}\t{dy}\t{}\t{lost}\t{}\t{}\t{}\t{}",
            added.len(),
            count(&added),
            count(&thermal),
            family('C'),
            family('R')
        )
        .unwrap();
    }
}

fn main() {
    let create = |name: &str, h: &str| {
        let mut f = File::create_new(name).unwrap();
        writeln!(f, "{h}").unwrap();
        f
    };
    let mut totals=create("radial.tsv","board\tface\tlayer\tradius_nm\tnominal_pairs\tnominal_vias\tadded_pairs\tvias_in_added_pairs\tpreviously_clear_vias\tU4.41_added_vias\tadded_different_net_pairs\tnominal_pairs_always_touch");
    let mut shifts=create("shifts.tsv","board\tface\tlayer\topening_dx_um\topening_dy_um\tadded_pairs\tlost_pairs\tvias_in_added_pairs\tU4.41_added_vias\tadded_C_pairs\tadded_R_pairs");
    let mut cross = create(
        "crosscheck.tsv",
        "board\tvia_matches\tmax_axis_delta_nm\tJ7.2_mask_net\tJ12.2_mask_net",
    );
    let columns="board\tface\tlayer\tland\topening_x_nm\topening_y_nm\tland_net\tvia_x_nm\tvia_y_nm\tvia_net\tassociation\tsigned_gap_mm\ttouch_after_plus60_plus80_um";
    let mut pick = create("inspection.tsv", columns);
    let mut near = create("approaches.tsv", columns);
    let mut first = create("first.tsv", columns);
    for board in ["R8", "trial", "moved", "j7"] {
        let art = fs::read_to_string(format!("{board}.art")).unwrap();
        let nm = fs::read_to_string(format!("{board}.nm")).unwrap();
        let ipc = fs::read_to_string(format!("{board}.ipc")).unwrap();
        let (holes, mut openings) = read(&art, &nm);
        let delta = ipc_check(&ipc, &holes, &mut openings);
        writeln!(cross, "{board}\t{}\t{delta}\tv3v3\tselv_gnd", holes.len()).unwrap();
        for face in ["F", "B"] {
            for layer in ["Paste", "Mask"] {
                let mut pairs = Vec::new();
                let mut closest_other_net = None;
                for &a in openings
                    .iter()
                    .filter(|a| a.layer == layer && a.side == face)
                {
                    let inspect = matches!(board, "R8" | "j7")
                        && ((face == "B" && a.id.starts_with(['C', 'D']))
                            || a.id.starts_with("U34.")
                            || a.id == "U38.1"
                            || (a.id == "U4.41" && layer == "Paste"));
                    let mut nearest = None;
                    for (&via, &net) in &holes {
                        let p = Pair { via, net, a };
                        if layer == "Paste"
                            && p.different()
                            && closest_other_net.is_none_or(|q: Pair| a.gap(via) < q.a.gap(q.via))
                        {
                            closest_other_net = Some(p);
                        }
                        if a.touches(via, 150_000) {
                            assert!(!a.net.is_empty(), "unidentified mask in sweep");
                            pairs.push(p);
                        }
                        if inspect {
                            if p.nominal() {
                                p.report(&mut pick, board);
                            } else if nearest
                                .is_none_or(|q: Pair| a.squared(via) < a.squared(q.via))
                            {
                                nearest = Some(p);
                            }
                        }
                    }
                    if let Some(p) = nearest {
                        p.report(&mut pick, board);
                    }
                }
                sweep(&mut totals, board, face, layer, &pairs);
                if matches!(board, "R8" | "j7") {
                    translate(&mut shifts, board, face, layer, &pairs);
                    if let Some(p) = pairs
                        .iter()
                        .filter(|p| !p.nominal())
                        .min_by(|p, q| p.a.gap(p.via).total_cmp(&q.a.gap(q.via)))
                    {
                        p.report(&mut first, board);
                    }
                    if let Some(p) = closest_other_net {
                        p.report(&mut first, board);
                    }
                }
                if board == "j7" {
                    pairs.sort_by(|p, q| p.a.gap(p.via).total_cmp(&q.a.gap(q.via)));
                    for p in pairs.into_iter().filter(|p| !p.nominal()) {
                        p.report(&mut near, board);
                    }
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn u4_last_row_tangent_and_direction() {
        let a = Opening {
            layer: "Paste",
            side: "F",
            id: "U4.41",
            net: "selv_gnd",
            at: (206495606, 50810000),
            core: (450000, 450000),
            radius: 0,
        };
        let p = Pair {
            a,
            via: (205800000, 50810000),
            net: a.net,
        };
        assert!(!a.touches(p.via, 95_605));
        assert!(a.touches(p.via, 95_606));
        assert!(p.shifted(-100, 0));
        assert!(!p.shifted(100, 0));
        assert!(a.always_touches(a.at, 600_000));
        assert!(!a.always_touches(a.at, 600_001));
        let edge = (a.at.0 + 500_000, a.at.1);
        assert!(a.always_touches(edge, 100_000));
        assert!(!a.always_touches(edge, 100_001));
    }

    #[test]
    fn c18_round_corner_is_not_a_bounding_box() {
        let a = Opening {
            layer: "Paste",
            side: "F",
            id: "C18.2",
            net: "selv_gnd",
            at: (179506789, 33588066),
            core: (250000, 225000),
            radius: 225000,
        };
        let p = Pair {
            a,
            via: (180062000, 34131000),
            net: a.net,
        };
        assert_eq!(a.offset(p.via), (305211, 317934));
        assert!(!a.touches(p.via, 65_721));
        assert!(a.touches(p.via, 65_722));
        assert!(p.shifted(60, 80));
        assert!(!p.shifted(-60, -80));
    }
}
