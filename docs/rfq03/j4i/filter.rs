// J4-I. Run from the export directory with xml-pins.tsv and xml-parts.tsv.
// G_CLEAR_A/B are independent active-low clears, the oscillator is an edge
// source and G_READY is an arbitrary stable level. No power-stage model.
use std::{collections::BTreeMap, fs};

const FF: &str = "SN74LVC1G74DCTR";
const AND: &str = "SN74LVC1G08DBVR";
const AND3: &str = "SN74LVC1G11DBVR";
const NAND: &str = "SN74LVC1G132DBVR";
const R10: &str = "0603WAF1002T5E";
const C100: &str = "CC0603KRX7R9BB104";

fn table(path: &str) -> BTreeMap<String, String> {
    let mut rows = BTreeMap::new();
    for line in fs::read_to_string(path).unwrap().lines() {
        let mut fields = line.split('\t');
        let key = fields.next().unwrap();
        let value = fields.next().unwrap();
        assert!(
            rows.insert(key.into(), value.into()).is_none(),
            "duplicate {key}"
        );
    }
    rows
}

// Each mask selects an actual data source from the export. Bit 8 is VCC.
struct Filter {
    data: [u16; 8],
    clear: [u8; 8],
    last: [u8; 2],
}
impl Filter {
    fn load() -> Self {
        let pins = table("xml-pins.tsv");
        let parts = table("xml-parts.tsv");
        let check = |r: &str, part: &str, nets: &str| {
            assert_eq!(parts[r], part, "{r}");
            for (p, net) in nets.split_whitespace().enumerate() {
                let key = format!("{r}.{}", p + 1);
                assert_eq!(pins[&key], net, "pin {key}");
            }
        };
        check("U175", NAND, "v3v3 i_osc_rc selv_gnd i_osc v3v3");
        check("R180", R10, "i_osc i_osc_rc");
        check("C299", C100, "i_osc_rc selv_gnd");
        check(
            "U108",
            AND,
            "i_stable_a i_stable_b selv_gnd h_clock_src h_vcc",
        );
        check("R171", "0603WAF1001T5E", "h_clock_src g_arm_in");
        check("R159", R10, "g_arm_in selv_gnd");
        check(
            "U76",
            "SN74LVC1G17DBVR",
            "g_arm_nc g_arm_in selv_gnd g_arm v3v3",
        );
        assert!(!parts.contains_key("C223"));
        for net in ["h_clock_src", "g_arm_in", "i_osc_rc"] {
            assert_eq!(
                pins.values().filter(|v| *v == net).count(),
                if net == "h_clock_src" { 2 } else { 3 },
                "extra load on {net}"
            );
        }
        check("U107", NAND, "g_arm h_vcc selv_gnd h_arm_low h_vcc");
        check(
            "U79",
            FF,
            "g_arm g_ready g_inhibit selv_gnd i_dis_released g_clear_a v3v3 v3v3",
        );
        check(
            "U80",
            FF,
            "g_arm g_ready g_b_nc selv_gnd h_mask_ready g_clear_b v3v3 v3v3",
        );
        check(
            "U184",
            AND3,
            "i_dis_released selv_gnd h_mask_ready i_armed v3v3 g_arm",
        );
        check("U185", AND, "g_clear_a g_clear_b selv_gnd i_reset_a v3v3");
        check("U186", AND, "g_clear_a g_clear_b selv_gnd i_reset_b v3v3");
        check("R181", "0603WAF3300T5E", "i_armed i_status");
        check("J12", "B2B-XH-A(LF)(SN)", "i_status selv_gnd");
        let sources: BTreeMap<_, _> = (176..=183)
            .map(|u| (&pins[&format!("U{u}.5")], 1u16 << (u - 176)))
            .collect();
        assert_eq!(sources.len(), 8);
        let mut f = Self {
            data: [0; 8],
            clear: [0; 8],
            last: [0; 2],
        };
        for k in 0..8 {
            let u = 176 + k;
            let r = format!("U{u}");
            assert_eq!(parts[&r], FF);
            let pin = |n| &pins[&format!("{r}.{n}")];
            assert_eq!(pin(1), &pins["U175.4"]);
            assert_eq!(pin(3), &format!("unconnected-({r}-~{{Q}}-Pad3)"));
            assert_eq!(pin(4), "selv_gnd");
            assert_eq!(pin(7), "v3v3");
            assert_eq!(pin(8), "v3v3");
            f.data[k] = if pin(2) == "v3v3" {
                256
            } else {
                sources[pin(2)]
            };
            f.clear[k] = match pin(6).as_str() {
                "i_reset_a" => 1,
                "i_reset_b" => 2,
                _ => panic!("bad clear {r}"),
            };
            assert_eq!(
                f.data[k],
                if k % 4 == 0 { 256 } else { 1 << (k - 1) },
                "{r} D"
            );
            assert_eq!(f.clear[k], 1 << (k / 4), "{r} clear");
        }
        f.last = [
            sources[&pins["U108.1"]] as u8,
            sources[&pins["U108.2"]] as u8,
        ];
        assert_eq!(f.last, [8, 128]);
        f
    }
    fn event(&self, s: &mut State, valid: u8, edge: bool, ready: bool, fault: Fault) {
        // Both banks sample pre-edge Q. Asynchronous loss overrides clocking.
        // U185/U186 are separate ANDs, each receiving BOTH clear signals.
        // U79/U80 continue to use their respective direct clears below.
        let both = if valid == 3 { 3 } else { 0 };
        let release = (both | fault.reset_high) & !fault.reset_low;
        let old = u16::from(fault.apply(s.q)) | 256;
        let mut q = 0;
        for k in 0..8 {
            let input = if edge { self.data[k] } else { 1 << k };
            if release & self.clear[k] != 0 && old & input != 0 {
                q |= 1 << k;
            }
        }
        s.q = fault.apply(q);
        // Ideal rails and resistor divider. U108 through U76 is noninverting.
        let arm = self.last.iter().all(|mask| s.q & mask != 0);
        s.memory &= valid;
        if arm && !s.arm {
            s.memory = if ready { valid } else { 0 };
        }
        s.arm = arm;
    }
}
#[derive(Default, Clone, Copy)]
struct State {
    q: u8,
    memory: u8,
    arm: bool,
}
impl State {
    fn status(self) -> bool {
        self.arm && self.memory == 3
    }
}
#[derive(Clone, Copy)]
struct Fault {
    mask: u8,
    level: bool,
    reset_high: u8,
    reset_low: u8,
}
const OK: Fault = Fault {
    mask: 0,
    level: false,
    reset_high: 0,
    reset_low: 0,
};
impl Fault {
    fn apply(self, q: u8) -> u8 {
        if self.level {
            q | self.mask
        } else {
            q & !self.mask
        }
    }
}

