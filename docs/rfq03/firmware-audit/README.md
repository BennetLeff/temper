# R8 UI controls after a stalled task

**U150–U152 · 17 December 2026 UTC · Offline only.** The root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks covered 69 inputs. No board was connected. The firmware under test is the combined RFQ 03 U47 INHIBITED diagnostic.

## U150 · Image identity

Two independent target builds matched the four [pinned outputs](../images.sha256) and each other byte for byte. The application binary SHA-256 was `d55cdbe8897110b0e62db191720e52894033b59836081cfef4a526a9d9336184`. The replay used ESP-IDF 5.3.6, Python 3.12.12 and Xtensa esp-13.2.0_20250707. The R8 compile guard rejected BENCH and COMMISSIONED. The [host experiment](back.patch) below never entered either image. No firmware was installed.

## U151 · A released Back can reappear after a link outage

The [test](back.c) holds GP2 low for 15 valid polls, releases it and advances the clock 101 ms. While the link is expired, Back reads false. The first good high sample restores the link. **Back then reads true for 14 polls** even though the raw button reads released. A full 32-bit millisecond cycle reproduces the result. With zero or 14 initial lows it stays false.

The UI task calls `platform_debounce_gap` to clear the sample counts. The prior stable low survives. The consumer permits Back whenever the link is present, and every missed GPIO read interrupts the run of 15 highs needed to clear that low. Dropping every 15th read 100 times yielded 1,514 consecutive asserted observations after recovery. The 1,515th cleared. Those are scheduler iterations in a host model. Stop returned true on the first recovered poll. Start remained refused in these trials.

The [fault handler](../../../firmware/main/state_handlers.c) checks Back before evaluating a software reset. This test reaches the button API. It establishes stale reset intent only. It does not demonstrate a reset, a hardware interlock request or power delivery. The separate [fault clearance checks](../../../firmware/main/state_machine.c) still apply.

## U152 · A stale knob step can reach temperature controls

The TMAG register model supplies a turn in each direction at five different polling phases. Each trial begins with a seated knob, one queued step and a pending Start. After the simulated stall, the test reads the diagnostic snapshot, knob state and control APIs. At Hall age 100 ms or older, diagnostics report the knob absent with zero pending steps. The expander may still be within its separate link deadline. Temperature Up and Down use that link check alone.

| Hall age | R8 steps accepted | Host trial steps accepted | Start accepted / Stop asserted on R8 |
|---|---:|---:|---:|
| 99 ms | 10/10 | 10/10 | 10 / 0 |
| 100–104 ms | 30/50 | 0/50 | 0 / 50 |
| 105 ms and 2³² ms | 0/20 | 0/20 | 0 / 20 |

At 100 through 104 ms the counts were 10, 8, 6, 4 and 2. These are deterministic cases, not incidence estimates. The IDLE handler can consume a step after rejecting Start. No setpoint change or state transition was simulated. The fascia API and diagnostics agreed on the modeled 25 °C reading at age 3,499 ms and invalidity at 3,500 ms and 2³² ms. The fallback helper returned its configured hot value on both stale reads.

## Comparison and replay

The host trial requires a confirmed Back release after startup, a missed poll or a link gap. It also checks the same Hall freshness predicate as diagnostics before consuming either direction. In the intermittent case it accepted zero stale Back observations. A held Back across recovery was suppressed for all 30 tested polls. A fresh press following 15 valid high samples still registered on its 15th low sample. Requiring another release after even one missed sample can delay a legitimate reset. The patch leaves the diagnostic debounced bit unchanged and does not address other reset paths. Do not install either diagnostic on a device.

Run [verify-ui.sh](../verify-ui.sh) from the integration checkout as described in [UI.md](../UI.md), adding `--images` for the original target comparison or `--trial-images` for the isolated fix. The [audit runner](check.sh) takes the prepared R8 firmware directory immediately after the [combined checksums](../integrated.sha256) pass. It checks [additional inputs](inputs.sha256), runs the existing transport suite and the new probes under AddressSanitizer and UndefinedBehaviorSanitizer, then repeats with the patch on a private copy and compares [both transcripts](results.txt). A successful comparison reproduces the two open findings. It does not close them or establish physical timing.

### Test the scheduler order and the patched target separately

The interrupted-task observations above occur when the consumer reads first. In a second sweep, the UI task resumed first with the same turn and Start queued. At 99 ms, all ten trials still delivered one turn and one Start. At each of 100 through 105 ms and 2³² ms, neither version delivered a step or a Start over the following 40 polls. The two orders isolate the stale input to the interval before the producer updates the shared state in these cases. The sensor register model retains its original conversion phase.

Both the U47 source and the isolated patch passed 46 host tests normally and again under ASan and UBSan. Two independent INHIBITED builds **with** the patch matched the new [trial hashes](images.sha256) and each other. The application binary SHA-256 was `423da09ec04984f7bc1b9178a01e2f983e16a69892302512c28ed9b9bab6fd25`. The ELF also changed. Bootloader and partition bytes remained identical. The trial retains the same startup text, so use the hashes to distinguish it. Builds are disposable, and the original image manifest and firmware trees remain unchanged.
