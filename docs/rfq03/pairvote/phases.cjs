// Ideal second-edge timing for the paired approval experiment.
// The first usable edge is strictly after t=0. Keep ties undecided.
// Run with node phases.cjs
"use strict";

function enumerate(periodA, periodB, delay) {
    const window = delay - 500;
    const counts = Array.from({ length: 3 }, () => [0, 0, 0]);
    for (let a = 1; a <= periodA; a++) {
        for (let b = 1; b <= periodB; b++) {
            const dis = a + periodA;
            const mask = b + periodB;
            [Math.max(dis, mask), mask, dis].forEach((ready, i) => {
                counts[i][1 + Math.sign(ready - window)]++;
            });
        }
    }
    // Independently count phase offsets below strict and inclusive cutoffs.
    const cardinality = (period, cutoff) => Math.max(0, Math.min(period, cutoff - period));
    function totals(cutoff) {
        const a = cardinality(periodA, cutoff);
        const b = cardinality(periodB, cutoff);
        return [a * b, periodA * b, a * periodB];
    }
    const before = totals(window - 1);
    const inclusive = totals(window);
    counts.forEach(([early, tie, late], i) => {
        if (early !== before[i] || early + tie !== inclusive[i] ||
            late !== periodA * periodB - inclusive[i]) throw Error("phase count drift");
    });
    return counts;
}

function report() {
    const lines = ["delay_ns\tpath\tready_first\ttie\tguard_first"];
    for (const delay of [510, 750, 900, 1100]) {
        const labels = ["both", "dis_bypassed", "mask_bypassed"];
        enumerate(250, 263, delay).forEach((counts, i) => {
            lines.push([delay, labels[i], ...counts].join("\t"));
        });
    }
    return lines.join("\n") + "\n";
}

process.stdout.write(report());
