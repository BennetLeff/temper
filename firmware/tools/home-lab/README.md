# Read a C53 snapshot from a Mac

Use the [controller-only checks](../../components/power/COMMISSIONING-S57.md) first. This is for an isolated C53 running the INHIBITED hardware-binding image with the power stage physically disconnected. No integrated or mains testing. The console cannot verify that setup.

## One reusable lead

Ask a technician for a tested TC2050-IDC-NL with TC2050-CLIP and a keyed USB data adapter per controller ORDER section 6. The ribbon socket needs a clear pin 1 mark. The adapter carries J11 contacts 6 (D−), 7 (D+) and 5 or 8 (ground). Leave USB VBUS disconnected. The controller uses its separate J13 supply. Keep flash buttons released during logging. Verify continuity and VBUS isolation with the adapter unplugged. Check the three locating pins and clearance near C91 before retention. Do not force the connector.

## Capture

Close the serial monitor. In the firmware directory on macOS list the ports and build the logger once.

```sh
ls /dev/cu.usbmodem*
rustc --edition=2021 tools/home-lab/status.rs -o /tmp/temper-status
```

Replace the example port with the one belonging to the controller. Use one log per board.

```sh
/tmp/temper-status /dev/cu.usbmodem101 C53-01.log
```

Repeat to append a timestamped observation. For a terminal without this tool, type `diag status` in the existing serial console. Use `diag ui` there for a detailed knob and button reading.

The logger discards pending input, invalidates any unfinished command and sends one status request. It appends only after nine ordered records arrive. A busy console, lost USB connection, missing records or changed log format can prevent collection. Check the serial port and firmware logging level. Do not infer a healthy board from a successful capture.

Read the state, active fault, RUN_EN, expander freshness, sensor readings, blower, face fan and UI records together. Missing sensors may trigger faults on a controller-only fixture. Samples record only observed faults, not events between requests. No reset, activation, calibration or fan command is sent.

## Check the sensor wiring with three resistors

This optional check only uses an isolated R8-VIA controller after the initial inspection in
[the controller checklist](../../components/power/COMMISSIONING-S57.md).
Use the new INHIBITED image. Leave the entire power board physically disconnected.
A fault during this check can be expected. Never clear a fault to get a pass.

Label two 33.0 kΩ and one 100 kΩ resistor, all ±1%. Have them fitted in insulated
two-pin test plugs. Measure each plug unplugged. Use one new log file for a
single controller and port. Keep one 33 kΩ plug on J2 throughout. **Turn the
controller off before each plug change.** After each boot let the readings settle
and capture one snapshot with the command above.

| Step | J1 coil plug | Expected coil fault bit |
|---|---|---|
| 1 | 33 kΩ | 0 |
| 2 | 100 kΩ, equivalent to room temperature | 0 |
| 3 | Empty connector | 1 |
| 4 | 33 kΩ again | 0 |

Read the saved log offline with the same program.

```sh
/tmp/temper-status --check-ntc R8-01.log
```

A 33 kΩ plug should show roughly 50 °C. The limits are
calculated from the R8-VIA resistors, a 3.242–3.367 V rail, 1% plugs and ±50 mV ADC error. They compare the raw expander bits with the decoded rail,
sink and coil fields, require fresh feedback and RUN_EN reported low, and check
that J1 returns to its original range with J2 steady. The input word may be up to
50 ms old and the temperature and voltage lines can come from different frames.
Test only steady inputs. Repeat an inconsistent set after inspection with a new log.

The 100 kΩ plug reads near 25 °C and the empty connector `cold/open`. P13 combines open **and** hot faults.
Its change has meaning here because the plugs are known. A clipped voltage cannot
establish the true temperature. A match covers only this pattern. It cannot identify
a board, verify the actual fitted resistor, check the pins with an instrument, or
approve another fault or a powered test. Remove the plugs with power off.

## Verification

```sh
rustc --edition=2021 --test tools/home-lab/status.rs -o /tmp/temper-status-test
/tmp/temper-status-test
```

The parser has been exercised against synthetic data and the serial exchange against a pseudo-terminal with the device-name restriction adjusted for that test. Verify using the actual isolated controller before relying on the observations.
