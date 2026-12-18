#!/bin/sh
set -eu
: "${study:?}" "${ctrl:?}" "${kpy:?}"
cd "${tmp:?run check.sh}"
shasum -a256 --quiet -c - <<'HASHES'
4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b  rebuilt/section.kicad_pcb
cced012ce8b9f703c281405bf8094c53ffeb9dd1f442c6a7832bcf676ec7045f  rebuilt/section.kicad_sch
609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19  section/section.kicad_pcb
cced012ce8b9f703c281405bf8094c53ffeb9dd1f442c6a7832bcf676ec7045f  section/section.kicad_sch
HASHES
# Export each design independently. The release manifests for parts are
# evidence for the studied order configuration only.
for name in section rebuilt; do
    cp "$name/section.kicad_sch" .
    kicad-cli sch export netlist --format kicadxml -o section.xml section.kicad_sch >net.log 2>&1 ||
        { cat net.log >&2; exit 1; }
    "$kpy" -IB "$study/../interface/export.py" "$name/section.kicad_pcb" "$ctrl.kicad_pcb" > pins.tsv 2>net.log ||
        { cat net.log >&2; exit 1; }
    python3 -IB "$study/../pairing/parts.py" >> pins.tsv
    ./audit >"$name.audit"
    LC_ALL=C sort pins.tsv >"$name.sorted"
done
cmp section.sorted rebuilt.sorted
rustc --edition 2021 -Dwarnings "$study/path.rs" -o path
./path
cmp endpoints.tsv "$study/endpoints.tsv"
# Run the original numerical solvers on the proven common lumped circuit.
for model in margin/step j4hold/bridge; do
    rustc --edition 2021 -Dwarnings "$study/../$model.rs" -o solve
    ngspice -n -b "$study/../$model.cir" >spice.log
    ./solve >numeric
    case "$model" in
        margin/step) cmp numeric "$study/../margin/result.txt" ;;
        j4hold/bridge)
            sed '/^intact U40=high:/,$d' "$study/../j4hold/results.txt" >expected.numeric
            cmp numeric expected.numeric ;;
    esac
done
# Independent zero-pin-current witness. Bypass any dependence on the transient
# solver's superposition implementation or the firmware host simulation.
ngspice -n -b "$study/witness.cir" >witness.log
./path --witness >readings.tsv
cmp readings.tsv "$study/readings.tsv"
cat readings.tsv
