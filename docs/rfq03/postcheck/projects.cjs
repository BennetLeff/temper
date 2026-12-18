"use strict";

function check(ok, message) { if (!ok) throw Error(message); }
function index(contents) {
    const rows = new Map();
    for (const line of contents.trimEnd().split("\n")) {
        const m = /^([0-9a-f]{64})  (?:\.\/)?([a-zA-Z0-9._/-]+)$/.exec(line);
        check(m && !m[2].startsWith("/") && !m[2].includes("..") &&
              !rows.has(m[2]), "Invalid or repeated manifest entry");
        rows.set(m[2], m[1]);
    }
    return rows;
}
function project(read, study) {
    const pins = index(read(study + "/trial.sha256"));
    const common = index(read("postcheck/common.sha256"));
    const side = index(read("j16parts/sidecars.sha256"));
    const lib = index(read("sourceboard/library.sha256"));
    check(pins.size===3 && lib.size===2 && side.size===44 && common.size===47, "Wrong manifest size");
    check(side.delete("original.pro") && side.has("expanded"), "Missing project input");
    const included = new Set();
    for (const [name,sha] of [...side, ...lib, ...pins]) {
        if (name === "controller.kicad_pcb") continue;
        const key = name === "expanded" ? "controller.kicad_pro" : name;
        check(!included.has(key) && common.get(key)===sha, "Mismatched companion: "+key);
        included.add(key);
    }
    check(included.size===47 && pins.has("controller.kicad_pcb"), "Incomplete project");
    common.set("controller.kicad_pcb",pins.get("controller.kicad_pcb"));
    return common;
}

function same(expected, observed) {
    return observed.size===expected.size &&
        [...expected].every(([name,sha]) => observed.get(name)===sha);
}

function test(read) {
    const a = project(read,"sourceboard"), b = project(read,"tailmove");
    check(same(a,new Map(a)) && same(b,new Map(b)) && !same(a,b), "Unexpected variant");
    const right = new Map(b);
    right.delete("fp-lib-table");
    check(!same(b,right), "Missing footprint table accepted");
    right.set("fp-lib-table", "symlink");
    check(!same(b,right), "Unexpected link accepted");
    for (const path of ["controller.kicad_sch","controller.kicad_pro","Ctl.kicad_sym","extra.gbr"])
        check(!same(a, new Map(a).set(path, "0".repeat(64))), "Invalid entry accepted: "+path);
    return [a,b];
}

if (typeof module !== "undefined" && require.main === module) {
    const fs = require("node:fs");
    const path = require("node:path");
    const crypto = require("node:crypto");
    const paths = process.argv.slice(2);
    check(paths.length===0 || paths.length===2,"Pass both project directories or neither");
    const sets = test(k=>fs.readFileSync(path.join(__dirname,"..",k),"utf8"));
    console.log("Two PCB manifests, 47 common files and seven controls verified.");
    for (const [i,root] of paths.entries()) {
        const found = new Map();
        function walk(sub) {
            const here = path.join(root, sub);
            check(fs.lstatSync(here).isDirectory(),"Expected a real directory: "+here);
            for (const entry of fs.readdirSync(here,{withFileTypes:true})) {
                const key = path.posix.join(sub,entry.name);
                if (entry.isDirectory() && [...sets[i].keys()].some(k=>k.startsWith(key+"/"))) {
                    walk(key);
                    continue;
                }
                check(entry.isFile() && sets[i].has(key), "Unexpected project entry: "+key);
                const data = fs.readFileSync(path.join(root,key));
                found.set(key,crypto.createHash("sha256").update(data).digest("hex"));
            }
        }
        walk("");
        check(same(sets[i],found),"Mismatched project: "+root);
        console.log("Verified all 48 files in "+root);
    }
}
