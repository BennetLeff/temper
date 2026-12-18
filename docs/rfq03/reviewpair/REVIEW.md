# Temper controller comparison · review only

**Keep J4 disconnected. No manufacturing, powering or firmware installation.** The selected stage15b board supplies 15 V at J4.1. The original RFQ controller expects logic there. Both projects here isolate that contact and move the logic input to J16. Neither provides the required remote transmitter, harness, protection or validated firmware.

Open `controller.kicad_pro` in either directory on a working copy. Each includes a schematic, PCB, design rules, local symbols and footprints. KiCad can create local files while opening a project. Retain the original review directories unchanged for hash checks.

| Directory | Study |
|---|---|
| compiled | U561 trial with corrected source, isolated J4.1, J16, revised J3 position and U4 stencil. PCB SHA-256 `e9875429f8a6d2eb3fc9143f3aef6f16053d9ba0a726d698dcd44c886a00345e` |
| shifted | U598 trial moves D2 and D4 by 0.080 mm in board Y and updates their connected traces. PCB SHA-256 `b3a1d30bbc506c1f937ef3678c9f612ab4c0daf2473b4210485cc7c43ac45bce` |

The 47 other files must be identical. These are review projects. Do not use them as order packages. The separate rail, bias, filter, timed communication and firmware experiments are absent. The modeled XH posts need physical seating and installed-shape evidence. ERC retains 28 single-use nets. All-rule ERC identifies two warnings per net. Passive pin types limit the test.

See `docs/rfq03/LOCAL.md` and `docs/rfq03/README.md` on `codex/rfq03-connector-fit-1215` for the decision history and remaining gates.
