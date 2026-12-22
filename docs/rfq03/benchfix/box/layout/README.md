# How the board is made

| Step | File |
|---|---|
| 1. Fixed positions for connectors, relay, optocouplers and lamps; the rest listed for placing | `prep.py` |
| 2. Places parts for short wiring, bypass capacitors beside their chips | `place.rs`, result `place.tsv` |
| 3. Builds the board, gives every ground and supply pad its own via, writes the router's input | `board.py build` |
| 4. Routes on the two outer layers with tscircuit's router, run without network access | `route.mjs` (`@tscircuit/capacity-autorouter` 0.0.1185) |
| 5. Pushes copper apart to 0.15 mm, straightens it, widens supplies | `relax.py`, `relax.rs`, result `routes.txt` |
| 6. Adds the routes, planes and names | `board.py finish`, result `../box.kicad_pcb` |
| 7. Fabrication and assembly files | `package.sh OUTDIR` |

After a wiring change, repeat from step 1. After moving a part, from step 3. Steps 3 and 6 use KiCad's own Python.

Layers: signals; ground; 3.3 V; signals. The 24 V field side (top right) has its own FIELD− and FIELD+ planes and is at
least 1.5 mm from the box side on every layer; `box.kicad_dru` enforces it.
