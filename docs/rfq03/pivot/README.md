# Discrete shutdown study · 19 December 2026

**Hold manufacturing and powered testing. Keep stage15b and R8-VIA disconnected.** The original J4.1 connects a 15 V export to a logic input. This separate power schematic has two intentionally open supply branches and an undriven authorization input pulled low. It cannot operate as drawn.

Open [Temper-Discrete-Study.zip](Temper-Discrete-Study.zip) for the KiCad sheet, local libraries, Atopile source and offline reports. The [packager](package.sh) rechecks ERC and exported pins. The archive contains 72 files plus its SHA-256 manifest. The schematic SHA-256 is `7d985f751ff62b7561a79be679c834977caf6e9587a30fb70376f8e1bb8f4c66`.

## Decision

Freeze [J4-L](../j4l/README.md) as a fault-test reference. Keep [J4-F](../j4f/README.md) as the last routed comparison. The new experiment starts again from the 351-part stage15b Atopile source. Build the fast inhibit with discrete logic first. Model the independent shutdown and its evidence separately. Defer the choice of implementation for the sequencer until its physical input, timing and isolation requirements are known.

All three candidates need independent sensing, a default-off means to interrupt source power, proof of actual switch position, residual energy measurement and a fresh restart. A second output of one device shares that device's failure modes. No candidate has a verified end-to-end stop time, qualified safety function or completed PCB.

| Candidate | Startup and fault handling | Cost and evidence today | Selection |
| --- | --- | --- | --- |
| Discrete inhibit plus independent cutoff | Local asynchronous clear, driver DIS and separate PWM masking. The new circuit has no free-running clock. It still needs an independent authorization source and late-fault detection. | Compiled 19 added ICs, 19 bypass capacitors and 8 resistors. The source interrupters, sequencer, sensors, auxiliary power and connectors are excluded. | **First prototype.** Gate behavior and wiring are testable against the current source immediately. |
| Small CPLD plus independent cutoff | Useful for ordered windows, counters and feedback consistency. Configuration, oscillator, common logic and clock-domain crossings need protection outside the fabric. | An illustrative allocation uses 18 inputs and 6 outputs. No part fit, HDL timing, configuration transient or layout evidence yet. | Second. Revisit if the sequencer cannot fit the discrete allocation or meet measured timing. Preserve hardwired asynchronous shutdown. |
| Dedicated MCU plus independent cutoff | Flexible diagnostics and sequencing. A valid watchdog pulse can coexist with a wrong decision. Startup, delayed interrupts, brownout, reset and stuck outputs need external protection. | An illustrative allocation uses 17 inputs and 5 outputs with external aggregation. Adds another firmware platform, execution-time validation and target fault injection. | Third. Consider for diagnostics if the task needs richer observation. Give its heartbeat alone no safety credit. |

The CPLD example counts two J11 poles, two requests, four raw PWM, four final PWM, two DIS, health, contact status, energy status and clock. Outputs are two enables, two ARMED reports, grant and heartbeat. The MCU example counts two J11, two requests, four final PWM, two DIS, three bias proofs, fast trip, contact status, bus and tank. Outputs are permit, watchdog service, two ARMED and grant. These are different monitoring partitions. Neither includes every independent proof, programming, power or isolation pin. Do not compare these examples as complete BOMs. A fair next comparison must implement the same timed interface and count the entire circuit.

## What exists

1. The [source patch](source.patch) moves [nine original pins](moves.tsv). R6/R14 now use PERMIT_SAFE. U51 monitors raw and filtered bias trips and BUS_FAULT. U58 joins healthy local status with U57 reset release and an external WINDOW. U54 captures quiet raw PWM and final input levels on a fresh buffered PERMIT rise. Its asynchronous clear drops stored authorization.
2. U55 drives both existing permit FETs only with the latch, command and WINDOW high. The original U22/U23 remain the last DIS drivers. U61 and U56 mask PWM unless the command, latch and clear allow operation and both actual DIS nets are low. U62–U65 gate the four inputs. U66 reports the mask permission through R153/R154 to J4.1. This signal describes the local logic. It cannot establish gate voltage or source isolation.
3. The [interlock contract](interlock/README.md) consumes each J11 attempt, requires quiet and off-state proof, then requests PS2, waits for all three bias rails, requests BR1, waits for bus proof and finally opens a request window. [The linked test](linked.rs) drives WINDOW into the exported gate circuit and returns its DIS and input levels on the next event. Contact positions, residual status, watchdog, waveform supervision and sensor validity remain test stimuli. J11 hardware, the WINDOW transmitter and a matching controller are absent.
4. BR1.2 and J3.1 are separate open ends. The [source model](cut/README.md) inserts two ideal normally open switches upstream of those ends. The original thermal loop stays in series with PS2. PS1 stays on the filtered line. This retains a potential observer supply while leaving live circuitry. No claim of service isolation follows. The [discharge analysis](energy/README.md) tests each capacitor bank separately.
5. PS2 supplies V24_RAW to U41/U42 and U26. U26 supplies the low side and HOT5 via U3. Removing only U26 leaves both high-side feed paths present. Removing PS2 also compromises monitoring. U4 requires a valid HOT5 to report bus voltage. Require separately powered proof of contact state, bias, bus and tank and account for external bus feed. Unknown proof must lock out rearm.

## What changed in the fault sweep

