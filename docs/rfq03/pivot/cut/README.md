# Source interruption study

**Offline only. Keep stage15b and R8-VIA disconnected. Hold powered testing and manufacturing.** The [source patch](../source.patch) leaves two open ends. Only the [ngspice model](paths.cir) adds a pair of normally open switches. No contacts, actuators or feedback components have been selected.

The original filtered line supplies PS1, BR1 and the J3 thermal loop. The experiment keeps PS1.1 on that line. One switch controls the BR1.2 branch. The other precedes J3.1, with J3.2 still feeding PS2.1 through the original net. All three filtered neutral connections remain. Opening either branch leaves other circuits supplied.

## Reading the results

The [selected cases](results.txt) use one for present or closed. The request and actual columns show the bridge contact first and the bias contact second. Only actual positions select the electrical case. The request labels illustrate a normal response, a weld or failed closure. The two link bits represent J7/J8 and J9/J10. PS1, BR1 and PS2 indicate input source availability. RECT and BUS indicate differential source presence on the two sides of the links.

- Opening the thermal loop alone leaves the bridge supplied. A bridge contact welded closed also leaves BUS supplied when both links conduct. A welded bias contact keeps the PS2 input supplied while the loop is closed.
- A separate bus source can appear across RECT through closed links even with both switches open. Removing the links in the model leaves that external source on BUS.
- Switch positions are imposed independently of the U1.5 and U2.5 driver disable signals. The model checks these pin assignments but makes no prediction about driver outputs, physical switch movement, observer power or actual independence. The [interlock contract](../interlock/README.md) treats feedback and energy observations separately.

## Replay

Run `bash check.sh /path/to/pins.tsv` with the compiled pivot endpoint map, one tab-separated endpoint and net per row, Rust and ngspice. The [checker](paths.rs) validates the relevant net memberships, rejects ten endpoint mutations and compares nine observations per solve to a separate Boolean path calculation. The 128 combinations vary filtered line presence, both actual switch positions, thermal loop, both link positions and external bus source. The original and split branches share test conditions. Request labels add no coverage.

All circuit values and numerical tolerances are arbitrary solver normalizations. The model represents BR1 as a forward source with no reverse path to AC. It omits AC behavior, parasitics, load and fault currents, contact travel, storage, residual charge and switching transients. A zero cannot establish isolation, discharge or a safe restart time. See the [stored energy review](../energy/README.md).
