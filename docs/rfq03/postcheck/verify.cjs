"use strict";

// Review only. Dimensions in mm. No board generation or manufacturing export.
const inputs = {
    "tailmove/route.patch": "--- a/controller.kicad_pcb\n+++ b/controller.kicad_pcb\n@@ -76147 +76147 @@\n-\t\t(at 206.87 25.432)\n+\t\t(at 206.87 25.512)\n@@ -77408 +77408 @@\n-\t\t(at 213.17 25.432)\n+\t\t(at 213.17 25.512)\n@@ -84576 +84576 @@\n-\t\t(start 207.57 25.432)\n+\t\t(start 207.57 25.512)\n@@ -84584 +84584 @@\n-\t\t(start 213.87 25.432)\n+\t\t(start 213.87 25.512)\n@@ -126309 +126309 @@\n-\t\t(end 212.47 25.432)\n+\t\t(end 212.47 25.512)\n@@ -131374 +131374 @@\n-\t\t(end 206.17 25.432)\n+\t\t(end 206.17 25.512)\n",
    "tailmove/trial.sha256": "b3a1d30bbc506c1f937ef3678c9f612ab4c0daf2473b4210485cc7c43ac45bce  controller.kicad_pcb\n0084e33bfd5ccd8da228e9ea1153a69283685148a09d5b1b9b6c504a51cd87b9  controller.kicad_sch\nccb7f4864878b2656a2a8a3e38f90a437796a81476a066f9ece44ee5da0d3885  controller.kicad_dru\n",
    "j3gap/pivots.tsv": "ref\tx_mm\ty_mm\tnominal_deg\tradius_bound_mm\nC42\t203.175000\t21.655000\t180.0\t0.894428191\nC43\t208.845000\t21.614000\t0.0\t0.894428191\nC44\t211.845000\t21.614000\t0.0\t0.894428191\nC45\t216.635000\t21.650000\t0.0\t0.894428191\nD2\t206.870000\t25.432000\t0.0\t0.894428325\nD3\t210.350000\t25.525000\t0.0\t0.894428325\nD4\t213.170000\t25.432000\t0.0\t0.894428325\nD5\t216.420000\t25.257000\t0.0\t0.894428325\nJ3\t206.250000\t23.570875\t0.0\t10.514871422\n",
    "j3gap/poses.tsv": "angle_deg\tC44_J3_mm\n0.250\t1.012445560\n0.327\t1.004914627\n0.500\t0.987983137\n",
    "sourceboard/trial.sha256": "e9875429f8a6d2eb3fc9143f3aef6f16053d9ba0a726d698dcd44c886a00345e  controller.kicad_pcb\n0084e33bfd5ccd8da228e9ea1153a69283685148a09d5b1b9b6c504a51cd87b9  controller.kicad_sch\nccb7f4864878b2656a2a8a3e38f90a437796a81476a066f9ece44ee5da0d3885  controller.kicad_dru\n"
};
const shiftedHash = "b3a1d30bbc506c1f937ef3678c9f612ab4c0daf2473b4210485cc7c43ac45bce";
const fixed = n => n.toFixed(6);
function check(ok, msg) { if (!ok) throw Error(msg); }

