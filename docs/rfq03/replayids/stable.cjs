"use strict";

// Pin only generated identities. KiCad, not this index, serializes the board.
const fs = require("node:fs");
const crypto = require("node:crypto");
const { ids, item, inventory } = require("./audit.cjs");
const originalHash = "6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea";
const combinedHash = "dda3819a7ca128d7680724bd2ec545003955be3037a7d1f09c75a1e6cc6d50a7";

function sha(data) {
    return crypto.createHash("sha256").update(data).digest("hex");
}
function checked(path, digest) {
    const bytes = fs.readFileSync(path);
    if (sha(bytes) !== digest) throw Error("wrong board " + path);
    return bytes.toString("utf8");
}
const fitting = require.main === module && ["fit", "fit-index"].includes(process.argv[2]);
const stage = fitting ? {
    total: 14128, segment: 211, zone: 80, table: "j3fit.tsv",
    pin: "f91fbf53c8abf673f423f1016d4ea150dd33f22128062061649d198aa0708b2b",
} : { total: 14154, segment: 269, zone: 106, table: "combined.tsv", pin: combinedHash };

function records(text, original) {
    const data = inventory(text, original);
    const c = data.counts;
    if (data.all.size !== stage.total || c.segment !== stage.segment || c.zone !== stage.zone || c.via !== 4)
        throw Error("unexpected inventory for " + stage.table);
    return data;
}

// Use the retained U159 board only to reproduce the small identity table.
function index(reference, original) {
    const rows = [];
    for (const [key, record] of records(reference, original).records) {
        if (record.generated)
            rows.push([record.type, sha(key), record.id].join("\t"));
    }
    return rows.sort().join("\n") + "\n";
}

function restore(text, original, table) {
    const known = new Map();
    const targets = new Set();
    for (const line of table.trimEnd().split("\n")) {
        const [type, hash, id] = line.split("\t");
        if (!/^[0-9a-f]{64}$/.test(hash) ||
            !/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(id) ||
            original.has(id) || targets.has(id) || known.has(hash))
            throw Error("invalid or duplicate identity");
        known.set(hash, { id, type });
        targets.add(id);
    }
    const data = records(text, original);
    let pos = 0, changed = 0;
    const result = text.replace(item, block => {
        const key = data.order[pos++];
        const source = data.records.get(key);
        if (!source.generated) return block;
        const hash = sha(key);
        const target = known.get(hash);
        if (!target || source.type !== target.type) throw Error("unrecognized " + source.type + " " + hash);
        known.delete(hash);
        if (source.id === target.id) return block;
        if (targets.has(source.id) || data.all.has(target.id))
            throw Error("historical identity belongs to a different item");
        changed++;
        return block.replace('(uuid "' + source.id + '")', '(uuid "' + target.id + '")');
    });
    if (known.size || pos !== data.order.length || index(result, original) !== table)
        throw Error("incomplete identity assignment");
    return { result, changed };
}

function run(args) {
    if (args.length !== 3) throw Error("expected mode, original PCB and scratch PCB");
    const [mode, src, input] = args;
    const original = ids(checked(src, originalHash));
    if (mode === "index" || mode === "fit-index") {
        process.stdout.write(index(checked(input, stage.pin), original));
    } else if (mode === "restore" || mode === "fit") {
        if (!fs.existsSync(".scratch") || input !== "controller.kicad_pcb")
            throw Error("use the disposable U159 board");
        const { result, changed } = restore(fs.readFileSync(input, "utf8"), original,
            fs.readFileSync(__dirname + "/" + stage.table, "utf8"));
        fs.writeFileSync("ordered.kicad_pcb", result, { flag: "wx" });
        console.log("Matched " + (stage.zone + stage.segment + 4) + " generated items and restored " + changed + " identities.");
    } else throw Error("unknown mode");
}
module.exports = { restore, index, checked, originalHash, combinedHash };
if (require.main === module) run(process.argv.slice(2));
