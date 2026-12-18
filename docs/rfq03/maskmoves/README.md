# Mask registration and unlocked via relief · U313–U315

**Five additional moves reduce the projected maximum number of new front mask contacts from ten to seven within 50 µm of common translation.** The nominal count stays at 166. All five holes are already clear at nominal registration. This is a geometry prediction using the unchanged [U307 mask artwork](../viafan/outputs.sha256). Verify it against new plots from the integrated board. Keep all 1,328 vias filled and capped, J4 disconnected and manufacturing on hold.

## U313 · Identify which near misses are movable

The [candidate join](candidates.awk) links the [U308 mask screen](../viafan/mask.tsv) to the [U309 pad identities](../viafan/nets.tsv) and then to the native U306 via centers. Of 219 initially clear holes within 100 µm of a front opening, 125 are locked selv_gnd vias and 76 are locked v3v3 vias. The remaining 18 are unlocked. Every candidate appears once in the [target list](targets.tsv), with the 16 within 50 µm first. The final zero is a center-outside-land flag. The pad label names the nearest opening. Its center can differ from the via's position.

The [search](search.sh) retains the 27 existing moves and reuses the [U302 selector](../viascan/scan.rs) on the U306 geometry. The same 50 µm step, 0.250 mm local growth limit, minimum 0.160 mm drill-to-land reserve, proximity and angle checks apply. Locked, ground, v3v3, projected analog, rim, SPI and UI routes remain excluded. Both trace endpoints and the via must be eligible. An unlocked via alone does not imply a viable move.

## U314 · Check five additional moves

[Four moves](first.tsv) address the first 16 targets. Expanding the search to 100 µm adds one at R121.1. The [full list](moves.tsv) describes all 32 edits relative to U298. Only the last five apply to U306. The replay predicts both paths and requires the same complete geometry. The [proximity comparison](predicted.tsv) retains the 0.500 mm approach screen and rejects increased close parallel length. All 141 comparisons pass.

| Opening | Net | U306 gap, µm | Projected gap, µm | Trace length change, mm |
|---|---|---:|---:|---:|
| R157.2 | J15_FG | 25.832409 | 251.040764 | −0.111610 |
| R102.1 | RUN_EN | 25.000000 | 186.918290 | +0.050470 |
| R8.1 | pwm_lb | 3.519000 | 259.005002 | −0.015892 |
| U15.3 | ref2v5 | 48.173807 | 184.484262 | +0.138464 |
| R121.1 | v15_selv | 85.498252 | 195.460000 | −0.035134 |

The rounded length changes sum to +0.026298 mm. Gaps refer to the front mask and micron-grid drill centers. R121.1's native gap is 195.870 µm. Its projected drill center rounds to (132615, 48152) µm, leaving 195.460 µm. A separate via at (133600, 48600) µm still intersects that opening. The closest remaining clear opening is C85.1 at 9.903033 µm. Review v15_selv current paths, the changed pwm_lb to pwm_hb gap of 0.705976 mm and the RUN_EN to ground gap of 0.502886 mm.

## U315 · Distinguish individual gaps from a shared displacement

The [model](model.rs) substitutes only the additional centers in the U307 plot inventory. Each original hole must match a reachable, unlocked native record. The [U308 grid](../viafan/mask.rs) then checks all 7,845 whole-micron XY translations within 50 µm and 31,417 within 100 µm, for both faces. The rear remains clear throughout.

| Front scenario | Individually reachable, 50 / 100 µm | Most new together, 50 / 100 µm | Most total, 50 / 100 µm |
|---|---:|---:|---:|
| [U306 control](../viafan/grid.tsv) | 16 / 219 | 10 / 198 | 176 / 358 |
| Four more moves | 12 / 215 | 7 / 195 | 173 / 356 |
| [Five more moves](grid.tsv) | 12 / 214 | 7 / 195 | 173 / 356 |
| [Locked-hole bound](floor.tsv) | 1 / 201 | 1 / 191 | 167 / 352 |

R121.1 clears an additional individual risk and shortens routing, while the largest shared count stays the same. At the worst sampled 100 µm pose for the [five-move prediction](mask.tsv), (+31, +83) µm, 195 holes gain contacts while five lose them. The bound disregards all 18 unlocked near misses while holding mask openings, nominal hits and every other drill fixed. Even that idealization leaves 191 new contacts together at (+31, +83) µm. No hole is removed from the actual proposal. These results neither establish a continuous maximum nor specify the supplier's process.

Run the [check](check.sh) with absolute paths to the U306 routed directory, the U298 parent and the U307 joint directory in that order. It verifies pinned inputs, reruns the candidate and geometry checks, and compares both projected profiles and the bound. The mask test also checks tangencies, R121.1 center rounding and rejection of half-micron ties.
