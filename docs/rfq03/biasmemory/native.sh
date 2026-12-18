#!/bin/sh
# Bind the model to stage15b independently of the offline numerical replay.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "${1:?Original Temper checkout required}" && pwd)
cd "$here"
shasum -a 256 --quiet -c results.sha256
sh ../biaspath/check.sh "$root"
src="$root/hardware/native21-stage15b"
# The baseline includes these exact files. Assert the component/value mapping
# in the resolved owner output in addition to the fresh pin checks above.
node - "$src/provenance/resolved-components.json" <<'JS'
const assert=require("node:assert/strict");
const {components}=JSON.parse(require("node:fs").readFileSync(process.argv[2],"utf8"));
for (const [ref,owner,mpn,value] of [
    ["R126","r_bias_flt","0603WAF1002T5E","10kohm"],
    ["C143","c_bias_flt","C0603C102J5GACTU","1nF"]
]) {
    const matches=components.filter(c=>c.attributes.designator===ref);
    assert.equal(matches.length,1);
    const c=matches[0];
    assert(c.address.endsWith("::"+owner));
    assert.equal(c.attributes.mpn,mpn);
    assert.equal(c.attributes.value,value);
}
JS
echo 'Stage15b only. Fresh U440 export and R126/C143 identities passed.'
