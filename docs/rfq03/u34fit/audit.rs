// Fixed-format checks for the hash-pinned original RFQ 03. No CAM edits.
// TI TPS3890 Rev A pp. 3, 24–26, DSE0006A. Top view, Y down. Geometry in µm.
use std::{f64::consts::PI, fs};
fn read(p: &str) -> String {
    fs::read_to_string(p).unwrap()
}
fn once(data: &str, s: &str) {
    assert_eq!(data.lines().filter(|&x| x == s).count(), 1, "{s}");
}
fn mm(s: &str) -> i64 {
    let (a, b) = s.split_once('.').unwrap();
    assert!((1..=3).contains(&b.len()));
    a.parse::<i64>().unwrap() * 1000 + format!("{b:0<3}").parse::<i64>().unwrap()
}
fn main() {
    once(
        &read("REVIEW-bom.csv"),
        "TPS389001DSER,U34,TPS389001DSER_WSON-6_DSE,C1509297,TPS389001DSER,SMD",
    );
    once(
        &read("r8/REVIEW-bom.csv"),
        "TPS389001DSER,U34,WSON-6(1.5x1.5),C1509297",
    );
    once(
        &read("r8/REVIEW-cpl.csv"),
        "U34,182.000mm,-32.500mm,Top,0,SMD",
    );
    let board = read("controller.kicad_pcb");
    let mut blocks = board
        .split("\n\t(footprint ")
        .skip(1)
        .map(|b| b.split_once("\n\t)").unwrap().0)
        .filter(|b| b.contains("(property \"Reference\" \"U34\""));
    let fp = blocks.next().unwrap();
    assert!(blocks.next().is_none());
    assert!(fp.starts_with("\"Temper_RTD:TPS389001DSER_WSON-6_DSE\""));
    for s in [
        "(at 182 32.5)",
        "(layer \"F.Cu\")",
        "(property \"Value\" \"TPS389001DSER\"",
        "(property \"MPN\" \"TPS389001DSER\"",
    ] {
        assert!(fp.contains(s));
    }
    let pads: Vec<_> = fp
        .split("\n\t\t(pad ")
        .skip(1)
        .map(|s| s.split_once("\n\t\t)").unwrap().0)
        .collect();
    assert_eq!(pads.len(), 6, "pad count");
    let drill = read("controller-PTH.drl");
    for s in ["METRIC", "G90", "T1C0.300", "T1", "T2"] {
        once(&drill, s);
    }
    let holes: Vec<_> = drill
        .split_once("\nT1\n")
        .unwrap()
        .1
        .split_once("\nT2\n")
        .unwrap()
        .0
        .lines()
        .map(|line| {
            let (x, y) = line.strip_prefix('X').unwrap().split_once("Y-").unwrap();
            (mm(x), mm(y))
        })
        .collect();
    assert_eq!(holes.len(), 1326);
    let layers = [
        read("controller-F_Cu.gtl"),
        read("controller-F_Paste.gtp"),
        read("controller-F_Mask.gts"),
    ];
    for layer in &layers {
        once(layer, "%FSLAX46Y46*%");
        once(layer, "%MOMM*%");
    }
    let mut blocks = [String::new(), String::new(), String::new()];
    let mut prev = [0; 3];
    let mut last_net = "";
    println!("Pin\tFunction\tNet\tX_um\tY_down_um\tCu_paste_um\tMask_um\tMask_radius_um\tExposed_of_paste_pct\tMin_Y_at_50_um\tNearest_via_X_um\tNearest_via_Y_um\tPaste_gap_um\tMask_gap_um");
    for (i, (function, net, dx, dy, w)) in [
        ("SENSE", "sense", -550, -500, 800),
        ("GND", "selv_gnd", -600, 0, 700),
        ("MR_n", "v3v3", -600, 500, 700),
        ("VDD", "v3v3", 600, 500, 700),
        ("CT", "rtd_pan.rail_monitor-ct", 600, 0, 700),
        ("RESET_n", "RTD_RAIL_OK", 600, -500, 700),
    ]
    .into_iter()
    .enumerate()
    {
        let pin = i + 1;
        let (x, y) = (182_000 + dx, 32_500 + dy);
        let m = if pin <= 3 { -50 } else { 50 };
        let mut lines = pads[i].lines().map(str::trim);
        let native=format!("\"{pin}\" smd roundrect\n(at {} {})\n(size {} 0.25)\n(layers \"F.Cu\" \"F.Mask\" \"F.Paste\")\n(roundrect_rratio 0.2)\n(net \"{net}\")\n(solder_mask_margin {})", dx as f64/1000.,dy as f64/1000.,w as f64/1000.,m as f64/1000.);
        for want in native.lines() {
            assert_eq!(lines.next(), Some(want), "native pin {pin}");
        }
        assert!(lines.next().unwrap().starts_with("(uuid "));
        assert!(lines.next().is_none());
        let (a, b) = (w / 2 - 50, 75);
        for (j, d) in [[34, 32, 34], [35, 33, 35], [35, 33, 36]][if pin == 1 {
            0
        } else if pin <= 3 {
            1
        } else {
            2
        }]
        .into_iter()
        .enumerate()
        {
            let r = if j == 2 { 50 + m } else { 50 };
            let rr = format!("0.{:06}", r * 1000);
            let ax = format!("0.{:06}", a * 1000);
            let by = format!("0.{:06}", b * 1000);
            once(
                &layers[j],
                &format!("%ADD{d}RoundRect,{rr}X-{ax}X-{by}X{ax}X-{by}X{ax}X{by}X-{ax}X{by}X0*%"),
            );
            let out = &mut blocks[j];
            if prev[j] != d {
                out.push_str(&format!("D{d}*\n"));
                prev[j] = d;
            }
            if j == 0 {
                out.push_str(&format!("%TO.P,U34,{pin}*%\n"));
                if net != last_net {
                    out.push_str(&format!("%TO.N,{net}*%\n"));
                    last_net = net;
                }
            } else if pin == 1 {
                out.push_str("%TO.C,U34*%\n");
            }
            out.push_str(&format!("X{}Y-{}D03*\n", x * 1000, y * 1000));
        }
        // All three apertures share the same rectangular core. Only radii differ.
        let (sq, hx, hy) = holes
            .iter()
            .map(|&(hx, hy)| {
                let u = ((hx - x).abs() - a).max(0);
                let v = ((hy - y).abs() - b).max(0);
                (u * u + v * v, hx, hy)
            })
            .min()
            .unwrap();
        let paste = (sq as f64).sqrt() - 150. - 50.;
        let mask = paste - m as f64;
        if pin == 6 {
            assert_eq!((hx, hy, sq), (182400, 31700, 225 * 225), "U34.6 via");
            assert!(board.contains("(via\n\t\t(at 182.4 31.7)\n\t\t(size 0.6)\n\t\t(drill 0.3)\n\t\t(layers \"F.Cu\" \"B.Cu\")\n\t\t(net \"RTD_RAIL_OK\")"));
        }
        let exposed = if m < 0 {
            100. * ((w + 2 * m) * (250 + 2 * m)) as f64 / ((w * 250) as f64 - (4. - PI) * 50. * 50.)
        } else {
            100.
        };
        let h = 250 + 2 * m.min(0);
        let overlap = h.min(200).min((h + 200) / 2 - 50);
        println!("{pin}\t{function}\t{net}\t{x}\t{y}\t{w}x250\t{}x{}\t{}\t{exposed:.4}\t{overlap}\t{hx}\t{hy}\t{paste:.3}\t{mask:.3}",w+2*m,250+2*m,50+m);
    }
    for (i, block) in blocks.iter().enumerate() {
        assert_eq!(
            layers[i].matches(&format!("\n{block}%TD*%\n")).count(),
            1,
            "Gerber layer {i}"
        );
    }
}
