// tscircuit's capacity-autorouter, offline. argv: in.srj.json out.json [pipeline]
import fs from "node:fs"
import * as A from "@tscircuit/capacity-autorouter"
const [, , i, o, name = "AutoroutingPipelineSolver"] = process.argv
const s = new A[name](JSON.parse(fs.readFileSync(i)), { effort: 1 }), t = Date.now(); let n = 0, last = ""
while (!s.solved && !s.failed) { s.step(); if (++n % 2000 === 0) { const c = s.getCurrentPhase?.() ?? ""; if (c !== last) { console.log(((Date.now() - t) / 1e3).toFixed(0), c); last = c } } }
console.log(s.failed ? "FAILED " + s.error : "solved", ((Date.now() - t) / 1e3).toFixed(0) + " s")
const r = s.getOutputSimpleRouteJson(); fs.writeFileSync(o, JSON.stringify({ traces: r.traces })); console.log(r.traces.length, "traces")
