//! Require the expected suite identities and measured checkpoints, even if
//! a truncated runner or an accidentally swapped log reports success.
use std::collections::{BTreeMap, BTreeSet};
use std::{env, fs, path::Path};

fn audit(dir: &Path, images: bool) -> Result<(), String> {
    let mut expected = BTreeMap::<&str, BTreeMap<&str, usize>>::new();
    for row in include_str!("markers.tsv").lines().skip(1) {
        let mut fields = row.splitn(3, '\t');
        let name = fields.next().unwrap();
        if !images
            && matches!(
                name,
                "images"
                    | "trial"
                    | "samplebuild"
                    | "queuebuild"
                    | "timetarget"
                    | "phasebuild"
                    | "cancelbuild"
                    | "guardbuild"
                    | "releasebuild"
                    | "demandbuild"
                    | "agebuild"
                    | "wakebuild"
                    | "confirmbuild"
                    | "lastbuild"
                    | "retrybuild"
                    | "panbuild"
                    | "lockbuild"
            )
        {
            continue;
        }
        let count = fields.next().unwrap().parse().unwrap();
        let marker = fields.next().unwrap();
        assert!(!marker.is_empty());
        assert!(expected
            .entry(name)
            .or_default()
            .insert(marker, count)
            .is_none());
    }
    let status = fs::read_to_string(dir.join("status.tsv")).map_err(|e| e.to_string())?;
    let mut rows = status.lines();
    if rows.next() != Some("suite\tstatus") {
        return Err("invalid status header".into());
    }
    let mut seen = BTreeSet::new();
    for row in rows {
        let Some((name, "pass")) = row.split_once('\t') else {
            return Err(format!("failed or malformed status row: {row}"));
        };
        if !expected.contains_key(name) || !seen.insert(name) {
            return Err(format!("unexpected or duplicate suite: {name}"));
        }
    }
    for (name, markers) in &expected {
        if !seen.contains(name) {
            return Err(format!("missing suite: {name}"));
        }
        let data = fs::read(dir.join(format!("{name}.log"))).map_err(|e| format!("{name}: {e}"))?;
        let log = String::from_utf8_lossy(&data);
        for (&line, &count) in markers {
            let actual = log.lines().filter(|&l| l == line).count();
            if actual != count {
                return Err(format!(
                    "{name}: expected {count}, saw {actual} occurrences of {line:?}"
                ));
            }
        }
    }
    println!(
        "Verified {} suite logs including the stage15b J4 hold.",
        seen.len()
    );
    Ok(())
}

fn main() {
    let args: Vec<_> = env::args_os().skip(1).collect();
    assert!(args.len() == 1 || (args.len() == 2 && args[1] == "--images"));
    if let Err(message) = audit(Path::new(&args[0]), args.len() == 2) {
        eprintln!("{message}");
        std::process::exit(1);
    }
}
