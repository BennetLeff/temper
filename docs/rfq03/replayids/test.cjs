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
const counts = { total: 5, segment: 2, zone: 1 };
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
const known = Array.from({length: 13795}, (_, i) => i < 5441
    ? replace(fixed, token(i))
    : '\t(gr_text "fixture"\n\t\t(uuid "' + token(i) + '")\n\t)');
const generated = Array.from({length: 359}, (_, i) => {
    const block = i < 253 ? left.replace(/\(width [^)]*\)/, "(width " + (i+1) + ")")
        : outline.replace("(xy 1 0)", "(xy " + i + " 0)");
    return replace(block, token(20000+i));
});
const renew = generated.map((block,i) => replace(block, token(30000+i)));
const baseline = pcb(...known);
const trial = compare(baseline, pcb(...known, ...generated),
    pcb(...known, ...renew.slice(0,253).reverse(), ...renew.slice(253).reverse()),
    {total: 14154, segment: 253, zone: 106});
if (trial.mapping.length !== 359 || trial.reordered !== 358) throw Error("full-size mismatch");
console.log("Recovered the 359 generated IDs in the 14,154-ID synthetic fixture.");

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