The first two-input U55 allowed U58 stuck high to defeat WINDOW withdrawal. U55 now uses a three-input AND with a direct WINDOW input. A trial moving U61.6 from CLEAR_N to LOCAL_OK let U54 stuck high defeat reset inhibition. Keep U61.6 on CLEAR_N. Neither revision changes the number of devices.

| Experiment | Observation and limit |
| --- | --- |
| [Settled gate checks](results.txt) | All 255 nonzero pairs of raw and forced-final PWM masks refused startup. All 16 normal input patterns propagated during RUN. All 15 forced-high masks applied after sampling still reached enabled inputs. |
| Local withdrawal | Six causes × 16 raw PWM patterns × 16 forced pin masks gave 1,536 disabled states with no extra gate fault. DIS high is a logic observation. |
| Linked withdrawal | With WINDOW actually low, 16 PWM patterns × 21 gate outputs × two forced levels yielded 672 cases with zero high inputs on enabled legs. U56 or U66 forced high gave 32 false reports. A shared WINDOW wire stuck high with PERMIT held defeats the withdrawal. |
| Other single output forces | With raw pattern 9 and WINDOW held high, U59 high can hide PERMIT loss. U51 or U58 high can hide a bus or raw bias trip. U57 or U58 high can hide reset. The additional forced-high stress column forces all four PWM inputs simultaneously. It can expose a leg with U22/U23 low even after a stop. |
| [Sequencer tests](interlock/results.txt) | 88 trip injections and 60 quiet checks. Shared false health, false-open position and hidden late high controls demonstrate escapes. A stop request cannot establish that a switch moved. |
| [Power paths](cut/results.txt) and [residuals](energy/results.txt) | 128 static supply cases and 150 voltage comparisons in 50 separate RC circuits. Continued supply, welded switches, external sources or open bleeders can invalidate an inferred stop. No safe delay is derived. |

The [logic evaluator](logic.rs) reads verified KiCad terminal nets and part identities, models the permit FETs as settled inverters and samples the state just before the command edge. It assumes valid V3V3 and an ideal POR indication. A DIS reading is the logic level at the driver's input. The grant observation is at U66 before cable loading. The proof requirement through DIS release is stronger than the physical sampler. All three models omit propagation races or analog dynamics relevant to shutdown. No test here establishes driver output, switch current, contact opening, independent fault detection or compliance.

[Earlier J4-L firmware results](../j4l/firmware/README.md) comprised 640 attempts across 80 distinct boundary scenarios. All eight causes produced the same [settled returns](../j4l/returns.tsv). Downstream rejection with false J4.1 left 20 of 40 cases per mode requesting after the next tick. The new study changes the handshake. No existing firmware image is approved for it.

## Before layout

- Define the appliance fault model, hazardous outcomes, acceptable residual energy, maximum time to inhibit and maximum time to stop replenishment with a qualified safety reviewer. Specify sensing and interruption under a shorted power switch, driver output fault, thermal fault, stuck command, loss of clock or supply, welded contact and common-cause failure.
- Implement the independent trip, proof sources and timeout circuit. Check that a held request, startup, observer loss, wiring faults, a stopped clock and loss of HOT5 cannot establish release. Keep both hardware paths outside firmware authority. Test capture around PERMIT and the entire DIS transition with propagation, loading and rail sequencing.
- Check contact ratings, inrush, inductive switching and fault energy, interruption under load, retained line power, isolation and protective earth. Include a full area, connector and current budget. Revisit the [controller deadline](../j4i/firmware/timestamp.md) and define the separate observer handshake before changing owner firmware. Review J4 pin compatibility, ERC warnings and full board DRC on a matching pair. The earlier F layout gives no clearance credit here.

## Reproduce

Run from this directory in the review worktree with the original Temper root, the pinned ps-integrate source, an offline uv cache populated with Atopile 0.2.69 and Python 3.12, KiCad CLI 10.0.4 with its matching footprint library, Rust, jq and ngspice. Set UV_CACHE_DIR to the populated cache if necessary. The optional second argument must name a new directory.

```bash
bash check.sh /Users/bennet/Desktop/temper "$(mktemp -d)/study"
```

The [replay](check.sh) checks stage15b identity and original RFQ hashes, recompiles the source in scratch space, renders the schematic from the [separate endpoint table](parts.tsv), compares both exports, rejects altered pins, then runs the models. It uses the old [J4-F net reader](../j4fowner/net.rs) with a distinct package alias count for 221 nets. The owner export aliases library part numbers by footprint. Resolved attributes determine identity. The generated KiCad symbols are passive connectivity representations. ERC matched 60 single-pin label warnings and nine ground warnings, including the two deliberate open feeds among the 60. Inherited ignored categories include single global labels, four-way junctions, simulation model issues and footprint filters. No layout or DRC was produced.

### Device references

TI publishes the [driver DIS and UVLO behavior](https://www.ti.com/lit/ds/symlink/ucc21550.pdf#page=22), [reset supervisor](https://www.ti.com/lit/ds/symlink/tlv809e.pdf), [D flip-flop](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf), [command buffer](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf), [NOR](https://www.ti.com/lit/ds/symlink/sn74lvc1g27.pdf), [Schmitt NAND](https://www.ti.com/lit/ds/symlink/sn74lvc1g132.pdf), [three-input NAND](https://www.ti.com/lit/ds/symlink/sn74lvc1g10.pdf), [AND](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf) and [three-input AND](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf). These device specifications do not establish system response.
