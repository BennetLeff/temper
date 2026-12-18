// Optional diagnostic launcher. Only a temporary copy of the controller driver changes.
"use strict";

function instrument(driver) {
    const call = 'sh "$here/rim/run.sh" "$root"';
    const lines = driver.split("\n");
    if (lines.filter(s => s === call).length !== 1) throw Error("unexpected U225 entry");
    const additions = [
        "rim_status=0",
        call + " || rim_status=$?",
        "for label in joined rim; do",
        '    src_file="$label/balanced/controller.kicad_pcb"',
        '    if test -f "$src_file"; then',
        '        mkdir -p "$RFQ03_CAPTURE/$label/balanced"',
        '        cp "$src_file" "$RFQ03_CAPTURE/$src_file"',
        '        cmp "$src_file" "$RFQ03_CAPTURE/$src_file"',
        "    fi",
        '    if test -f "rim/$label-back.gbl"; then',
        '        cp "rim/$label-back.gbl" "$RFQ03_CAPTURE/"',
        "    fi",
        "done",
        'if test "$rim_status" -ne 0; then exit "$rim_status"; fi',
    ];
    lines.splice(lines.indexOf(call), 1, ...additions);
    return lines.join("\n");
}

function run(args) {
    const fs = require("node:fs");
    const path = require("node:path");
    const os = require("node:os");
    const { spawnSync } = require("node:child_process");
    if (args.length !== 2 || !args.every(x => path.isAbsolute(x)) || !process.env.KICAD_DEV_CLI)
        throw Error("Set KICAD_DEV_CLI and pass the absolute original Temper root and a new absolute capture directory");
    const [root, dest] = args;
    const source = path.dirname(__dirname);
    if (dest === source || dest.startsWith(source + path.sep)) throw Error("capture outside the review sources");
    const driver = instrument(fs.readFileSync(path.join(source, "controller-trials.sh"), "utf8"));
    fs.mkdirSync(dest, {mode: 0o700});
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "rfq03-capture-"));
    try {
        const study = path.join(tmp, "rfq03");
        fs.cpSync(source, study, {recursive: true});
        const file = path.join(study, "controller-trials.sh");
        if (!fs.lstatSync(file).isFile()) throw Error("expected a regular driver");
        fs.writeFileSync(file, driver);
        const result = spawnSync("sh", [path.join(study, "extended.sh"), root], {
            stdio: "inherit", env: {...process.env, RFQ03_CAPTURE: dest}
        });
        if (result.error) throw result.error;
        process.exitCode = result.status === null ? 1 : result.status;
    } finally {
        fs.rmSync(tmp, {recursive: true, force: true});
    }
}

module.exports = { instrument };
if (require.main === module) run(process.argv.slice(2));
