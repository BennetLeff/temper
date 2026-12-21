# Bench 1 system handoff · no connection or powered release

## Controller, user interface and harness

The selected native-21 stage15b reference remains disconnected. On that board J4.1 supplies 15 V. Only the U858 rectangular bench board has BIAS_GOOD at that position. [Ports.tsv](Ports.tsv) checks all 16 U858 J4 contacts against the [R8-VIA endpoint record](../interface/endpoints.tsv) and all 22 external J11–14 contacts against the [harness](assembly/Harness.tsv). It checks names, pin numbers and selected safety nets. It cannot verify cable orientation, isolation, power sequencing or actual logic levels.

The [companion archive](companion/Temper-RFQ03-QUOTE-ONLY.zip) preserves the exact original quote files and their internal checksum list. Controller PCB SHA-256 6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea. This archive includes Gerbers, BOMs, placement files, hole and edge reviews, requirements and the controller assembly drawing. Its three jobs remain separate. Do not transfer the power-board rotation rules to them.

| Job | Per-unit BOM and CPL join | Still required |
| --- | --- | --- |
| R8-VIA | 343 top including 11 THT | Confirm U21 stock and packaging. C702191 TPS3823A-33DBVR and separately priced C43695307 G4 both showed zero at the Dec 21 observation. Verify connector pin ones, J4 orientation, J13 access, header hole fits and panel separation. |
| UI-K3 | 14 top + 33 bottom | Check both faces, switch and pull-up set, display exclusion, header fit and mating clearances. |
| A1-Q1 | 2 top + 4 bottom | Check the A1 mark, SCK orientation and two-up routed panel. |

The 27 near-edge outlines across these jobs still need assembled and depanelized clearance review. Budget a separate controller 15 V feed at J13. Confirm the controller's 3.3 V supply path, RTD, NTCs, blower power and tach feedback, and physical start/stop input before attempting a system test. Do not spoof the inputs. Provide isolated thermal interfaces for the live tabs, mechanical support, protective bonding as applicable and measured cooling performance. The heat and inrush figures from review are estimates. Do not use them to select a final heat sink, approve operation or justify repeated firing following a trip.

## Command box

The [F1 drawing with three tests](../benchdfm/Fixture.svg) and [fixture BOM](../benchdfm/Fixture-BOM.csv) remain the starting point for a **disconnected, dummy-load** fixture. Keep the power assembly and contactors off that fixture. A physical build and tests have not occurred. The 100 ms fixture criterion cannot qualify actual contactor release. Record individual rail loss, held controls and manual reset separately.

- J11.1, .3, .4, .5, .6 map to WINDOW, HOLD_A, FIRE_A, HOLD_B, FIRE_B. Use the 3.3 V logic domain with returns .2, .7, .12. Sense .8–.11 through high impedance only. No indicator loads directly on the 10 kΩ outputs.
- On the separate field domain J12.4/.5 are floating supply and return. Reverse protection belongs at the load plug after the last reversible joint. The F1 substitute plug leaves both coil/mirror groups empty. The two LC1D18BL mechanisms and their mirror contacts need their own wiring, field supply, suppression and release qualification.
- Retain independent removal of coil energy and PWM authority. A frozen command, field interruption or E-stop must force **all five** commands inactive and require released controls, deliberate reset and a distinct start. [The existing tests](../benchio/box.md) show why WINDOW alone cannot clear the two stored coil requests. Contactors do not isolate all auxiliary circuits or discharge the bus. Keep an independent service disconnect and verify stored-energy removal.

## Firmware experiments

The local fw-unified worktree was at 2a8d15a7b28bed9b8f87bd4f79bb26428467f12a with 53 local changes. The [manifest](firmware/inputs.sha256) pins the actual files used. Run `bash firmware/check.sh` here or pass the matching firmware directory. It copies only pinned files to scratch, runs the original 39 binding tests, then builds the [host-only experiment](firmware/handoff.c) and [tests](firmware/verify.c) against the real binding and the project's fake hardware. No target firmware or configuration was changed. The helper refuses an ESP build. These results use synthetic calibration, sign, clocks, pan loads and permissions.

| Finding | Result and required follow-up |
| --- | --- |
| Reset | The console has a reset call. The normal application still needs a deliberate reset event. The original pre-arm test admits an outstanding heat request once permission returns. In the trial a release and fresh edge are required, faults consume the attempt, demand is cleared and the gate stays off until a separate new command. Connect a real operator event and check held controls and restart faults before deployment. |
| Detection | The application requests 5% and polls detect_pan_presence. The timer starts null, no initialization call was found, and power_service_pan_pulse returns false. The separate estimator needs sufficient frequency and phase evidence. At the existing 17.5 A model ceiling and a 5% request, **both loaded models produced zero positives in 250 ten-millisecond polls**. The 55 µH model ended at 84.33° lag, beyond the 80° fit limit. The 46 µH cast-iron model ended at 60 kHz without a fit. The empty-coil case withdrew the request. |
| Positive control | The existing 55 µH synthetic load at a 25% model request gave fresh evidence. The trial accepts one result per completed half and rejects duplicates, stale or invalid samples, invalid Q and pan refusal. This higher model demand is solely a test input. Keep the application at its original setting. The observation path still needs a bounded, calibrated detector that distinguishes loaded, empty and lifted pans at an independently verified energy limit. |
| Stop | The cooldown entry calls power_set_level(0) and pwm_set_duty_cycle(0). The native binding maps both to a zero demand. In the fake this drops RUN_EN twice and leaves the PWM pads live. The separate pwm_disable_all path drops RUN_EN then forces the PWM pads low. A normal-stop trial first asks for pad inhibit and immediately executes the original shutdown, including on a failed pad command. An existing fault retains the original gate-first path. Both stop trials stayed off through 300 ms of subsequent fake time. No delay was added. |

U88.1 and .3 see the two disable signals. U88.6 receives CT_ACTIVE directly from U87.4. U88.4 drives U89.6. The R203/R204/C208 branch through U95 reaches TP55 only. J4.13/.14 carry CT_ZC and CT_MON. Neither returns CT_ACTIVE. **Pad command ordering alone cannot establish a quiet tank.** A qualified test plan must capture the actual last pulses, both disables, CT_ACTIVE, CT_TRIP_N and latch response on ordinary stops and faults. Establish CT sign, transient limits, RMS margin, cooling and the response to a failed stop. Leave protection intact and do not auto-reset, extend a fault stop, increase the ceiling or assume a fixed blanking time.
