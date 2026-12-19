# Single-connector power-board review

**Experimental copies only. Keep J4 disconnected. No order, fabrication or powered test.** The selected stage15b board puts 15 V on the unmodified controller's readback input. The change below belongs only to a separate design.

**Latest result for J4-B.** [Full DRC](j4-b-drc.json) reported zero violations, zero opens and no schematic parity issues on the [pinned output](board.sha256). KiCad retained the five pre-existing ignores for missing courtyards, via centering, tuning geometry, symbol filters and footprint type. Creepage was enabled. [ERC](b-erc.rpt) reported zero errors and 68 warnings. See the [earlier rejected placement](c173-before.json) for the six CT_MON findings that prompted the C173 move. These are layout checks. The release hold remains.

## J4-A

The [Atopile patch](../j4owner/source.patch) changes J4.1 from the PS1 supply to buffered status. U59 conditions the request and U54 remembers the rising request until clear. U55 now controls both R6 and R14. U56 drives J4.1 through R154 and R155. R153 loads the incoming command. U40 retains its direct veto. See [receiver limits](../j4receiver/README.md) before interpreting the 2 ms readback.

The [layout adapter](kicad.py) starts from the [U62 cleanup](../native/README.md) on a disposable copy. It preserves PS1.4 to TP12, removes the rest of the old 15 V export, splits the command path and reassigns TP17 to qualified permission. It extends the existing provisional SELV-to-HOT rule to every new net. The [router](route.rs) searches a local 0.1 mm grid on the outer layers with connections to the existing inner supply planes. KiCad checks the refilled result. The [independent comparison](verify.rs) checks the source delta against the schematic, numbered pads and original R8-VIA connector. No producer placement or copper JSON has been promoted.

An earlier diagnostic showed a C167 courtyard overlap. Moving the capacitor and using distinct UUID generation seeds removed the observed duplicate IDs. The corrected board had zero opens and zero ERC errors. Three single-pin labels were added to the existing 63 warnings. Two are unused logic pins. The third is the now-local 15 V rail whose test point exists only on the board.

The [startup model](history.cjs) deliberately retains counterexamples. U53 can assert on clear release with A low and B high per [TI table 7-1](https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf#page=13). The model includes no analog delay or setup and hold. No local oscillator proves a remote monitor is working.

## J4-B · Two clock edges before a new command

**This is the current experimental copy.** The [source change](../j4owner/edges.patch) adds U60 and U61 and their local bypass capacitors. Both flip-flops clear when U58 goes LOW. U60 clocks in HIGH. U61 samples U60. Only U61 Q can release U54 clear. A command that arrived early and stayed HIGH cannot generate a new rising edge after recovery in the settled model. The names U60 and U61 are local to this trial. They do not identify the archived s57/U61 power revision.

| Condition | J4-B model | Remaining concern |
|---|---|---|
| U53 clear rises with its clock held LOW | Neither new flip-flop sees a rising edge. No permission. | A stuck monitor on the far side of isolation can still leave the local oscillator running. |
| One rising edge | Only U60 sets. No permission. | Clock skew and minimum pulse width need verification. |
| Two rising edges followed by a new request | U54 can set. | Two edges followed by a stop can still admit a request before U53 expires. |
| Fault then recovery with request held | The model stays off. | A spurious command edge after recovery could re-arm. No separate manual-reset lockout exists. |
| Request at the second edge | The model evaluates the request first and refuses. Reversing the order admits it. | Actual asynchronous recovery and metastability are outside the model. |

The [Rust check](edges.rs) verifies the relevant source pin assignments, then explores all 128 input combinations from every reachable state. It also runs a separate counter that saturates at two. The [transcript](edges.txt) covers 36 states and 4,608 transitions for J4-B. Each transition settles before the next one. Timeout is an input. A simultaneous trigger wins over timeout. No propagation, analog waveform or minimum interval is implied by this enumeration.

At 3.3 V and −40 to 125 °C the [TI SN74LVC1G74 data sheet, sections 6.6 and 6.7](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf#page=7) lists 2.2–7.9 ns CLK-to-Q, 1.2 ns hold, 1.3 ns data setup and 1.2 ns inactive-clear setup under its test conditions. Define effective skew as U61 clock arrival minus U60 clock arrival minus the interstage data delay. At those limits hold margin is 1.0 ns minus effective skew and the setup period must reach 9.2 ns minus effective skew. The sweep from −2 to +2 ns illustrates sensitivity. Actual load, skew, asynchronous clear and oscillator behavior have not been measured. A clean digital trace cannot qualify the timing.

### Alternative studied only in software

The alternative counts two falling clock edges strictly after a qualified request. This rejects a request after the clock has already stopped. It delays transfer and a finite burst can still fool it. The timing screen assumes an already running periodic clock. Periods span 1 through 300 µs, first-edge delay spans 1 µs through one period in 1 µs increments, and assumed timeouts are 20, 50, 100, 200 and 400 µs. Any period at least as long as timeout is rejected. With the 1,552.196 µs [conditional receiver rise](../j4receiver/results.txt), 65,486 cases fit the remaining budget, 5,929 exceed it and 154,335 are rejected by timeout or tie. This grid is a sensitivity test. It has no fitted timing distribution. The board does not contain that extra counter.

### Physical design checks

The initial J4-B placement shorted C173.2 to CT_MON. The revised position moves C173 1.7 mm left. The [pre-route check](placement.rs) uses rounded pad corners and retained front tracks and through vias. The gap to that via changes from −0.040 mm to 1.051460 mm. Across 24,574 unlike-net comparisons the smallest gap is 0.240685 mm. The screen is local and omits zones and new tracks. The router connects each branch to the first reachable point on the existing tree. The [route](route.tsv) contains 193 new segments and 66 vias, in addition to the original network edits.

The [board identity](board.sha256) pins the reproduction. Two builds matched byte for byte. A further independent unfill and refill matched all 52 zone-layer geometries with zero opens. The original 63 ERC warnings remain. The five additional isolated labels cover the local 15 V test rail, unused inverted outputs of U54, U60 and U61 and U59's NC pin. Keep the warnings visible. Review return paths, clock coupling to CT signals and the partial-power behavior before adopting any source change.

### Rebuild

Use the pinned original Mac checkout as the first argument. The second argument to the board script must be a new directory. The scripts require the source worktrees, local KiCad 10.0.4 and its Python interpreter, the packaged SSOP footprint, Rust, Node, jq, ngspice and the original offline Atopile cache. The DRC run here uses the headless KiCad 10.99.0 binary with the original rule severities. The installed 10.0.4 CLI crashed during earlier DRC marker handling.

```sh
root=/Users/bennet/Desktop/temper
cd "$root/worktrees/rfq03-u677/docs/rfq03"
export UV_CACHE_DIR=/private/tmp/temper-rfq03-u535/atocache
export KICAD_DEV_CLI=/private/tmp/temper-1215-501/library-check/devpackage/kicode/_kicad/Contents/MacOS/kicad-cli
sh j4owner/check.sh "$root"
out=$(mktemp -d)
sh j4single/check.sh "$root" "$out/J4-B"
sh j4single/test-local.sh "$out/J4-B/board"
```

The second check uses the unchanged R8-VIA input and verifies all 1,113 schematic endpoints against the expected delta and the routed PCB. The last check replays exported records. Eight altered pin or part records and the prior C173 placement must fail. None of these checks authorizes a cable or changes the original RFQ.
