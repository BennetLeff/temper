# Pan detection in the INHIBITED diagnostic · U398–U400

**The U381 pan input is a test double. A positive result there does not establish a working detection path on U373.** In an independent U373 build the linker discarded both functions that would initialize the detector. The real pulse service also refuses every call. Normal unbound startup fails self-test before any pan request.

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This replay uses disposable firmware copies and simulated inputs. J4 remains disconnected and manufacturing remains on hold. No image was flashed and no power was delivered or measured.

## U398 · Inspect the linked image

ESP-IDF 5.3.6 reproduced all four [U373 hashes](../lastbuild/images.sha256), including the entire ESP32-S3 ELF. The [extracted evidence](target.tsv) records the following observations.

- `state_pan_det_update` calls `detect_pan_presence`. The wrapper reads the static timer handle, initially null. The link map puts the text sections for `pan_detect_set_timer` and `pan_detect_init` in **Discarded input sections**. Neither function appears in the linked symbol table.
- The wrapper retains a call to `pan_detect_run`, which calls `power_service_pan_pulse`. Its entire linked body sets the return register to zero and returns. The [inspection](inspect.sh) checks both the image identities and the call sites.
- The tank frequency logic has a separate `pan_present` field copied to native-21 telemetry. The state handler reads the legacy wrapper for its positive detections. A telemetry value or a pan refusal check cannot demonstrate that the wrapper reports a positive result.

These conclusions apply to the identified INHIBITED image. This study does not qualify any other build, classification algorithm, cookware or hardware response.

## U399 · Compare the state transition with and without the mock

The sanitized [host bridge](bridge.c) uses the [U381 fixture](../handoff/README.md), [U366 UI](../lastread/README.md), actual state handlers, fake peripheral interfaces and the unbound power service. The initial control uses the service's own PWM self-test. All subsequent cases simulate successful startup and leave the old mock at PAN_PRESENT. This makes an accidental return to the mock observable. In each process the simulated Start goes low after tick 320 and the control task runs every ten ticks. One tick is 1 ms.

| Case | First 5% request | PREHEAT | Request withdrawn | Return to IDLE | Detector calls |
|---|---:|---:|---:|---:|---:|
| Unbound startup | None | Never | — | — | 0 |
| Positive mock | 340 | 370 | — | — | 3 |
| Native default | 340 | Never | 5,350 | 7,350 | 501 |
| Dummy timer only | 340 | Never | 5,350 | 7,350 | 501 |
| Dummy timer and capture | 340 | Never | 5,350 | 7,350 | 501 |

The [transcript](results.tsv) uses zero for absent events. The mock case ends on PREHEAT entry. The native cases keep confidence at zero. The handler checks for a duration strictly greater than 5,000 ms, withdrawing at the next control update, then holds its message for 2,000 ms. These are application requests in a simulated successful boot. The service stays unbound, requested watts stay zero and the simulated gate and outputs remain low. The host suite uses its existing state-test configuration and does not run the entire target scheduler or C1 control loop.

## U400 · Isolate the two refusals

The [detector fixture](detector.c) compiles the original detector source with fake SDK types and callbacks. Its default branch returns PAN_ABSENT for a null timer before any pulse request. Providing a dummy timer still leaves capture uninitialized. Each case reaches a warning branch on all 501 calls. With both dummy handles, all 501 calls reach the actual pulse service and receive false. The fixture fails on any attempt to run the pulse delay or listening interval. Separately, classifier inputs of three and seven edges produce a ferrous classification. That positive control exercises only the pure classifier.

Keep startup inhibition and pulse refusal unchanged. The missing end-to-end positive detection is an integration hold. A simulated pan is useful for challenging the downstream state machine, including refusal and cancellation, without claiming physical detection.

## Replay

From the integration checkout run `sh docs/rfq03/panpath/check.sh /Users/bennet/Desktop/temper` for the host cases. With the ESP-IDF 5.3.6 environment active, append `--target` to build one disposable INHIBITED image, check all four hashes and compare the map and ELF findings byte for byte. The default host run checks the archived evidence hashes and replays the five host scenarios. It does not regenerate the target evidence.
