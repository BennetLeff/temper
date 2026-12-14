//! Exercise settled logic through the actual pad-to-net mapping. Each bit
//! represents one of the 64 combinations of six power-side fault inputs.
use std::collections::BTreeMap as Map;
pub type Pads<'a> = Map<String, (&'a str, &'a str)>;
#[derive(Clone)]
struct Circuit<'a> {
    pads: &'a Pads<'a>,
    levels: Map<&'a str, u64>,
}
impl<'a> Circuit<'a> {
    fn new(pads: &'a Pads<'a>) -> Self {
        Self {
            pads,
            levels: Map::new(),
        }
    }
    fn drive(&mut self, pin: &str, word: u64) {
        let net = self.pads[pin].1;
        assert!(
            self.levels.insert(net, word).is_none(),
            "multiple drivers on {net}"
        );
    }
    fn read(&self, pin: &str) -> u64 {
        let net = self.pads[pin].1;
        *self
            .levels
            .get(net)
            .unwrap_or_else(|| panic!("undriven {pin} on {net}"))
    }
}
fn level(on: bool) -> u64 {
    if on {
        u64::MAX
    } else {
        0
    }
}

pub fn exercise(power: &Pads, controller: &Pads) {
    let mut p = Circuit::new(power);
    let asserted = |bit: usize| {
        (0..64)
            .filter(|i| i & (1 << bit) != 0)
            .fold(0u64, |mask, i| mask | (1u64 << i))
    };
    p.drive("U6.1", !asserted(0));
    p.drive("U7.1", !asserted(1));
    // Open-drain wired AND at the shared U14 outputs and R50 pull-up.
    p.drive("U14.1", !(asserted(2) | asserted(3)));
    p.drive("U15.4", p.read("U15.2"));
    p.drive("U8.4", !(p.read("U8.1") & p.read("U8.3") & p.read("U8.6")));
    p.drive("U9.13", p.read("U9.4"));
    p.drive("R134.2", p.read("R134.1")); // settled DC at the filter node
    p.drive("U47.4", p.read("U47.2"));
    p.drive("U10.1", asserted(4));
    p.drive("U11.1", asserted(5));
    p.drive("U13.4", p.read("U13.1") | p.read("U13.3") | p.read("U13.6"));
    assert_eq!(p.read("J4.10"), !1u64);

    let mut cases = 0u32;
    for local in 0..512u16 {
        let mut c = Circuit::new(controller);
        let fault = |i: u8| level(local & (1u16 << i) != 0);
        c.drive("J4.10", p.read("J4.10"));
        c.drive("J4.3", u64::MAX);
        // Four local active-high fault lines, then five active-low health lines.
        for (bit, pin) in [
            "U44.4", "U27.4", "U28.4", "U41.4", "U31.1", "U32.1", "U34.6", "U3.4", "U21.1",
        ]
        .iter()
        .enumerate()
        {
            c.drive(pin, fault(bit as u8) ^ level(bit >= 4));
        }
        c.drive("U33.4", c.read("U33.1") & c.read("U33.2"));
        // U35 releases the line when either input is low. R56 and R65 pull high.
        c.drive(
            "U35.4",
            !(c.read("U35.1") & c.read("U35.2")) & c.read("R56.1") & c.read("R65.1"),
        );
        c.drive("U11.4", c.read("U11.1") & c.read("U11.2"));
        c.drive("U12.4", !c.read("U12.2"));
        for (input, out) in [
            ("U23.1", "U23.2"),
            ("U23.3", "U23.4"),
            ("U23.5", "U23.6"),
            ("U23.9", "U23.8"),
            ("U23.11", "U23.10"),
            ("U23.13", "U23.12"),
            ("U24.1", "U24.2"),
            ("U24.9", "U24.8"),
            ("U24.11", "U24.10"),
        ] {
            c.drive(out, !c.read(input));
        }
        c.drive("U25.4", c.read("U25.1") & c.read("U25.2"));
        let healthy = [
            "U22.1", "U22.2", "U22.3", "U22.4", "U22.5", "U22.6", "U22.11", "U22.12",
        ]
        .iter()
        .fold(u64::MAX, |word, pin| word & c.read(pin));
        c.drive("U22.8", !healthy);
        c.drive("U24.4", !c.read("U24.3"));
        for (input, out) in [
            ("U9.4", "U9.16"),
            ("U9.13", "U9.7"),
            ("U9.15", "U9.5"),
            ("U9.17", "U9.3"),
            ("U9.8", "U9.12"),
            ("U9.6", "U9.14"),
        ] {
            c.drive(out, c.read(input));
        }
        assert_eq!(c.read("U4.23"), !1u64);
        assert_eq!(
            c.read("U8.14"),
            level(local & 0x70 != 0),
            "RTD fault polarity"
        );
        assert_eq!(c.read("U8.15"), fault(1));
        assert_eq!(c.read("U8.16"), fault(2));
        assert_eq!(c.read("U8.6"), !fault(7));
        assert_eq!(c.read("U8.17"), !fault(8));
        // Only bit 0 with no local faults can have active-low clear released.
        assert_eq!(c.read("U20.6"), u64::from(local == 0));
        for state in 0..16u8 {
            let prior = state & 1 != 0;
            let run = state & 2 != 0;
            let old_n = state & 4 != 0;
            let new_n = state & 8 != 0;
            let mut d = c.clone();
            d.drive("U4.22", level(run));
            d.drive("U4.10", level(new_n));
            d.drive("U24.6", !d.read("U24.5"));
            let clk_rise = level(old_n) & d.read("U20.1");
            assert_eq!(d.read("U20.7"), u64::MAX);
            let q = d.read("U20.6") & ((clk_rise & d.read("U20.2")) | (!clk_rise & level(prior)));
            d.drive("U20.5", q);
            d.drive("U20.3", !q);
            d.drive("U9.9", d.read("U9.11"));
            d.drive("U37.4", d.read("U37.1") & d.read("U37.2"));
            let expected = u64::from(local == 0 && (prior || (old_n && !new_n)));
            assert_eq!(d.read("U8.13"), !expected, "latched fault");
            assert_eq!(d.read("J4.9"), expected & level(run), "PERMIT");
            cases += 64;
        }
    }
    assert_eq!(cases, 524288);
    println!("{cases} settled logic cases. RTD fault reports HIGH at P11. No pulse, rail or recovery guarantee.");
}
