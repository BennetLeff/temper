//! Pin roles beyond simple schematic/layout parity. The pairing check has
//! already compared every numbered pad, BOM value and placement reference.
use std::collections::{BTreeMap, BTreeSet};

pub fn check(
    side: &str,
    pads: &BTreeMap<String, (&str, &str)>,
    bom: &BTreeMap<&str, (&str, &str)>,
) {
    let (path, parts) = match side {
        "section" => (
            include_str!("section.txt"),
            "
TPS3700DDCR C33002 U14
CC0603KRX7R9BB104 C14663 C48
RT0603BRD07105KL C861072 R48
RT0603BRD0710KL C95204 R49 R50
RT0603BRD0763K4L C326723 R144
TNPW060311K7BEEA C4553285 R145
SN74LVC1G17DBVR C7836 U15 U47
TLV3201AIDBVR C105188 U6 U7 U10 U11
SN74LVC1G10DBVR C403721 U8
CA-IS3720HW C428883 U9
0603WAF1001T5E C21190 R134
CL10C101JB8NNNC C14858 C167
SN74LVC1G332DBVR C43368 U13",
        ),
        "controller" => (
            include_str!("controller.txt"),
            "
RC0603FR-0710KL C98220 R61 R68 R71 R103 R28 R55 R56 R62 R63 R64 R65 R66 R67 R70
RC0603FR-07100KL C14675 R52
TCA9555PWR C465732 U8
SN74LVC1G38DBVR C2867613 U35
TLV3201AIDBVR C105188 U31 U32
SN74LVC1G32DBVR C10096 U27 U28 U41 U44
SN74LVC1G14DBVR C7835 U12
TPS389001DSER C1509297 U34
TPS3703A4330DSERQ1 C1850327 U3
RC0603FR-074K7L C99782 R102
SN74LVC244APWR C7668 U9
SN74LVC14ADR C133541 U23 U24
74HC30PW,118 C546857 U22
SN74LVC1G74DCUR C70285 U20
SN74LVC1G08QDBVRQ1 C840098 U25 U37 U11 U33
TPS3823A-33DBVR C702191 U21
ESP32-S3-WROOM-1U-N8 C2980297 U4
SN74LVC74APWR C350561 U42",
        ),
        _ => unreachable!(),
    };
    let mut checked = BTreeSet::new();
    for row in parts.trim().lines() {
        let mut f = row.split_whitespace();
        let part = (f.next().unwrap(), f.next().unwrap());
        for id in f {
            assert!(checked.insert(id));
            assert_eq!(bom.get(id), Some(&part), "{side} fault part {id}");
        }
    }
    let mut pins = BTreeSet::new();
    let mut exact = 0;
    for row in path.lines().filter(|s| !s.starts_with('#')) {
        let mut fields = row.split_whitespace();
        let tag = fields.next().unwrap();
        let net = tag.trim_start_matches('+');
        let mut expected = BTreeSet::new();
        for pin in fields {
            assert!(pins.insert(pin) && expected.insert(pin));
            let id = pin.split_once('.').unwrap().0;
            assert!(id == "J4" || id.starts_with("TP") || checked.contains(id));
            assert_eq!(pads[pin].1, net, "{side} fault pin {pin}");
        }
        if tag == net {
            let actual: BTreeSet<_> = pads
                .iter()
                .filter_map(|(pin, x)| (x.1 == net).then_some(pin.as_str()))
                .collect();
            assert_eq!(actual, expected, "{side} fault branches on {net}");
            exact += 1;
        }
    }
    println!(
        "{side} fault path: {} pins, {} exact nets, {} BOM identities.",
        pins.len(),
        exact,
        checked.len()
    );
}
