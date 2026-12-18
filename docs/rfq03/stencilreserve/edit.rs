mod outline;
use std::fs;
fn main() {
    for name in [
        "controller.kicad_pcb",
        "libs/RF_Module.pretty/ESP32-S3-WROOM-1U.kicad_mod",
    ] {
        let mut src = fs::read_to_string(name).unwrap();
        let mut seen = [false; 9];
        let mut offset = 0;
        while let Some(n) = src[offset..].find("(pad \"\" smd custom") {
            let start = offset + n;
            let head = &src[start..];
            let at = head
                .lines()
                .nth(1)
                .unwrap()
                .trim()
                .strip_prefix("(at ")
                .unwrap()
                .strip_suffix(')')
                .unwrap();
            let (x, y) = at.split_once(' ').unwrap();
            let i = 3 * ["-2.9", "-1.5", "-0.1"]
                .iter()
                .position(|&v| v == x)
                .unwrap()
                + ["-2.09", "-0.69", "0.71"]
                    .iter()
                    .position(|&v| v == y)
                    .unwrap();
            assert!(!seen[i]);
            seen[i] = true;
            let left = start + head.find("(pts").unwrap() + 4;
            assert!(src[start..left].contains("(layers \"F.Paste\")"));
            assert!(src[start..left].contains("(size 0.2 0.2)"));
            let right = src[left..].find("(width 0)").unwrap() + left;
            let text = outline::outline(i)
                .into_iter()
                .map(|(a, b)| format!(" (xy {:.3} {:.3})", a as f64 / 1000., b as f64 / 1000.))
                .collect::<String>()
                + ") ";
            src.replace_range(left..right, &text);
            offset = left + text.len();
        }
        assert!(seen.into_iter().all(|b| b));
        fs::write(name, src).unwrap();
    }
}
