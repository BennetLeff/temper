"use strict";

// Exercise the restoration against a real, pinned U159. All mutations stay in memory.
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { ids, inventory, item, compare } = require("./audit.cjs");
const { index, checked, restore, originalHash, combinedHash } = require("./stable.cjs");
const [src, ref] = process.argv.slice(2);
const frozen = checked(src, originalHash);
const original = ids(frozen);
const board = checked(ref, combinedHash);
const table = readFileSync(__dirname + "/combined.tsv", "utf8");
assert.equal(index(board, original), table);
const restored = restore(board, original, table);
assert.equal(restored.changed, 0);
assert.ok(restored.result === board);

const data = inventory(board, original);
const groups = { segment: [], via: [], zone: [] };
let count = 0;
const generated = [...data.records.values()].filter(x => x.generated);
for (const { type, block, id } of generated) {
    const tmp = "aabbccdd-0000-4700-8000-" + String(++count).padStart(12, "0");
    groups[type].push(block.replace(id, tmp));
}
let pos = 0;
const scrambled = board.replace(item, (block, type) =>
    data.records.get(data.order[pos++]).generated ? groups[type].pop() : block);
const recovered = restore(scrambled, original, table);
assert.equal(recovered.changed, 379);
const check = compare(frozen, board, recovered.result,
    {total: 14154, segment: 269, via: 4, zone: 106});
assert.equal(check.mapping.length, 0);
assert.equal(check.reordered, 378);

let rejected = 0;
function reject(candidate, ledger = table) {
    assert.ok(candidate !== board || ledger !== table);
    assert.throws(() => restore(candidate, original, ledger), /identity|geometry|UUID|unrecognized|inventory|assignment/);
    ++rejected;
}
function change(type, before, after) {
    const { block } = generated.find(x => x.type === type && x.block.includes(before));
    reject(board.replace(block, block.replace(before, after)));
}
change("segment", "(width 0.4)", "(width 0.41)");
change("segment", "(start 203 ", "(start 202 ");
change("segment", '"selv_gnd"', '"bias_good_j4"');
change("segment", '"B.Cu"', '"F.Cu"');
change("via", "(drill 0.3)", "(drill 0.31)");
change("via", "(at 212.47 ", "(at 212.48 ");
change("zone", "(clearance 0.195)", "(clearance 0.194)");
change("zone", "(xy 177 38.613815)", "(xy 177 38.613816)");
const [a, b] = generated;
const fixed = [...data.records.values()].find(x => !x.generated);
reject(board.replace(a.block, ""));
reject(board.replace(a.block, b.block.replace(b.id, a.id)));
reject(board.replace(a.id, b.id));
reject(board.replace(fixed.id, "aabbccdd-0000-4700-8000-000000000000"));
reject(board.replace(a.id, "swap").replace(b.id, a.id).replace("swap", b.id));
reject(board, table.slice(table.indexOf("\n") + 1));
reject(board, table.replace(a.id, fixed.id));
reject(board, table.replace(a.id, b.id));
reject(board, table.replace(/^segment/, "via"));
console.log("U537 verified all 379 regenerated identities, 378 reordered items and " + rejected + " negative controls.");
