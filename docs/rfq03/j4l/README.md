# J4-L · Driver disable and feedback study

**19 December 2026. Keep stage15b and R8-VIA disconnected. Hold manufacturing and powered testing.** Original J4.1 puts 15 V on a controller logic position. These KiCad studies require two different boards. They have no routed L layout, PCB DRC, independent mains disconnect or verified shutdown time.

The most important result is a limit on **when** the circuit can detect a stuck PWM signal. A high driver input that persists through the release sample blocks both legs. A high that first appears after sampling can still reach an enabled driver. All 15 nonempty masks reproduced this failure in the settled model. A successful stop test cannot rule out a pulse before shutdown.

## What changed

The [K checkpoint](reference/Temper-J4-K.zip) is the exact archive from cloud review commit 70402b2. Its power and controller XML matched the Mac exports. K keeps the two local held contacts on power J11, split ARMED observations and two request wires. It includes the earlier I checkpoint. The [recovered J controller](../j4j/README.md) is a separate predecessor. Only its host experiments carry forward.

L leaves the K controller unchanged. The [new components](parts.tsv) reuse power sheet packages and pin assignments. Each row names a new reference, the source part and all nets in physical pin order. A dash is an explicit no-connect. [Seven terminals move](moves.tsv). The power study adds 25 logic devices and 25 local bypass capacitors. This is a schematic delta, with no footprint placement, supply budget, purchasing decision or regenerated Atopile source.

| Condition | Circuit action | Remaining risk |
| --- | --- | --- |
| Before arming | U209–211 observe all four final PWM inputs, raw HA and the other three raw commands through U88. U218 also requires the existing idle check. | Startup, undefined logic levels and very short changes have no timing model. |
| At release | U212–214 require both alternate request observations, supervisor health and both K qualification paths. U214 samples quiet on the rising qualification edge. U227 clears the sample on loss of ARM or local authorization. | A recovered or late fault can escape sampling. Asynchronous clear recovery and setup/hold are open. |
| During operation | U215–217 assert the active-high driver disables independently of the final PWM gates. U224–226 also inhibit through U81 and U82 from the other command receivers. U232–233 hold both legs off while either prior disable is asserted. | U216 or U217 stuck low still defeats that leg’s final disable. Shared inputs, logic supply and ground remain common. |
| After a disable edge | U90 and U91 still sense the actual U1.5 and U2.5 nodes. U219–220 remember a rising disable until ARM resets. U221–223 remove both ARMED signals and block re-release. | These taps measure input pins. They cannot verify driver outputs, gate voltage, current or removal of stored energy. |
| Disable never went low | U228 clocks a check on the first J4 clock rise following qualification. U229–231 drop the ARMED window if either sensed disable is still high. | A stopped clock cannot make this observation. A single final DIS forced high can leave its mate enabled until the check. The old watchdog is outside the L simulation. |

The release path never waits for J4.1 or U98 to indicate a successful release. Both indications depend on the downstream disable pins changing first. The new latch circuit operates without a firmware response. It still shares upstream state with the command paths.

## Evidence and counterexamples

- [KiCad and Rust replay](guard.txt) checked 757 power components and 2,554 terminals against the exact K export plus the specified changes. The Mac used KiCad 10.0.4. Controller ERC had 28 warnings and power ERC had [89 warnings](erc.json), all unchanged from K on the same CLI. There were zero errors. The prior Linux 10.0.8 K run reported 91 power warnings. Ten deliberately miswired terminals were rejected.
- The [settled model](guard.rs) evaluates the changed logic from XML, including the four final PWM paths, disable feedback and three additional memory functions. It supplies command receiver levels, prior disables, ARM, the original readiness and health states, both K qualifications and clock events as inputs. It does not reproduce the whole I supervisor, switch waveforms, partial power or analog timing. Sixteen PWM patterns include deliberately invalid combinations as stresses.
- A persistent final high was injected at four stages for 15 masks, including the release sample. All 60 refused. The 2,048 stops combine eight causes, 16 PWM patterns and 16 forced high masks. The eight causes are loss of either request, loss of health, either prior disable, loss of either K qualification, and loss of ARM. The test holds unrelated upstream conditions healthy. Each stop was followed by an explicit fresh restart. Holding four final outputs high with each additional gate output forced in turn exposed U216 and U217 stuck low. The previous version also exposed U212 high and U215 low before the second inhibit path was added.
- In a separate control, falsely healthy observations on both receivers of a lost request hid the loss when the K qualification inputs were also held high. Neither this design nor K resolves a shared RUN fault. Single output forces, multiple forced inputs and settled sequences are different experiments. These counts are not failure rates.
- [The firmware tests](firmware/README.md) replay all 31 pinned owner inputs on disposable copies. Software sees the [eight settled returns](returns.tsv) at ten points and under four readback faults per timing mode. All eight causes converge to the same output levels. This is a boundary replay, not a transient co-simulation. The [log](firmware/results.txt) retains the cases where shutdown stayed invisible to the controller.

## Timing and hardware boundary

TI’s [UCC21550 switching table, p. 10](https://www.ti.com/lit/ds/symlink/ucc21550.pdf#page=10) gives 26/33/45 ns for input propagation and 27/48/80 ns for disable response at the specified test conditions. The [disable description, p. 25](https://www.ti.com/lit/ds/symlink/ucc21550.pdf#page=25) limits this behavior to a powered input side above UVLO. The study uses populated DT networks. Those component values cannot bound total shutdown latency. In particular a simultaneous fault and disable demand do not guarantee a pulse-free response.

The next tests need an independent way to identify an unintended high after sampling, including a clock stop or shared command error. Verify input-to-DIS skew, min pulse widths, rail sequencing, the U66/U67 mismatch window, input loading and transient current paths. Physical evidence must establish the gate and device response and where remaining tank and bus energy goes. Gate inhibition alone cannot interrupt a shorted power device. Isolation, J3 fit, U21 sourcing and production validation remain open.

Pin references include TI [SN74LVC1G74](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf), [1G27](https://www.ti.com/lit/ds/symlink/sn74lvc1g27.pdf), [1G11](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf), [1G08](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf), [1G132](https://www.ti.com/lit/ds/symlink/sn74lvc1g132.pdf) and [1G32](https://www.ti.com/lit/ds/symlink/sn74lvc1g32.pdf).

## Replay

Run from this directory with Bash, unzip, shasum, Python 3, Rust, jq and KiCad CLI 10.0.4. The script also permits K's Linux 10.0.8 warning baseline. Only the Mac ran L in this pass.

```sh
bash check.sh
```

On the owner Mac, add the root to verify the selected board, original RFQ manifests and firmware inputs and run the sanitized firmware tests.

```sh
bash check.sh /Users/bennet/Desktop/temper
```

The standalone package includes the two generated projects, scripts and logs. Full firmware replay requires the pinned owner checkout. No ESP32 image, RFQ archive or order package has changed.