function solve(records) {
    for (const [name, source] of Object.entries(inputs))
        check(records[name] === source, "Changed input: " + name);
    const patch = records["tailmove/route.patch"].trimEnd().split("\n").slice(2);
    const points = new Map();
    check(patch.length === 18, "Expected six individual changes");
    for (let i=0;i<patch.length;i+=3) {
        const old = /^-\s+\((at|start|end) (\d+\.\d+) (\d+\.\d+)\)$/.exec(patch[i+1]);
        const next = /^\+\s+\((at|start|end) (\d+\.\d+) (\d+\.\d+)\)$/.exec(patch[i+2]);
        check(old && next && old[1] === next[1] && old[2] === next[2], "Changed X or role");
        const x = Math.round(Number(old[2])*1000);
        check(!points.has(x), "Repeated endpoint");
        points.set(x, [old[1],Math.round(Number(old[3])*1000),Math.round(Number(next[3])*1000)]);
    }
    const rows = records["j3gap/pivots.tsv"].trimEnd().split("\n").slice(1);
    const parts = rows.map(line => {
        const [name, x, y] = line.split("\t");
        return {name, x:Number(x), y:Number(y)};
    });
    const header = parts.pop();
    check(header.name === "J3" && parts.length === 8, "Unexpected pivot set");
    for (const name of ["D2","D4"]) {
        const part = parts.find(b => b.name === name);
        for (const [dx, role] of [[0,"at"],[-700,"end"],[700,"start"]]) {
            const [kind,before,after] = points.get(Math.round(part.x*1000)+dx);
            check(kind === role && before === Math.round(part.y*1000) &&
                after-before === 80, "Unexpected diode placement or trace");
        }
    }
    const angle = Math.PI / 360, guard = .000001;
    const axisTravel = Math.hypot(7.5 * (1-Math.cos(angle)), .1 + 7.5 * Math.sin(angle));
    const half = .32 * (Math.cos(angle) + Math.sin(angle));
    // Slightly enlarge the 1.6 by 0.8 nominal SMD boxes before rotating.
    const ax = .800001 + .400001 * angle, ay = .400001 + .800001 * angle;
    const tails = Array.from({length:4}, (_,j) => {
        const x = header.x + 2.5*j;
        const bend = j === 0 || j === 3 ? .300 : 0;
        return {name:"J3." + (j+1), left:x-half, right:x+half,
            top:header.y-half-bend, bottom:header.y+half};
    });
    function gap(a, b) {
        return Math.hypot(Math.max(0, a.left-b.right, b.left-a.right),
            Math.max(0, a.top-b.bottom, b.top-a.bottom));
    }
    function limits(d2um, d4um, postError = .100) {
        const boxes = parts.map(({name, x, y}) => {
            y += (name === "D2" ? d2um : name === "D4" ? d4um : 0) / 1000;
            return {name, left:x-ax, right:x+ax, top:y-ay, bottom:y+ay};
        });
        const groups = {edge:[], smd:[], tail:[]};
        for (const [i,b] of boxes.entries()) {
            groups.edge.push([b.top - 20 - .200 - guard, b.name]);
            for (const other of boxes.slice(i+1))
                groups.smd.push([gap(b,other) - .200 - guard, b.name + "/" + other.name]);
            for (const t of tails)
                groups.tail.push([gap(b,t) - .100 - postError - guard, b.name + "/" + t.name]);
        }
        check(groups.edge.length === 8 && groups.smd.length === 28 &&
            groups.tail.length === 32, "Incomplete comparisons");
        const minima = Object.values(groups).map(g => g.sort((a,b) => a[0]-b[0])[0]);
        return {pass:minima.every(([d]) => d >= 1), minima};
    }
    const valid = [];
    for (let um=0;um<=80;um++) if (limits(um,um).pass) valid.push(um);
    check(valid.length === 12 && valid.every((x,i)=>x===i+69), "Unexpected feasible set");
    const bad = [[0,0], [0,80], [80,0], [68,80], [80,68], [80,80,.111]];
    for (const args of bad) check(!limits(...args).pass, "Accepted out-of-bounds model case");
    check(limits(69,69).pass && limits(80,80).pass, "Lost model controls");
    const straight = Math.hypot(.64,.64), bent = Math.hypot(.64,.94);
    check(straight > .90 && straight < .95 && bent > 1, "Post diagonal");
    const bore = 2 * Math.hypot(.32,.37);
    check(.95 < bore && bore < 1 && axisTravel > .165, "Witness feasibility");
    const witness = parts.find(p=>p.name==="D2").y - header.y - .4 - .32 - .1 - .05;
    check(fixed(witness) === "0.991125" && fixed(witness+.08)==="1.071125", "Changed witness");
    const out = ["equal_shift_um\tpost_error_mm\tedge_mm\tsmd_mm\ttail_mm\tlimiting_tail\tmeets_model"];
    for (const [um, motion] of [[0,.030],[0,.100],[68,.100],[69,.100],[80,.100],[80,.111]]) {
        const {pass,minima} = limits(um,um,motion);
        out.push([um,motion.toFixed(3),...minima.map(([d])=>fixed(d)),minima[2][1],pass].join("\t"));
    }
    return out.join("\n") + "\n";
}

function trial(read) {
    const supplied = Object.fromEntries(Object.keys(inputs).map(key => [key,read(key)]));
    const result = solve(supplied);
    for (const name of Object.keys(inputs)) {
        let rejected = false;
        try { solve({...supplied,[name]: supplied[name].slice(0,-1)}); }
        catch (e) { rejected = e.message === "Changed input: " + name; }
        check(rejected, "Failed to reject truncated input");
    }
    return result;
}
if (typeof module !== "undefined" && require.main === module) {
    const fs = require("node:fs");
    const path = require("node:path");
    const argv = process.argv.slice(2);
    check(argv.length === 0 || argv.length === 2, "Pass both review PCB files or neither");
    const result = trial(key => fs.readFileSync(path.join(__dirname, "..", key), "utf8"));
    check(result === fs.readFileSync(path.join(__dirname, "results.tsv"), "utf8"), "Result drift");
    if (argv.length) {
        const crypto = require("node:crypto");
        const expected = [inputs["sourceboard/trial.sha256"].slice(0,64), shiftedHash];
        argv.forEach((file,i) => check(crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex")
            === expected[i], "Unexpected review PCB: " + file));
        console.log("Both supplied PCB identities match.");
    }
    process.stdout.write(result);
    console.log("U608 verified the 68 box comparisons, six geometric failures and five input controls. Hold.");
}
