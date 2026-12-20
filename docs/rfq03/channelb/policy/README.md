# Stop and restart policy

**Draft event contract for offline review. Keep stage15b and R8-VIA disconnected. Hold testing under power and manufacturing.** Run `bash check.sh`. The [policy](policy.rs) wraps the [unchanged interlock](../../pivot/interlock/model.rs). Every observed stop demands both source contacts open, both driver disables high and WINDOW and PWM low. The model retains the full off-state check before every restart. Charged-bus standby remains outside scope.

| Observed event | Requirement before a new start |
| --- | --- |
| Normal stop or pan lost | Stop request cleared, pan detected, independent current-off evidence and all original off checks, then a fresh two-pole J11 action and PERMIT edge. Pan return alone cannot restart. |
| Protective trip, invalid observation or interlock timeout | Above checks plus a new reset press after valid proof with reset released. Releasing reset and J11 precedes a fresh press. A held reset or power restoration cannot restart. |
| Failed shutdown or missing evidence at a stop deadline | Retained service lockout. No reset path in this model. Loss of the retained record also locks out. |

The [tests](cases.rs) vary actual contact states independently of commands. The opening deadline requires both contacts observed open. The quiet deadline requires independent current-off evidence, DIS high, quiet driver pins and valid waveform evidence. The discharge deadline requires safe bus, tank and three bias observations and no external feed. These are separate externally timed events. A transition in progress before a deadline can keep restart blocked without proving failure.

[Results](results.txt) include a hidden weld control. False observations can permit a PS2 closure request after a reset. The implementation assumes a retained service state, correct event delivery, independent observers and valid thresholds. It cannot establish physical interruption, boot retention, actual waveform detection, safe timing, or that a reset source is independent. No J4.1 indication authorizes a start.
