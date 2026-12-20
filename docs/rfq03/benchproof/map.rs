// Render only measured bins. Coordinates are in board mm, Y down.
use std::{collections::BTreeMap as Tree, env, fmt::Write, fs};
type Grid = Tree<(u32, u32), f64>;
fn read(dir: &str) -> Tree<String, Grid> {
    let mut all = Tree::new();
    let mut feed = Grid::new();
    for row in include_str!("paths.tsv").lines().skip(1) {
        let t: Vec<_> = row.split('\t').collect();
        let key = t[..3].join("-");
        let mut grid = Grid::new();
        for line in fs::read_to_string(format!("{dir}/{key}.tsv"))
            .unwrap()
            .lines()
        {
            let v: Vec<_> = line.split('\t').collect();
            let xy = (v[0].parse().unwrap(), v[1].parse().unwrap());
            let p: f64 = v[2].parse().unwrap();
            assert!(p > 0. && xy.0 % 5 == 0 && xy.1 % 5 == 0 && grid.insert(xy, p).is_none());
            if matches!(t[0], "l_filt" | "n_filt" | "bridge_feed") {
                *feed.entry(xy).or_default() += p;
            }
        }
        assert!(all.insert(key, grid).is_none());
    }
    all.insert("filtered".into(), feed);
    all
}
fn peak(g: &Grid) -> (u32, u32, f64) {
    let (&(x, y), &v) = g.iter().max_by(|a, b| a.1.total_cmp(b.1)).unwrap();
    (x, y, v)
}
const COLORS: [&str; 6] = [
    "#dde7ed", "#90c6d6", "#408caa", "#edb44d", "#df702e", "#aa2341",
];
fn panel(svg: &mut String, g: &Grid, name: &str, ox: u32, oy: u32, left: u32) {
    let (x, y, p) = peak(g);
    assert!(x >= left && x < left + 180 && y < 60);
    writeln!(svg,r#"<g transform="translate({ox} {oy})"><rect width="668" height="302" rx="14" fill="white"/><text x="24" y="37" font-size="21" font-weight="700">{name}</text><text x="642" y="37" text-anchor="end" font-size="16">{p:.0} mW at ({x}, {y})</text>"#).unwrap();
    for x in (left..=left + 180).step_by(20) {
        let dx = 48 + (x - left) * 16 / 5;
        writeln!(
            svg,
            r#"<text x="{dx}" y="73" text-anchor="middle">{x}</text>"#
        )
        .unwrap();
    }
    for y in (0..=60).step_by(15) {
        let dy = 89 + y * 16 / 5;
        writeln!(svg, r#"<text x="37" y="{dy}" text-anchor="end">{y}</text>"#).unwrap();
    }
    svg.push_str(r##"<rect x="48" y="84" width="576" height="192" fill="#f4f7fa"/>"##);
    for (&(x, y), &p) in g {
        if x < left || x >= left + 180 || y >= 60 {
            continue;
        }
        let color = COLORS[[1., 10., 50., 100., 200.].partition_point(|t| p >= *t)];
        let (u, v) = (48 + (x - left) * 16 / 5, 84 + y * 16 / 5);
        writeln!(svg,r#"<rect x="{u}" y="{v}" width="15.5" height="15.5" fill="{color}"><title>X{x} Y{y} · {p:.2} mW</title></rect>"#).unwrap();
    }
    let (u, v) = (56 + (x - left) * 16 / 5, 92 + y * 16 / 5);
    writeln!(svg,r##"<circle cx="{u}" cy="{v}" r="5" fill="none" stroke="#102f46" stroke-width="4"/><circle cx="{u}" cy="{v}" r="5" fill="none" stroke="white" stroke-width="2"/></g>"##).unwrap();
}
fn main() {
    let a = read(&env::args().nth(1).unwrap());
    let b = read(&env::args().nth(2).unwrap());
    println!("path\told_X\told_Y\told_mW\tnew_X\tnew_Y\tnew_mW");
    for (key, grid) in &a {
        let (x, y, p) = peak(grid);
        let (u, v, q) = peak(&b[key]);
        println!("{key}\t{x}\t{y}\t{p:.3}\t{u}\t{v}\t{q:.3}");
    }
    let mut svg = String::from(
        r##"<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="1248" viewBox="0 0 1440 1248">
<title>Bench 1 | Copper loss by location</title>
<rect width="1440" height="1248" fill="#eaf0f3"/>
<g font-family="Helvetica,Arial,sans-serif" font-size="14" fill="#173446">
<text x="40" y="46" font-size="16" font-weight="700" fill="#146584" letter-spacing="2">TEMPER   /   BENCH 1     +     OFFLINE STUDY</text>
<text x="40" y="96" font-size="38" font-weight="700">Where the copper dissipates power</text>
<text x="40" y="133" font-size="19">Filtered path includes L_FILT, N_FILT and BRIDGE_FEED. Each lower panel shows a separate trial on the revised board.</text>
<text x="40" y="177" font-size="17" font-weight="700">mW per 5 × 5 mm tile</text>
"##,
    );
    for (i, label) in ["&lt; 1", "1–10", "10–50", "50–100", "100–200", "≥ 200"]
        .iter()
        .enumerate()
    {
        let x = 258 + i * 118;
        writeln!(svg,r#"<rect x="{x}" y="161" width="18" height="18" rx="3" fill="{}"/><text x="{}" y="176" font-size="16">{label}</text>"#,COLORS[i],x+25).unwrap();
    }
    svg.push_str(r#"<text x="1400" y="177" font-size="16" text-anchor="end">Ring marks peak tile · X and Y in mm</text>"#);
    panel(
        &mut svg,
        &a["filtered"],
        "Original filtered path   /   20 A",
        40,
        204,
        80,
    );
    panel(
        &mut svg,
        &b["filtered"],
        "Revised filtered path   /   20 A",
        732,
        204,
        80,
    );
    for (key, title, ox, oy, left) in [
        (
            "hv_ret-J10.1-",
            "HV_RET   /   J10 to R5   /   20 A",
            40,
            528,
            0,
        ),
        (
            "bus_p-J8.1-Q5.2",
            "BUS_P   /   J8 to Q5   /   20 A",
            732,
            528,
            0,
        ),
        ("sw_a-Q3.2-", "SW_A   /   Q3 to T1   /   28 A", 40, 852, 0),
        (
            "sw_b-Q6.2-",
            "SW_B   /   Q6 to tank   /   28 A",
            732,
            852,
            0,
        ),
    ] {
        let hits: Vec<_> = b.iter().filter(|(k, _)| k.starts_with(key)).collect();
        assert_eq!(hits.len(), 1);
        panel(&mut svg, hits[0].1, title, ox, oy, left);
    }
    svg.push_str(r#"<text x="40" y="1192" font-size="17">Cropped to Y 0–60 mm. Coordinates identify the upper left of each tile. All four layers and plated walls contribute.</text>
<text x="40" y="1220" font-size="17">Resistive model at fixed 20 °C, 0.10 mm mesh and 20 µm walls. Temperature rise, switching effects and hardware losses remain unmeasured.</text>
</g></svg>
"#);
    fs::write("loss.svg", svg).unwrap();
}
