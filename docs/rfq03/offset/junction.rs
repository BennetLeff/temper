                // Map exactly the two existing through-pin arms back to their
                // old coordinates for identity, including the different shifts.
                let p = if layer=="B.Cu" && nets[n]=="rtd_force_n" && p==(213750000,23465875) {
                    assert_eq!(others,[(215720000,25212000),(215925000,21571000)]);
                    let opening = |a:Point, b:Point, c:Point| {
                        let l=(a.0-b.0,a.1-b.1);
                        let r=(c.0-b.0,c.1-b.1);
                        ((l.0*r.1-l.1*r.0).abs() as f64).atan2((l.0*r.0+l.1*r.1) as f64)
                    };
                    let angle=opening(others[0],p,others[1]);
                    let original=(213750000,23425875);
                    others[0].1-=32000;
                    others[1].1-=21000;
                    let before=opening(others[0],original,others[1]);
                    assert!(angle>before);
                    eprintln!("J3.4 opening {:.6} -> {:.6} degrees",before.to_degrees(),angle.to_degrees());
                    original
                }else{p};
