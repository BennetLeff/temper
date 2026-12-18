"use strict";

// Read-only attribution for older captures. This is never an acceptance check.
const fs = require("node:fs");
const assert = require("node:assert/strict");
const { compare, item } = require("./audit.cjs");
const { checked, originalHash } = require("./stable.cjs");
const read = p => fs.readFileSync(p,"utf8");

// Remove only strictly intermediate points on horizontal or vertical edges.
// Test exact coordinate strings and safe integer nanometres, never a tolerance.
function fill(text) {
    let redundant = 0;
    function middle(a,b,c) {
        return [0,1].some(i => {
            const j = 1 - i;
            if (a[i] !== b[i] || b[i] !== c[i]) return false;
            const [p,q,r] = [a,b,c].map(t => {
                const [mm,frac=""] = t[j].split(".");
                const n = Number(mm + frac.padEnd(6,"0"));
                assert.ok(Number.isSafeInteger(n));
                return n;
            });
            return (p < q && q < r) || (r < q && q < p);
        });
    }
    const result = text.replace(item, (block,type) => {
        if (type !== "zone") return block;
        return block.replace(/^\t\t\(filled_polygon\n[\s\S]*?^\t\t\)$/gm, polygon =>
            polygon.replace(/\(pts\n((?:\s*\(xy [^()]+\))+\s*)\)/g, (_,points) => {
                const stack = [];
                for (const entry of points.matchAll(/\(xy ([^ ]+) ([^()]+)\)/g)) {
                    const point = entry.slice(1);
                    assert.ok(point.every(s => /^-?\d+(?:\.\d{1,6})?$/.test(s)));
                    while (stack.length>1 && middle(stack.at(-2),stack.at(-1),point)) {
                        stack.pop();
                        redundant++;
                    }
                    stack.push(point);
                }
                return "(pts " + stack.map(pair=>pair.join(",")).join(" ") + ")";
            }));
    });
    return { result, redundant };
}

// Only the prefix before the first region uses these contiguous absolute
// flashes and independent start/end pairs. Keep every state boundary.
function artwork(data) {
    const cut = data.indexOf("\nG36*\n");
    assert.ok(cut > 0);
    const prefix = data.slice(0,cut+1);
    assert.ok(prefix.includes("%FSLAX46Y46*%\n") && prefix.includes("%LPD*%\nG01*\n"));
    assert.ok(!/^(?:G0[23]\*|%LPC\*%)/m.test(prefix));
    const commands = [];
    const normal = prefix.replace(/^(?:X-?\d+Y-?\d+D03\*\n)+|^(?:X-?\d+Y-?\d+D02\*\nX-?\d+Y-?\d+D01\*\n)+/gm,
        run => {
            const rows = run.match(/X-?\d+Y-?\d+D03\*\n|X-?\d+Y-?\d+D02\*\nX-?\d+Y-?\d+D01\*\n/g);
            assert.equal(rows.join(""),run);
            commands.push(...rows);
            return rows.sort().join("");
        });
    assert.ok(!normal.replace(/X-?\d+Y-?\d+D0[23]\*\n(?:X-?\d+Y-?\d+D01\*\n)?/g,"").includes("D01*"));
    return { normal: normal + data.slice(cut+1), commands };
}
function plots(left,right) {
    const a=artwork(left), b=artwork(right);
    assert.ok(a.normal===b.normal,"artwork differs beyond ordering inside a fixed state");
    const moved={flash:0,stroke:0};
    a.commands.forEach((cmd,i)=>{
        if(cmd!==b.commands[i]) moved[cmd.endsWith("D03*\n")?"flash":"stroke"]++;
    });
    return moved;
}
function recover(original, earlier, fresh) {
    const a=fill(earlier), b=fill(fresh);
    const c=compare(original,a.result,b.result,{total:14154,segment:269,via:4,zone:106});
    return {count:c.mapping.length, positions:c.reordered, extraStraightPoints:a.redundant-b.redundant,
        pairs:c.mapping.map(row=>row.join("\t")).sort()};
}
if (require.main === module) {
    const [src,ref,test] = process.argv.slice(2);
    const original=checked(src,originalHash);
    const pins = {
        joined:["e08ddd82b7ff6bdcbb166dd0611eebd38434ead89f93dabf2b593e1bb7d20334",
                "95e0e10c874b627852e0a6cbfa8a67e3e683767a72936b1a84ec21b38f1080ff"],
        rim:["b538e8fef3a50fcc76321904b78a36ecf0a601a2d0c85f2b36a7201183349d74",
             "2410dd8522424f7dba04f2cff6aa0687c5d7dfa9f2074ca920c8399920c0d028"]
    };
    let preceding;
    for(const [key,[pcb,plot]] of Object.entries(pins)) {
        const name="/"+key+"/balanced/controller.kicad_pcb", back="/"+key+"-back.gbl";
        const {pairs,...stats}=recover(original,checked(ref+name,pcb),read(test+name));
        if(preceding) assert.deepEqual(preceding,pairs);
        preceding=pairs;
        const moved=plots(checked(ref+"/rim"+back,plot),read(test+back));
        console.log(key,JSON.stringify({...stats,moved}));
    }
}
module.exports={fill,plots,recover};
