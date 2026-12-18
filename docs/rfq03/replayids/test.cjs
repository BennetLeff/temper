"use strict";
const { compare } = require("./audit.cjs");
const patch = require("node:fs").readFileSync(__dirname + "/../j4split/board.patch", "utf8");
const removed = patch.split("\n").filter(s => s.startsWith("-\t")).map(s => s.slice(1)).join("\n");
const routes = removed.match(/^\t\(segment\n[\s\S]*?^\t\)$/gm);
const [via] = removed.match(/^\t\(via\n[\s\S]*?^\t\)$/gm);
const [fixed, left, right] = routes.slice(-3);
const id = b => b.match(/\(uuid "([^"]+)"\)/)[1];
const replace = (block, x) => block.replace(id(block), x);
const outline = '\t(zone\n\t\t(net "GND")\n\t\t(uuid "84040b9b-142d-4683-a14f-94b20eb327b7")\n' +
    '\t\t(filled_polygon\n\t\t\t(pts (xy 0 0) (xy 1 1) (xy 1 0))\n\t\t)\n\t)';
const alt = (i) => "11111111-1111-4123-baaa-00000000000" + i;
const pcb = (...blocks) => ["(kicad_pcb", ...blocks, ")", ""].join("\n");
const original = pcb(via, fixed);
const saved = pcb(via, fixed, left, right, outline);
const fresh = pcb(via, replace(right, alt(1)), fixed, replace(left, alt(2)), replace(outline, alt(3)));
const counts = { total: 5, segment: 2, via: 0, zone: 1 };
const test = (candidate, prior = saved) => compare(original, prior, candidate, counts);
if (test(saved).mapping.length || test(saved).reordered) throw Error("self comparison");
const restored = test(fresh);
if (restored.reordered !== 3 || restored.mapping.length !== 3) throw Error("bad counts");
const reject = [
    fresh.replace("(width 0.15)", "(width 0.16)"),
    fresh.replace("(xy 1 1)", "(xy 1 2)"),
    fresh.replace("(drill 0.3)", "(drill 0.4)"),
    fresh.replace(id(fixed), alt(4)),
    fresh.replace(alt(1), alt(3)),
    fresh.replace(alt(1), id(left)),
    fresh.replace('"In3.Cu"', '"In2.Cu"'),
    fresh.replace(/(\(start )[\d.]+/, "$1-99"),
    fresh.replaceAll("bias_good_j4", "permit"),
    fresh.replace(replace(right, alt(1)), replace(left, alt(1))),
    fresh.replace(replace(right, alt(1)), ""),
    fresh.replace("kicad_pcb", "other"),
];
for (const [index, candidate] of reject.entries()) {
    if (candidate === fresh) throw Error("inactive mutation " + index);
    let denied = false;
    try { test(candidate); } catch { denied = true; }
    if (!denied) throw Error("accepted mutation " + index);
}
console.log("Two positive fixtures and " + reject.length + " negative fixtures passed.");

// Exercise the observed U217 identifier counts with generated records.
// This scale check contains no production board or captured fill data.
const token = i => "22334455-6677-4a00-8000-" + String(i).padStart(12,"0");
const known = Array.from({length: 13775}, (_, i) => i < 5425
    ? replace(fixed, token(i))
    : '\t(gr_text "fixture"\n\t\t(uuid "' + token(i) + '")\n\t)');
const generated = Array.from({length: 379}, (_, i) => {
    const block = i >= 375 ? via.replace("(at 30.5 73.2)", "(at " + i + " 73.2)") : i < 269 ? left.replace(/\(width [^)]*\)/, "(width " + (i+1) + ")")
        : outline.replace("(xy 1 0)", "(xy " + i + " 0)");
    return replace(block, token(20000+i));
});
const renew = generated.map((block,i) => replace(block, token(30000+i)));
const baseline = pcb(...known);
const trial = compare(baseline, pcb(...known, ...generated),
    pcb(...known, ...renew.slice(0,269).reverse(), ...renew.slice(269,375).reverse(), ...renew.slice(375).reverse()),
    {total: 14154, segment: 269, via: 4, zone: 106});
if (trial.mapping.length !== 379 || trial.reordered !== 378) throw Error("full-size mismatch");
console.log("Recovered the 379 generated IDs in the 14,154-ID synthetic fixture.");

const { instrument } = require("./capture.cjs");
const driver = require("node:fs").readFileSync(__dirname + "/../controller-trials.sh", "utf8");
const call = 'sh "$here/rim/run.sh" "$root"';
const observed = instrument(driver);
const [a,b] = driver.split(call);
if (!observed.startsWith(a) || !observed.endsWith(b) || observed.split(call).length !== 2 ||
    !observed.includes('exit "$rim_status"')) throw Error("unexpected instrumentation");
for (const edited of [driver.replace(call, ""), driver + "\n" + call]) {
    let denied = false;
    try { instrument(edited); } catch { denied = true; }
    if (!denied) throw Error("unrecognized driver accepted");
}
console.log("Matched one U225 call and rejected missing or repeated calls.");

// The legacy diagnosis can classify a collinear vertex or a same-state plot
// permutation. A one-nanometre corner and aperture or net changes must survive.
const assert = require("node:assert/strict");
const { fill, plots } = require("./diagnose.cjs");
const filled = m => outline.replace("(pts ", "(pts\n\t\t\t\t").replace("(xy 1 1)", m);
const straight = filled("(xy 0.5 0)");
const direct = filled("").replace("  ", " ");
assert.equal(fill(straight).redundant, 1);
assert.equal(fill(straight).result, fill(direct).result);
for (const mid of ["(xy 0.5 0.000001)", "(xy 1.1 0)", "(xy 0 0)"])
    assert.equal(fill(filled(mid)).redundant, 0);
const header = "%FSLAX46Y46*%\n%LPD*%\nG01*\nD21*\n%TO.N,sense*%\n";
const f1 = "X12Y-13D03*\n", f2 = "X12Y-14D03*\n";
const s1 = "X15Y-16D02*\nX16Y-16D01*\n", s2 = "X14Y-12D02*\nX16Y-12D01*\n";
const suffix = "%TD*%\nG36*\n" + s1 + s2 + "G37*\nM02*\n";
const ref = header + f1 + f2 + s1 + s2 + suffix;
assert.deepEqual(plots(ref,header+f2+f1+s2+s1+suffix), {flash:2,stroke:2});
for (const bad of [ref.replace("sense","v3v3"),ref.replace("D21","D22"),
    ref.replace("X16","X17"),ref.replace("Y-14","Y-13"),ref.replace(f1,""),
    ref.replace(suffix,suffix.replace(s1+s2,s2+s1))])
    assert.throws(()=>plots(ref,bad));
console.log("Legacy diagnosis preserves off-line points and rejects six changed plots.");
