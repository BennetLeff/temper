#!/bin/sh
# Called in mix/ after planes.sh. All further checks use private copies.
set -eu
export LC_ALL=C
: "${parent:?}" "${here:?}" "${kpy:?}"
(cd "$parent"; shasum -a256 --quiet -c "$here/fit.sha256")
(cd balanced; shasum -a256 --quiet -c "$here/merged.sha256")
mkdir fit
cp -R "$parent/tools" "$parent/layout" "$parent/adapters" balanced fit/
cd fit
mkdir evidence
touch .scratch
(
    cd balanced
    cp original.pro controller.kicad_pro
    cmp controller.kicad_pro "$parent/balanced/controller.kicad_pro"
    for check in jlc_dfm_check check_layout;do
        LC_ALL=en_US.UTF-8 "$kpy" -IB "../layout/$check.py" "$PWD/controller.kicad_pcb" >"$check.out" 2>"$check.log" || { tail "$check.log";exit 1; }
    done
    cmp check_layout.out "$parent/balanced/layout.txt"
    jq '.vias=1334 | .tracks=5678' "$parent/balanced/dfm.json" >expected
    jq . jlc_dfm_check.out | cmp - expected
    jq -e '.failures==[] and .status=="PASS"' jlc_dfm_check.out >/dev/null
    shasum -a256 --quiet -c "$here/merged.sha256"
)
jq -e '(.summary|length)==22 and (.summary|all) and .status=="PASS"' evidence/layout-check.json >/dev/null
for report in "$parent/evidence/layout-check.json" evidence/layout-check.json;do
    jq -S 'del(.checks.connectors,.checks.rtd_j3_protection)' "$report" >filtered
    if test "$report" = evidence/layout-check.json; then cmp filtered prior; else mv filtered prior; fi
done
echo "5aacfa6b61a8ea659890dd2b86aa370202b1b540375b2dd8e0e02c398688758c  evidence/layout-check.json" | shasum -a256 --quiet -c -
echo 'DFM and 22 layout checks passed. The legacy connector and height tables do not include J16.'
sed -e 's@    for net in .*@    for net in ["bias_good_j16","BIAS_GOOD_RB"]:@' \
    -e 's/len(rows)==56/len(rows)==8/' "$parent/planes.py" >feedback.py
LC_ALL=en_US.UTF-8 "$kpy" -IB feedback.py >feedback.tsv 2>feedback.log || { tail feedback.log;exit 1; }
cat feedback.tsv
echo "da804a80129672a89073e1c2c539c6fbdfadaf05251a0337b68a21d2e72b7673  feedback.tsv" | shasum -a256 --quiet -c -
(cd "$here"
echo "ce036fe1bac5f54487f7137350efd6037809c6fcec853dc0ecd44bae4196c15e  ../stencil/readback.py" | shasum -a256 --quiet -c -
echo "83ccd861ade6e1d9746e675fc7600af7bae4feac2e0602388238f10146aeffca  ../stencil/inspect.rs" | shasum -a256 --quiet -c -
echo "e472b070aaadac6ece8a61ef5d660a87b237183262a8300543630cd5fa893a9b  ../mounts/artwork.py" | shasum -a256 --quiet -c -
)
# Compare ordinary X2 flashes to exact Excellon hits. U4's nine custom
# regions and all drills in their guard area are checked separately.
mkdir -p source/stencil source/mounts plated/art
cp "$here/../mounts/artwork.py" source/mounts/
sed 's/("R8", "trial", "moved", "j7")/("plated",)/' "$here/../stencil/readback.py" >source/stencil/readback.py
cp -R balanced/plots/. plated/art/
sh "$here/region.sh" plated/art/controller-F_Paste.gtp plated/art/controller-PTH.drl >region
cmp region "$here/u4.txt"
sed -e '/^%AMFreePoly0/,/^G04 Aperture macros list end/{ /^G04 Aperture macros list end/!d; }' \
    -e '/^%ADD.*FreePoly/d' -e '/^D46\*/,/^D55\*/{ /^%TO.C,U4\*/b
    /^D55\*/!d; }' balanced/plots/controller-F_Paste.gtp >plated/art/controller-F_Paste.gtp
python3 -IB source/stencil/readback.py
sed '/^fn inspect(/,$d' "$here/../stencil/inspect.rs" >regular.rs
cat >>regular.rs <<'RS'
fn main() {
    let mut holes=BTreeSet::new();
    let mut layers=BTreeMap::new();
    let data=fs::read_to_string("plated.art").unwrap();
    for line in data.lines(){
        let r:Vec<_>=line.split('\t').collect();
        match r[..] {
            [l@("Mask"|"Paste"),face@("F"|"B"),id,_,_,_,_,_] => {
                assert!(layers.entry((l,face)).or_insert_with(BTreeSet::new).insert((id,shape(&r,3))));
            }
            ["ViaDrill","Plated",x,y,"300000"]=>assert!(holes.insert((x.parse::<i64>().unwrap(),y.parse::<i64>().unwrap()))),
            ["ComponentDrill",..]=>(),
            _=>panic!("bad row")
        }
    }
    assert_eq!(holes.len(),1334);
    assert_eq!(layers.len(),4);
    for ((layer,face),flashes) in layers {
        let mut unique=BTreeSet::new();
        let mut n=0;
        let mut j16=0;
        let mut j16_clear=i64::MAX;
        for &(id,m) in &flashes{
            j16+=usize::from(id=="J16");
            for &p in &holes{
                if m.touches(p,300000) {
                    assert_ne!(id,"J16");
                    n+=1;
                    unique.insert(p);
                }
                if id=="J16"{
                    j16_clear=j16_clear.min(((m.distance2(p) as f64).sqrt()*0.5).floor() as i64-m.r-150000);
                }
            }
        }
        let (windows,count)=match (layer,face) {
            ("Mask","F")=>(1057,166), ("Mask","B")=>(76,0),
            ("Paste","F")=>(983,154), ("Paste","B")=>(16,0), _=>unreachable!(),
        };
        assert_eq!((flashes.len(),n,unique.len()),(windows,count,count));
        if face=="F" {
            assert_eq!((j16,j16_clear),(4,742365));
        } else {
            assert_eq!(j16,0);
        }
        println!("{layer} {face} ordinary flashes {windows} via overlaps {count}");
    }
}
RS
rustc -Adead_code -Dwarnings --edition 2021 -C overflow-checks=yes regular.rs -o regular
./regular
# Challenge one J16 mask hit by moving a drill onto its pad.
awk -F '\t' 'BEGIN {OFS="\t"} $1=="ViaDrill" && !n++ {$3=220600000;$4=74150000} {print}' plated.art >changed
mv plated.art original.art
mv changed plated.art
if ./regular >unexpected 2>reject; then exit 1;fi
grep -q 'J16' reject
mv original.art plated.art
echo 'The closest plotted via edge clears J16 mask and paste by 0.742365 mm. The artificial collision was rejected.'
