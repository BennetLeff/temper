// J4-J matched 3.0 V DC sensitivity only. Shared ideal SELV ground.
// TI SN74LVC1G11 p5 / SN74LVC1G17 p6: assume the ±16 mA drive limits
// apply at lighter loads. Extend terminal leakage specs to intermediate
// voltages. Ioff is a high-Z sensitivity case, not a fault guarantee.
// TI SN74LVC1G11 p4 / SN74LVC1G74 pp6-7 for ordinary LVC thresholds
// and input leakage. TCA9555 pp5-6 for P03 when configured as an input.
const VCC: f64 = 3.0;
const VOH: f64 = 2.4;
const VOL: f64 = 0.4;
const LOAD: f64 = 5e-6;
const OFF: f64 = 10e-6;
const P03_PULL: f64 = 100e-6;
const P03_SINK: f64 = 1e-6;

#[derive(Clone, Copy)]
struct Screen {
    high_min: f64,
    low_max: f64,
    idle_max: f64,
    current_max: f64,
}

impl Screen {
    fn new() -> Self {
        Self {
            high_min: VCC,
            low_max: 0.,
            idle_max: 0.,
            current_max: 0.,
        }
    }
    // Terminal load at the far end of a series resistor with a shunt to
    // ground. A disconnected cable omits OFF, which only reduces idle_max.
    fn include(&mut self, series: f64, shunt: f64, sink: f64, source: f64) {
        let scale = shunt / (shunt + series);
        self.high_min = self.high_min.min((VOH - series * sink) * scale);
        self.low_max = self.low_max.max((VOL + series * source) * scale);
        self.idle_max = self.idle_max.max((OFF + source) * shunt);
        self.current_max = self.current_max.max(VCC / shunt + sink.max(source));
    }
    fn report(self, name: &str, high: f64, low: f64) {
        assert!(self.current_max < 16e-3, "{name} drive assumption");
        assert!(
            self.high_min > high && self.low_max < low && self.idle_max < low,
            "{name} margin"
        );
        println!(
            "{name} high min {:.4}, low max {:.4}, inactive driver max {:.4} V, load limit {:.4} mA",
            self.high_min,
            self.low_max,
            self.idle_max,
            self.current_max * 1000.
        );
    }
}

fn main() {
    let [mut status, mut readback, mut check, mut vote] = [Screen::new(); 4];
    let mut shared_max = 0.0_f64;
    let mut cases = 0;
    for endpoint in 0_u8..128 {
        let r = |bit: u8, nominal: f64| {
            nominal
                * if endpoint & (1 << bit) == 0 {
                    0.99
                } else {
                    1.01
                }
        };
        let r181 = r(0, 330.);
        let r160 = r(1, 10000.);
        let r161 = r(2, 10000.);
        let r162 = r(3, 390.);
        let r163 = r(4, 6800.);
        let r164 = r(5, 10000.);
        let r165 = r(6, 10000.);
        for shunt in [r160 * r161 / (r160 + r161), r160, r161] {
            status.include(r181, shunt, 3. * LOAD, 3. * LOAD); // U53, U54, U61
            readback.include(r162, r163, P03_SINK, P03_PULL); // U8 P03 only
            check.include(0., r164, 3. * LOAD, 3. * LOAD); // U55.3, U58.3, U59.6
            vote.include(0., r165, LOAD, LOAD); // U55.1
                                                // Rejected alternative: tap two LVC inputs on U53.Y upstream
                                                // of R162. The weak P03 pull now biases the logic input too.
            let local = OFF + 2. * LOAD;
            shared_max = shared_max.max((local + P03_PULL) * r163 + local * r162);
            cases += 1;
        }
    }
    assert_eq!(cases, 384);
    println!("{cases} matched 3.0 V DC cases. Seven resistors at +/-1%, R160/R161 present or either open.");
    status.report("J16.1 (three Schmitt inputs)", 1.92, 0.89);
    readback.report("U8.P03", 0.7 * VCC, 0.3 * VCC);
    check.report("U54 arm_check", 2., 0.8);
    vote.report("U61 arm_vote", 2., 0.8);
    assert!(shared_max > 0.8);
    println!("Negative control: two added LVC loads on inactive U53.Y reach {shared_max:.4} V, exceeding the 0.8 V low limit.");
    println!("No proof for 3.3 V corners, rail sequencing, common input faults, active bus contention or timing.");
}
