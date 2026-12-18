# Stable names for the J16 source trial · U541–U543

**The isolated source now requests distinct names for the existing RTD net and the unused J4 pad.** A real Atopile 0.2.69 build confirmed the collision and the correction. The existing J4 pairing puts 15 V on a controller logic input. Keep J4 disconnected and manufacturing on hold.

## U541 · Protect the six existing RTD connections

The [archived R8 compilation](../c53source/README.md) already uses `p1` for R39.1, U30.5, U30.4, R40.2, R41.2 and R76.1. Disconnecting `j4.p1` in the [split-connector source](../j4source/README.md) creates another pin with the same local name. The unamended source compiled with the RTD name `rtd_pan.adc-p1`. With the two overrides it compiled with `p1`. The two normalized netlists differed on that line alone. Both builds assigned code 49 to the J4 singleton, not the synthetic code 244.

The [patch](names.patch) sets `r_runaway_top.p1.override_net_name` to `p1` and `j4.p1.override_net_name` to `j4-p1`. These are the only two added declarations. J4.1 has no connection statement. The [candidate hashes](candidate.sha256) cover the build configuration and all 14 source files. The [U520 renderer fixture](../j16regen/README.md) regenerates unchanged with the patched source. Its names are prescribed inputs.

## U542 · Compare the electrical result independently

The [Rust comparator](compare.rs) starts from 344 R8 instances and 1,061 pin assignments. It preserves the six RTD endpoints and permits only these changes.

| Endpoint | Expected name |
|---|---|
| J4.1 | `j4-p1` as a singleton |
| R124.1, J16.1 | `bias_good_j16` |
| J16.2 | `selv_gnd` |

The KiCad XML must mark J4.1 as `unconnected-(J4-Pad1)` with `passive+no_connect`. Only this explicit marker maps to the singleton. The comparator matched all 345 instance paths in the trial network and all 1,063 pin assignments across 241 populated nets in both the network and XML. Empty nets carry no assignments.

Renumbering all 244 net records and changing the J16 instance ID preserved the result. The comparator rejected a renamed RTD net, duplicate names, a renamed J4 singleton, a duplicate J4 pin, a missing J16.1 and a changed J16 source path.

## U543 · Check the compiler evidence separately

From the integration checkout, run the standard offline replay.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/atonames/check.sh "$root"
```

The [runner](check.sh) checks the original native-21 stage15b baseline, RFQ inputs, owner tools and [study hashes](results.sha256). It creates a temporary candidate alongside the synthetic unit. The [receipt check](receipt.sh) accepts the historical owner freeze against its own sources. It rejects both that freeze and the synthetic fixture for the new candidate.

Choose one additional mode for actual candidate evidence.

```sh
sh docs/rfq03/atonames/check.sh "$root" --compile
sh docs/rfq03/atonames/check.sh "$root" --compare "$FROZEN_DIRECTORY"
```

* `--compile` runs the [pinned owner tools](owner.sha256) offline using a private copy of the uv cache. It requires cached Atopile 0.2.69 and its dependencies. After populating a private cache, both this mode and the independent receipt comparison passed. The [build wrapper](offline/build.sh) uses a private home with telemetry explicitly disabled and checks the opt-out before building. It first verifies the [Python socket restriction](offline/sitecustomize.py) with a synthetic event. The package manager's offline flag alone does not disable application telemetry.
* `--compare` reads an existing normalized owner `frozen/` directory. It expects `build-receipt.json`, `default.net`, `default.csv` and `resolved-components.json`. It does not execute supplied files. A pre-R8 freeze failed this check as expected.

Both modes require the matching compiler and source records, exporter hash, output hashes, resolved component attributes, instance paths and electrical assignments. A receipt checks consistency, without authenticating who produced it. The runner removes temporary files on exit. The [compiled controller trial](../sourceboard/README.md) uses this compiler to regenerate the sheet and bind the actual J16 identity. No compiler result qualifies the harness or establishes electrical protection.