fn transitions(f: &Filter) {
    let mut checked = 0;
    for q in 0..=255u8 {
        for valid in 0..4u8 {
            for edge in [false, true] {
                let mut s = State {
                    q,
                    ..State::default()
                };
                f.event(&mut s, valid, edge, true, OK);
                let allowed = if valid == 3 { 255 } else { 0 };
                let expected = if edge { (q << 1 & 0xee) | 0x11 } else { q };
                assert_eq!(s.q, expected & allowed);
                assert_eq!(s.arm, s.q & 0x88 == 0x88);
                checked += 1;
            }
        }
    }
    println!("XML U175 oscillator, U185/U186 reset gates, U176-U183 shifts, U108 to U76, U79/U80 to U184 and J12. {checked} shift and clear checks.");
    for ready in [false, true] {
        let mut s = State::default();
        for n in 1..=6 {
            f.event(&mut s, 3, true, ready || n > 4, OK);
            assert_eq!(s.arm, n >= 4);
            assert_eq!(s.status(), n >= 4 && ready);
        }
        for valid in 0..3 {
            let mut t = s;
            f.event(&mut t, valid, false, true, OK);
            assert!(!t.arm && !t.status());
            assert_eq!(t.q, 0);
            assert_eq!(t.memory, s.memory & valid, "direct U79/U80 clears");
            for n in 1..=4 {
                f.event(&mut t, 3, true, true, OK);
                assert_eq!(t.status(), n == 4);
            }
        }
    }
    // Every combination of three consecutive inter-edge dropouts, including
    // alternating losses. No sample edge occurs during the low interval.
    for pattern in 0..27 {
        let mut s = State::default();
        for i in 0..3 {
            f.event(&mut s, 3, true, true, OK);
            f.event(&mut s, (pattern / 3u8.pow(i)) % 3, false, true, OK);
        }
        for n in 1..=4 {
            f.event(&mut s, 3, true, true, OK);
            assert_eq!(s.status(), n == 4);
        }
    }
    println!("27 inter-edge loss patterns restart qualification. READY low on edge four requires a new ARM edge.");
}

