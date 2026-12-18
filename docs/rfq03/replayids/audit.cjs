// Standalone diagnostic for the two KiCad 10.0.4 controller checkpoints.
// Never edits the inputs or relaxes any of the production replay guards.
"use strict";

function requireMatch(ok, reason) {
    if (!ok) throw new Error(reason);
}

const uuid = /\(uuid "([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})"\)/g;
const item = /^\t\((segment|via|zone)\n[\s\S]*?^\t\)$/gm;

function ids(text) {
    const list = Array.from(text.matchAll(uuid), m => m[1]);
    const unique = new Set(list);
    requireMatch(unique.size === list.length, "duplicate UUID");
    return unique;
}

function inventory(text, original) {
    const all = ids(text);
    const records = new Map();
    const order = [];
    const counts = { segment: 0, via: 0, zone: 0 };
    const rest = text.replace(item, (block, type) => {
        const found = [...block.matchAll(uuid)];
        requireMatch(found.length === 1, "unexpected item format");
        const id = found[0][1];
        const generated = !original.has(id);
        // Preserve every byte except one generated identity. In particular, include
        // complete filled polygons, net names, widths, endpoints and layer names.
        const key = generated ? block.replace(found[0][0], "<generated-id>") : block;
        requireMatch(!records.has(key), "ambiguous item geometry");
        if (generated) counts[type]++;
        records.set(key, { block, id, generated, type });
        order.push(key);
        return "\t(" + type + " <checked>)";
    });
    return { all, records, order, counts, rest };
}

function compare(original, reference, fresh, expected) {
    const originalIds = ids(original);
    const a = inventory(reference, originalIds);
    const b = inventory(fresh, originalIds);
    for (const rec of [a, b]) {
        requireMatch(rec.all.size === expected.total, "board identity count");
        for (const kind of ["segment", "via", "zone"]) {
            requireMatch(rec.counts[kind] === expected[kind], "generated " + kind + " count");
        }
    }
    requireMatch(a.rest === b.rest, "non-route contents or item slots differ");
    const mapping = [];
    let reordered = 0, next = 0;
    const recovered = fresh.replace(item, () => {
        const position = next++;
        const key = a.order[position];
        const source = b.records.get(key);
        const target = a.records.get(key);
        requireMatch(source && target, "changed item geometry, fill, net or original ID");
        if (key !== b.order[position]) reordered++;
        if (source.id === target.id) return source.block;
        requireMatch(source.generated && target.generated, "original UUID changed");
        requireMatch(!a.all.has(source.id) && !b.all.has(target.id), "cross-assigned UUID");
        mapping.push([source.id, target.id]);
        return source.block.replace(uuid, '(uuid "' + target.id + '")');
    });
    requireMatch(next === a.order.length && recovered === reference, "byte comparison failed");
    return { reordered, mapping };
}

function run(args) {
    const fs = require("node:fs");
    const crypto = require("node:crypto");
    const pins = {
        joined: "e08ddd82b7ff6bdcbb166dd0611eebd38434ead89f93dabf2b593e1bb7d20334",
        rim: "b538e8fef3a50fcc76321904b78a36ecf0a601a2d0c85f2b36a7201183349d74",
    };
    function read(path, pin) {
        const raw = fs.readFileSync(path);
        const hash = crypto.createHash("sha256").update(raw).digest("hex");
        if (pin) requireMatch(hash === pin, "reference digest mismatch " + path);
        const text = raw.toString("utf8");
        requireMatch(Buffer.from(text).equals(raw), "invalid UTF-8 " + path);
        return text;
    }
    requireMatch(args.length === 3, "usage: node audit.cjs ORIGINAL_PCB RETAINED_DIR FRESH_DIR");
    const [board, retained, fresh] = args;
    const original = read(board, "6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea");
    const observed = {};
    const expected = { total: 14154, segment: 269, via: 4, zone: 106 };
    for (const [name, pin] of Object.entries(pins)) {
        const rel = "/" + name + "/balanced/controller.kicad_pcb";
        const result = compare(original, read(retained + rel, pin), read(fresh + rel), expected);
        observed[name] = { reordered: result.reordered, changedIds: result.mapping.length };
        const pairs = result.mapping.map(row => row.join("\t")).sort();
        if (name === "joined") observed.mapping = pairs;
        else requireMatch(JSON.stringify(observed.mapping) === JSON.stringify(pairs),
            "different identity changes across joined and rim");
    }
    console.log(JSON.stringify(observed, null, 2));
}

module.exports = { compare, inventory, ids, item };
if (require.main === module) run(process.argv.slice(2));
