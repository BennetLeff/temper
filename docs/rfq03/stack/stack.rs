// All dimensions are integer micrometres. A reversed interval is empty.
use std::{fmt, fs};
#[derive(Copy, Clone, Debug, PartialEq)]
struct Span(i32, i32);
impl fmt::Display for Span {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        write!(
            f,
            "{}..{}{}",
            self.0,
            self.1,
            if self.0 > self.1 { " EMPTY" } else { "" }
        )
    }
}
impl Span {
    fn minus(self, other: Self) -> Self {
        Self(self.0 - other.1, self.1 - other.0)
    }
    fn intersect(self, other: Self) -> Self {
        Self(self.0.max(other.0), self.1.min(other.1))
    }
    fn width(self) -> i32 {
        self.1 - self.0
    }
}
const L: i32 = 4000;
const D: i32 = 1020;
const WEB: i32 = 1500;
const POINT: i32 = 480;
const TIP: i32 = 200;
const GAP: i32 = 300;
const PITCH: i32 = 400;
const PCB: Span = Span(1440, 1760);
const E5: Span = Span(1680, 1880);
const WP: Span = Span(1730, 1830);

fn grip(spacer: Span) -> Span {
    Span(PCB.0 + spacer.0, PCB.1 + spacer.1)
}
fn screw(g: Span, engagement: i32, length_tol: i32) -> Span {
    Span(
        g.1 + TIP + engagement + length_tol,
        g.0 + D - GAP - length_tol,
    )
}
fn accepted_grip(engagement: i32, length_tol: i32) -> Span {
    Span(L + length_tol - D + GAP, L - length_tol - TIP - engagement)
}
fn depth(g: Span, engagement: i32, length_tol: i32) -> i32 {
    g.width() + TIP + engagement + GAP + 2 * length_tol
}
fn source(path: &str) -> String {
    fs::read_to_string(path).unwrap()
}
fn anchors() {
    let coupon = |path: &str| {
        source(&format!(
            "output/temper-knob-contract/wp2/r5.4-cap-only/{path}"
        ))
    };
    let ui = |path: &str| source(&format!("worktrees/ctrl-c51/zapote/ui-board/{path}"));
    assert!(ui("tools/floorplan.py").contains("TAB_STANDOFF_H, TAB_STANDOFF_TOL = 1.78, 0.10"));
    let decisions = ui("DECISIONS.md");
    for s in ["1.6 +/- 0.16", "M2.5, non-magnetic", "front face w -4.78"] {
        assert!(decisions.contains(s))
    }
    let bom = coupon("build/BOM.csv");
    for s in [
        "sensor tab standoff PEEK 1.78 (turned, custom)\",3,3",
        "L 4.0 under the head),3,3",
        "alternative 1/8 in (3.175) sheet",
    ] {
        assert!(bom.contains(s))
    }
    assert!(coupon("build/coupon-5052-shop.dxf")
        .contains("M2 x 0.4 blind, tap drill D1.6 x 1.02 deep + 118 deg point"));
    assert!(coupon("src/puck_a54.py").contains("rear_tap_point=0.48"));
    assert!(coupon("src/puck_a54.py").contains("tip_chamfer=0.2"));
    assert!(coupon("sim/project-check-diff.csv").lines().any(|s| s
        .starts_with("A-G3-rear-tab-screw,")
        && s.contains(
            "tip clears the drill bottom by >= 0.3; web >= 1.5 (I01); engagement stated"
        )));
    let spec = coupon("sources/fabory_48020020004.txt");
    for s in ["dk (max.)\n3.8", "k (max.)\n1.3", "L (mm)\n4", "P\n0.4"] {
        assert!(spec.contains(s))
    }
    let tol = coupon("sim/tolerance_a4.json");
    for s in [
        "PEEK standoff height",
        "sheet thickness (the tab hangs from the rear face) [WP1 value]",
    ] {
        let fields = tol.split_once(&format!("\"name\": \"{s}\"")).unwrap().1;
        assert!(fields.contains("nominal"));
        assert!(fields
            .split_once('}')
            .unwrap()
            .0
            .contains(if s.starts_with("PEEK") {
                "\"tol\": 0.05"
            } else {
                "\"tol\": 0.15"
            }));
    }
}
fn main() {
    anchors();
    println!("um | G3 screening only | ideal thread, exact stated dimensions unless varied");
    for (label, spacer) in [
        ("E5", E5),
        ("WP sensitivity", WP),
        ("exact PEEK", Span(1780, 1780)),
    ] {
        let g = grip(spacer);
        let p = Span(L, L).minus(g);
        println!("{label} grip {g} penetration {p} tip gap {} post-chamfer {} fixed-L depth >= {} for gap alone",Span(D,D).minus(p),p.minus(Span(TIP,TIP)),p.1+GAP);
        println!(
            "max head reach from rear datum {} | from nominal front {}",
            g.1 + 1300,
            3000 + g.1 + 1300
        );
        for (e, t) in [(0, 0), (PITCH, 0), (PITCH, 50)] {
            let d = depth(g, e, t);
            println!("  E={e} L+/-{t} nominal L {} | min D at free L {d} | min sheet {} | fixed nominal L accepts grips {}",screw(g,e,t),d+POINT+WEB,accepted_grip(e,t));
        }
        let a = accepted_grip(PITCH, 0);
        let boards = a.minus(spacer).intersect(PCB);
        println!("  individually matched spacers cover PCB {boards}");
        for b in [PCB.0, 1600, PCB.1] {
            println!(
                "  PCB {b} needs spacer {}",
                a.minus(Span(b, b)).intersect(spacer)
            );
        }
    }
    for sheet in [2850, 2900, 3000, 3175] {
        println!(
            "sheet {sheet} fixed-drill web {} depth ceiling {}",
            sheet - D - POINT,
            sheet - WEB - POINT
        );
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn nominal_and_failure() {
        assert_eq!(L - 3380 - TIP, 420);
        assert_eq!(D - (L - 3380), 400);
        assert_eq!(D - (L - grip(E5).0) - GAP, -160);
        assert_eq!(screw(grip(E5), 0, 0), Span(3840, 3840));
        assert_eq!(screw(grip(E5), 400, 0), Span(4240, 3840));
    }
    #[test]
    fn exhaustive_corner_check() {
        for s in [E5, WP, Span(1780, 1780)] {
            for e in [0, 400] {
                for t in [0, 50] {
                    let g = grip(s);
                    let range = screw(g, e, t);
                    for n in 3500..=4500 {
                        let pass = |d: i32| {
                            [g.0, g.1].iter().all(|x| {
                                [n - t, n + t]
                                    .iter()
                                    .all(|l| l - x - TIP >= e && d - (l - x) >= GAP)
                            })
                        };
                        assert_eq!(pass(D), range.0 <= n && n <= range.1);
                        let d = depth(g, e, t);
                        assert_eq!(pass(d), n == range.0);
                        assert!(!pass(d - 1));
                    }
                }
            }
        }
    }
    #[test]
    fn individual_matching() {
        for s in [E5, WP] {
            let allowed = accepted_grip(PITCH, 0).minus(s).intersect(PCB);
            for b in PCB.0..=PCB.1 {
                assert_eq!(
                    allowed.0 <= b && b <= allowed.1,
                    (s.0..=s.1).any(|h| L - b - h >= TIP + PITCH && D - (L - b - h) >= GAP)
                );
            }
        }
    }
}
