# External bench box · stop and restart review

**Design review only.** Keep the two external K1/K2 mechanisms and the existing [J11 and J12 pinout](harness.tsv). This revision adds no harness, programmable safety computer, firmware image or field wiring. The [previous host supervisor](../benchproof/sequencer.md) remains a source of test cases. J11 alone still lacks the evidence needed to run it. The tests below constrain an external inhibit. They cannot establish that a physical box works.

## What the stop must do

- Require independent interruption of coil energy and withdrawal of PWM authority, including on lost progress or control power. Force all five commands inactive at the receiving end. Keep FIELD_RET separate from SELV_GND. Loss of a controller clock, output stuck high or a missing feedback wire must be evaluated at the loads. Do not credit a free-running heartbeat as proof of progress.
- Require deliberate recovery after any stop, dip or reset. Release of an E-stop only permits a reset sequence. Require healthy protective inputs, released controls, quiet commands and a separate new start request. A power cycle must not erase the need for fault review. See the reset principle in [section 1.2.4.3](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A02006L0042-20090807#page=24). This is design guidance, without an applicability or compliance finding.
- Keep independent service isolation and residual-energy checks distinct. The series link interrupts the bridge feed. Auxiliary circuits including PS2 can remain supplied, and stored energy may persist. Field removal also removes mirror excitation. Two absent NC loops do not prove either physical state. Requalify the sensing supply and isolation independently before using mirror evidence.

| Event in the [settled logic tests](trials.txt) | Result and significance |
| --- | --- |
| WINDOW drops while HOLD_A/B stay high, LOCAL_OK and START_OK valid | U58 clears U54. U73/U74 have no WINDOW input. U75/U76 can both retain Q. |
| Coil supply disappears without a recognized START_OK loss | With WINDOW forced low, at least one Q remains asserted in 24 of 32 upstream command words starting from both Q set. These are logical requests. Coil motion is outside the model. |
| Recognized START_OK loss and return, unchanged commands | Clears both Q in 32 of 32 cases. A constant high FIRE gives no new edge in the settled model. |
| FIRE drops then returns to its upstream state after clear is released | At least one request sets in 14 of 32 words, even without requiring WINDOW. The count describes the test inputs only. |
| Independent all-low override | Clears Q and arm in the model. Actual interruption, propagation, faults in the override itself and thresholds are open. |

The [restart model](stop.rs) checks all five starting phases × 32 command words × four reset/request combinations. All 640 loss and frozen-return cases block sequencing. Of 256 four-sample histories starting from inhibit with commands quiet, only controls released → reset pressed → reset released → fresh request admits a cycle. All 124 nonzero command injections during that recovery block the shortest sequence. Cycle permission is only an input to a separate sequencer. The model assumes an ideal independent healthy input, sees settled samples and assigns no safe response time. It cannot detect unobserved dips, metastability, a failed clock or welded contacts. A retained physical lockout and validation under brownout remain open.

## Floating field supply

Screen the [PULS ML15.241](https://products.pulspower.com/en/mwdownloads/download/link/id/1419/) as an external candidate for the field rail only. Sections 6, 7, 14 and 17 describe the adjustable 24 V output, hold-up, altitude and floating output. The 15 W rating loses 1 W per 1,000 m above 2,000 m on the power-derating basis. Use a conservative **12 W screen at 5,000 m** under normal mounting and below 60 °C local air. The higher-altitude range requires OVC II. Verify the installation category, clearance, airflow and the output's isolation after mounting. The [Schneider LC1D18BL](https://iportal.se.com/Contents/docs/SQD-LC1D18BL_DATA%20SHEET.PDF) sheet lists 3,000 m without temperature derating. A 5,000 m supply rating does not qualify the contactors or enclosure at 5,000 m.

**Stored supply energy matters.** At 120 VAC and 24 V, PULS lists typical hold-up of 98 ms at 0.32 A and 47 ms at 0.63 A, with much longer possible at no load. Neither point bounds release at the actual load. Cutting only the supply input gives no immediate field interruption guarantee. Verify downstream loss of coil energy separately, including the internal limiter and D18/D19. The [coil sensitivity study](../field/README.md) distinguishes modeled current decay from physical opening and arc extinction.

The [load calculation](field.rs) checks the FIELD_24 connections in fresh KiCad XML and resistor values in the Atopile inventory. Each 24 V, 2.4 W coil gives a 240 Ω equivalent at 20 °C. Count both mirrors, the field LED, both gate feeds and the voltage divider at once. Apply full rail across each first resistor at its low tolerance limit, including R185 at **71.5 kΩ** per the [later threshold study](../shutdown/README.md). This overstates normal resistor current. It excludes extra equipment, cold and transient effects, faults and wire losses.

| [Illustrative load](field.tsv) | Current | Power | Remaining from 12 W |
| --- | ---: | ---: | ---: |
| 24 V, 240 Ω per coil | 227 mA | 5.45 W | 6.55 W |
| 25.2 V, 192 Ω per coil | 291 mA | 7.34 W | 4.66 W |
| 25.2 V, 144 Ω per coil | 379 mA | 9.54 W | 2.46 W |
| 25.2 V, 96 Ω per coil | 554 mA | 13.95 W | −1.95 W |

The lower resistances are deliberately synthetic stress cases. Obtain actual pickup, temperature and dropout data. The supply's factory setting is 24.5 V at the specified test point. Its adjuster can exceed the board study's 22.8–25.2 V band. Require an independent limit and verification at J12 over startup, faults and load steps. Check secondary protection and fault coordination including supply hiccup behavior. Keep the external protective hardware separately budgeted.

## Before committing hardware

| Review | Evidence still required |
| --- | --- |
| Stop chain | Qualified hardware review of energy interruption, retained restart inhibit, independent PWM block, supply loss and welded or failed outputs. Validate loss of both controller and monitor progress. |
| Contactors, enclosure and harness | Actual rectifier make/break and inrush duty, protection coordination, terminal stack and torque, insulation and guarding, alternate-mate and partial-mate rejection. Validate the two independently powered domains. |
| Measurements after separate safety authorization | Loaded edge rates and false clocks, actual DIS timing, field pickup and opening with suppression, tank decay versus latch behavior, PS2 loading and temperature, SW_A and HV_RET hot spots. A probe pad does not establish a safe reference or instrument rating. |

No external connection, commissioning or powered test is authorized by this document.
