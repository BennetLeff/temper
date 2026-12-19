# Discrete shutdown sequence

**Offline contract only. Keep stage15b and R8-VIA disconnected. Hold powered tests and manufacturing.** Run `bash check.sh` with Rust and Bash. The [event model](model.rs) and [test cases](interlock.rs) specify the expected behavior of A (driver inhibit) and B (source interruption). The model uses a single ideal state machine to express the requirements. Physical independence is unproven.

| Observation in order | Resulting demand |
| --- | --- |
| PS2 and BR1 contacts proved open, both DIS high, three bias rails, bus and tank below safe limits, no external feed, quiet PWM, PERMIT low and both J11 poles released | Accept a fresh press. A held press after power loss cannot restart. |
| Both J11 poles newly held, in either order | Request PS2 closure only. Keep BR1 open. |
| PS2 closed and all three biases normal with DIS still high | Request BR1 closure. |
| BR1 closed and bus normal with PERMIT still low | Assert the default-low `window` for A. Both source requests stay on. |
| Fresh PERMIT rise with raw PWM and final driver inputs still quiet | Keep the window high and request both DIS low. |
| Both DIS pins observed low, still quiet | Keep the window high and unmask PWM. Require continuous waveform supervision in Run. |

The off-state fast_ok input represents a separate, phase-appropriate preflight check. The HOT5-powered fault and bias reports cannot be required healthy while PS2 is open. The local circuit stays inhibited throughout that interval.

Every observed change calls `observe`. A detected trip drops both closure requests, window and PWM permission and demands DIS high on that event. No sequencer tick is required in this abstraction. A new attempt requires the full off proof and fresh press. Loss of PS1 observer power demands off. Off-state sensing must remain independent of HOT5 and other interrupted supplies. Unknown observations require `valid = false`. Energization and discharge limits, contact travel, partial rail rise, watchdog and timeout detection are external obligations. The model accepts explicit timeout events and supplies no elapsed-time guarantee.

The 88 trip injections apply eight conditions at eleven event positions. Sixty quiet checks cover 15 nonzero masks, two observation points and two startup events. Other cases cover stale commands, loss of either J11 pole, interrupted closures, disable skew, visible welds, residual energy and external feed. The modeled quiet requirement continues until both DIS pins release. A circuit sampling only at PERMIT can miss a late high in that interval.

**Negative controls matter.** Both trip observations falsely healthy allow drive. A weld reported open with a discharged bus permits a PS2 request. A late high hidden from the waveform monitor leaves PWM enabled. Open requests cannot guarantee contact movement or current extinction. Real sensors, independent trip propagation, pulse capture, bias decay, fault timing and the controller handshake remain unverified.
