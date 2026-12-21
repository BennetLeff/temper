// Check contact names only. This cannot qualify a harness, thresholds or isolation.
use super::{get, row, write, Map, Write};
pub fn check() {
    let mut pcb = Map::new();
    for l in get("assembly/Pad-map.csv").lines().skip(1) {
        let p = row(l);
        if p[1].is_empty() {
            continue;
        }
        let id = format!("{}.{}", p[0], p[1]);
        if let Some(old) = pcb.insert(id.clone(), p[2].clone()) {
            assert_eq!(old, p[2], "{id}")
        }
    }
    let data = get("endpoints.tsv");
    let mut other = Map::new();
    for l in data.lines().skip(1) {
        let f: Vec<_> = l.split('\t').collect();
        assert!(other.insert((f[0], f[1]), (f[2], f[3])).is_none());
    }
    assert_eq!(other[&("section", "J4.1")].1, "v15_selv");
    assert_eq!(other[&("controller", "J13.1")].1, "V15_BLW");
    assert!(get("comp/r8/REVIEW-bom.csv").lines().any(|l| {
        let p = row(l);
        p[0] == "430451600" && p[1] == "J4"
    }));
    let mut ports = String::from("Pin\tU858_PCB\tR8_VIA\tOther_endpoint\n");
    for pin in 1..=16 {
        let id = format!("J4.{pin}");
        let (model, net) = other[&("controller", &*id)];
        assert_eq!(model, "0430451600");
        let rail = &pcb[&id];
        if pin == 1 {
            assert_eq!(
                (&**rail, net),
                ("bias_good", "bias_good_j4"),
                "J4.1 voltage domain"
            );
        } else {
            assert_eq!(rail, net, "controller {id}");
        }
        writeln!(ports, "{id}\t{rail}\t{net}\t-").unwrap();
    }
    let harness = get("assembly/Harness.tsv");
    let mut endpoints = Map::new();
    for l in harness.lines().skip(1) {
        let f: Vec<_> = l.split('\t').collect();
        if f[0].starts_with('J') {
            assert!(endpoints.insert(f[0], (f[1], f[2])).is_none());
        }
    }
    for (j, n) in [(11, 12), (12, 8), (13, 1), (14, 1)] {
        for i in 1..=n {
            let id = format!("J{j}.{i}");
            let (net, other) = endpoints.remove(id.as_str()).unwrap();
            assert_eq!(pcb[&id], net, "harness {id}");
            writeln!(ports, "{id}\t{net}\t-\t{other}").unwrap();
        }
    }
    assert!(endpoints.is_empty());
    for (pins, net) in [
        ("U87.4 U88.6 R194.1 R203.1", "ct_active"),
        ("R194.2 J11.8", "sense_ct"),
        ("U88.1", "leg_a-driver_dis"),
        ("U88.3", "leg_b-driver_dis"),
        ("U88.4 U89.6", "ct_trip_n"),
        ("U95.4 TP55.1", "ct_trial"),
        ("R5.1", "leg_ret"),
        ("R5.2", "ocp_kelvin_p"),
        ("R5.3", "ocp_kelvin_n"),
        ("R5.4", "hv_ret"),
    ] {
        for id in pins.split_whitespace() {
            assert_eq!(pcb[id], net, "safety net {id}");
        }
    }
    assert_eq!(pcb.values().filter(|n| n.as_str() == "ct_trial").count(), 2);
    write("Ports.tsv", ports).unwrap();
}