// Model a low between clock edges after a previously qualified grant. Qualify
// again after a direct A loss, direct B loss or both, with one permanent fault.
fn dropout(f: &Filter, valid: u8, fault: Fault, blocked: bool) {
    let mut s = State::default();
    f.event(&mut s, 0, false, true, fault);
    for n in 1..=5 {
        f.event(&mut s, 3, true, true, fault);
        assert_eq!(s.status(), !blocked && n >= 4);
    }
    f.event(&mut s, valid, false, true, fault);
    assert!(!s.arm && !s.status());
    for n in 1..=5 {
        f.event(&mut s, 3, true, true, fault);
        assert_eq!(s.arm, !blocked && n >= 4);
        assert_eq!(s.status(), s.arm);
    }
}
fn faults(f: &Filter) {
    let mut checks = 0;
    for valid in 0..3 {
        for mask in [1, 2] {
            dropout(
                f,
                valid,
                Fault {
                    reset_high: mask,
                    ..OK
                },
                false,
            );
            dropout(
                f,
                valid,
                Fault {
                    reset_low: mask,
                    ..OK
                },
                true,
            );
            checks += 2;
        }
        for k in 0..8 {
            for level in [false, true] {
                dropout(
                    f,
                    valid,
                    Fault {
                        mask: 1 << k,
                        level,
                        ..OK
                    },
                    !level,
                );
                checks += 1;
            }
        }
    }
    assert_eq!(checks, 60);
    println!("{checks} dropout cases. One stuck stage Q or U185/U186 output, either level, across A, B and dual loss. Low blocks. High still needs four new edges.");

    // Reproduce the old counterexample by forcing one gate permissive
    // while the other bank has a stuck high. This needs TWO injected faults.
    let mut early = 0;
    for k in 0..8 {
        let other = if k < 4 { 2 } else { 1 };
        let fault = Fault {
            mask: 1 << k,
            level: true,
            reset_high: other,
            ..OK
        };
        let mut s = State::default();
        for _ in 0..4 {
            f.event(&mut s, 3, true, true, fault);
        }
        assert!(s.status());
        f.event(&mut s, other, false, true, fault);
        assert!(!s.status());
        for n in 1..=4 {
            f.event(&mut s, 3, true, true, fault);
            if s.status() {
                assert!(n == 3 - k % 4);
                early += 1;
                break;
            }
        }
        if k % 4 == 3 {
            assert!(s.arm && !s.status());
        }
    }
    assert_eq!(early, 6);
    // With both gates held high, previous samples persist even though the
    // guard memories themselves observe the loss.
    for valid in 0..3 {
        let mut missed = State::default();
        let both = Fault {
            reset_high: 3,
            ..OK
        };
        for _ in 0..3 {
            f.event(&mut missed, 3, true, true, both);
        }
        f.event(&mut missed, valid, false, true, both);
        f.event(&mut missed, 3, true, true, both);
        assert!(missed.status());
    }
    println!("Opposite gate and stage both stuck high reproduce six early returns. Both reset gates stuck high retain three pre-drop samples.");
}

// TI SN74LVC1G132 table at 3 V. Use independent extremes to envelope
// an ideal rail-to-rail charge/discharge. These are not measured limits.
// R180 10k ±1%, C299 100 nF ±10% assumed. Times in microseconds.
fn period(rc: f64, plus: f64, minus: f64) -> f64 {
    rc * (((3. - minus) / (3. - plus)).ln() + (plus / minus).ln())
}

fn pair(f: &Filter, period_ns: u32, phase: u32, fault: Fault, valid: u8) -> bool {
    let mut s = State::default();
    let mut edge = phase;
    // High [0,62), low [62,67), high [67,129) in us. The low wins ties.
    for (end, mask) in [(62_000, 3), (67_000, valid), (129_000, 3)] {
        f.event(&mut s, mask, false, true, fault);
        while edge < end {
            f.event(&mut s, mask, true, true, fault);
            if s.status() {
                return true;
            }
            edge += period_ns;
        }
    }
    false
}
fn timing(f: &Filter) {
    let min = period(1000. * 0.99 * 0.90, 1.50, 1.16);
    let max = period(1000. * 1.01 * 1.10, 1.87, 0.84);
    assert!(min > 129. && max > min);
    // For any period >= min the entire test fits before a second edge,
    // including non-integer phases. Exercise every ns of the rounded-down
    // fastest period and the rounded-up slowest, also with only one input low.
    let mut checked = 0;
    for ns in [(min * 1000.).floor() as u32, (max * 1000.).ceil() as u32] {
        for phase in 0..ns {
            for valid in 0..3 {
                assert!(!pair(f, ns, phase, OK, valid));
                checked += 1;
            }
        }
    }
    let mut fast = 0;
    let mut missed = 0;
    let mut lost_input = 0;
    for phase in 0..20_000 {
        lost_input += usize::from(pair(f, 20_000, phase, OK, 3));
        fast += usize::from(pair(f, 20_000, phase, OK, 0));
        missed += usize::from(pair(
            f,
            20_000,
            phase,
            Fault {
                reset_high: 3,
                ..OK
            },
            0,
        ));
    }
    // A fourth clock during the 5 us gap does not set U79/U80 if the
    // shift resets alone fail. A missing input gap defeats those clears too.
    assert_eq!((fast, missed, lost_input), (4000, 15000, 20000));
    println!("Ideal 3 V RC, independent threshold extrema. Period {min:.3}..{max:.3} us. Four edges {:.3}..{:.3} us from release.",3.*min,4.*max);
    println!("62/5/62 us from reset spans less than one minimum period. Zero status assertions in {checked} endpoint phase and dropout traces.");
    println!("20 us fast clock admits {fast}/20000 phases. Holding both shift resets permissive admits {missed}/20000. Missing the entire low admits {lost_input}/20000.");
    println!("No electrical qualification. No propagation, skew, recovery, startup, leakage, supply or retained-charge guarantees.");
}
fn main() {
    let f = Filter::load();
    transitions(&f);
    faults(&f);
    timing(&f);
}
