// Integer micrometres, positive depth behind fascia front.
use std::fs;
const DIE: i32 = 4000;
const WEB: i32 = 1500;
const POINT: i32 = 480;
const D: i32 = 1020;
const G3: i32 = 300;
const TIP: i32 = 200;
const PITCH: i32 = 400;
const L: i32 = 4000;
const E5: (i32, i32) = (1680, 1880);
const BOARD: (i32, i32) = (1440, 1760);
const LOW: i32 = TIP + PITCH;
const HIGH: i32 = D - G3;
const START: i32 = E5.0 + BOARD.0;
const END: i32 = E5.1 + BOARD.1;
const COUNT: i32 = (END - START + HIGH - LOW - 1) / (HIGH - LOW);
const STEP: i32 = (END - START) / COUNT;
const RESERVE: i32 = (HIGH - LOW - STEP) / 2;
const TRIAL: i32 = END + LOW + RESERVE;

fn anchors() {
    let k = |path: &str| fs::read_to_string(format!("output/temper-knob-contract/{path}")).unwrap();
    let ui = |path: &str| {
        fs::read_to_string(format!("worktrees/ctrl-c51/zapote/ui-board/{path}")).unwrap()
    };
    assert!(k("CONTRACT.md").contains("existing die position behind the web"));
    let f = ui("tools/floorplan.py");
    for line in [
        "HALL_BELOW_PACKAGE_TOP = 0.32",
        "PACKAGE_TOP_ABOVE_PCB = 1.10",
        "TAB_STANDOFF_H, TAB_STANDOFF_TOL = 1.78, 0.10",
        "(83.0, 42.0), (83.0, 64.0), (138.0, 53.0)",
    ] {
        assert!(f.contains(line))
    }
    assert!(ui("layout/gates.py").contains("hall0 = FP.FASCIA_REAR_W - s_nom + FP.HALL_ABOVE_PCB"));
    let sim = |path: &str| k(&format!("wp2/r5.4-cap-only/sim/{path}"));
    assert!(
        sim("project-check-diff.csv").contains("tip clears the drill bottom by >= 0.3; web >= 1.5")
    );
    assert!(sim("tolerance_a4.json")
        .contains("the die sits behind the panel; reported and run as a sensitivity"));
    assert!(sim("sensing_sheet_info.json").contains("\"face_mm\": 2.3"));
    assert!(sim("field_inputs.json").contains("\"die\": [\n  0.0,\n  0.0,\n  -4.0"));
}

// t: local sheet depth, b: PCB thickness at each mount.
// All seats must support the same plane. The target is computed separately.
fn common(t: [i32; 3], b: [i32; 3]) -> (i32, i32) {
    let mut lo = i32::MIN;
    let mut hi = i32::MAX;
    for (sheet, pcb) in t.into_iter().zip(b) {
        lo = lo.max(sheet + E5.0.max(L - HIGH - pcb));
        hi = hi.min(sheet + E5.1.min(L - LOW - pcb));
    }
    (lo, hi)
}
fn shim(g: i32) -> i32 {
    assert!((START..=END).contains(&g));
    ((END - g) / STEP).min(COUNT - 1) * STEP
}
fn sample(t: [i32; 3], b: [i32; 3], rise: i32) {
    let z = DIE + rise;
    let s = t.map(|x| z - x);
    let g: [i32; 3] = std::array::from_fn(|i| s[i] + b[i]);
    let web = t.iter().all(|x| x - D - POINT >= WEB);
    let e5 = s.iter().all(|x| (E5.0..=E5.1).contains(x));
    let (lo, hi) = common(t, b);
    println!("sheet {t:?} board {b:?} plane {z} spacers {s:?} grip {g:?} web={web} E5={e5} common={lo}..{hi} original={} trial shims={:?}",web && (lo..=hi).contains(&z),(web && e5).then(||g.map(shim)));
}
fn main() {
    anchors();
    println!("um | target die depth {DIE} | WP2 nominal rest {} stop {} | rest with face variation {}..{}",2300+DIE,2300+DIE-1100,1533+DIE,3067+DIE);
    for rise in [780, 830, 880] {
        let s = DIE + rise - 3000;
        println!(
            "rise {rise} spacer {s} nominal sheet board range {}..{}",
            BOARD.0.max(L - HIGH - s),
            BOARD.1.min(L - LOW - s)
        );
    }
    for h in [0, 100] {
        let s = DIE + 780 - 3000;
        println!(
            "nominal Hall rear shim {h} board {}..{}",
            BOARD.0.max(L - HIGH - s - h),
            BOARD.1.min(L - LOW - s - h)
        );
    }
    sample([3000, 3050, 3100], [1480, 1550, 1670], 830);
    sample([3000; 3], [1440, 1600, 1720], 780);
    sample([3000; 3], [1760; 3], 780);
    sample([3175; 3], [1600; 3], 780);
    sample([2999; 3], [1600; 3], 780);
    println!("continuous grip {START}..{END} bins {COUNT} trial length {TRIAL} reserve +/-{RESERVE} max head rear reach {}",END+1300);
    for i in 0..COUNT {
        let h = i * STEP;
        println!(
            "grip {}..{} shim {h} penetration {}..{}",
            END - h - STEP,
            END - h,
            TRIAL - END,
            TRIAL - END + STEP
        );
    }
    let seats = [1730, 1830, 1780];
    let slope = (seats[1] - seats[0]) as f64 / 22000.;
    println!("tilt witness {seats:?} at 1560 penetration {:?} projected centre spacer {} angle {:.6} deg",seats.map(|s|L-s-1560),(14*seats[0]+14*seats[1]+27*seats[2])/55,slope.atan().to_degrees());
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn common_vs_seats() {
        for b in [[1440, 1600, 1720], [1480, 1550, 1670], [1600; 3], [1760; 3]] {
            for t in [[3000; 3], [3000, 3050, 3100]] {
                let (lo, hi) = common(t, b);
                for z in 4500..=5100 {
                    let pass = (0..3).all(|i| {
                        let s = z - t[i];
                        let p = L - s - b[i];
                        (1680..=1880).contains(&s) && p - 200 >= 400 && 1020 - p >= 300
                    });
                    assert_eq!(pass, (lo..=hi).contains(&z));
                }
            }
        }
    }
    #[test]
    fn full_grip_domain() {
        for g in START..=END {
            let p = TRIAL - g - shim(g);
            assert!(p - RESERVE >= LOW && p + RESERVE <= HIGH);
            assert!(g + shim(g) <= END);
        }
        assert!((COUNT - 1) * (HIGH - LOW) < END - START);
        assert!(COUNT * (HIGH - LOW - 2 * (RESERVE + 1)) < END - START);
        assert_eq!(TRIAL - END - RESERVE - 1, LOW - 1);
        assert_eq!(TRIAL - START - shim(START) + RESERVE + 1, HIGH + 1);
    }
    #[test]
    fn thin_shim() {
        for b in BOARD.0..=BOARD.1 {
            let passes = [0, 100]
                .into_iter()
                .any(|h| (LOW..=HIGH).contains(&(L - 1780 - b - h)));
            assert_eq!(passes, b <= 1620);
        }
    }
    #[test]
    fn individual_is_not_common() {
        let b = [1440, 1600, 1720];
        for x in b {
            let (lo, hi) = common([3000; 3], [x; 3]);
            assert!(lo <= hi);
        }
        let (lo, hi) = common([3000; 3], b);
        assert!(lo > hi);
    }
}
