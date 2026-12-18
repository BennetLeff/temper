# R8-VIA continuous-health reset trial · U472–U474

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The reset study concerns the separate RFQ 03 R8-VIA controller PCB `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. **Keep J4 disconnected and power and manufacture on hold.** All signals below are simulated. No board, binding, pulse generator or order was changed.

## U472 · Count continuously healthy time at the receiver

The [pin replay](../protection/controller.txt) verifies that U24.4 drives U20.6, the active-low clear. GPIO17 drives IL_RESET_N and the U24 inverter produces the rising event at U20.1. U20.2 is tied high. Repeating a clear while Q is already low leaves no record. The [earlier host test](../history/README.md) showed two healthy reads could therefore hide an intervening fault.

The [XSPICE candidate](receiver.inc) models a revised receiver upstream of the [U20 latch](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf). It uses two separately clocked channels. Each has asynchronous invalidation, two release stages, and an eleven-bit counter that stops at 1,024. The fault, monitor and power-valid inputs can clear both channels and the trial latch without a clock edge. The nominal R8 comparison tracks only the original all_good clear and inverted request. U37 still requires RUN_EN separately.

For an individual channel whose rising edges are at least 990 ns apart, even discarding the first partial interval and ignoring both release stages leaves 1,023 full spacings, or 1,012.77 µs. Both timers must finish. At least one properly bounded channel is essential. This lower bound assumes initialization and propagation are correct and every fault reaches the asynchronous clear. The timer saturates to avoid wrapping. The trial deliberately refuses a request exactly 1 ms after power recovers.

## U473 · Require a fresh edge, then validate the pulse

A separate register captures the two-channel result on the incoming request edge. A held low cannot become eligible merely because time passes. A fault, loss of coverage or high RUN_EN cancels the pending request. Each channel also needs three rising samples of the pending request while IL_RESET_N stays low. Releasing high asynchronously erases this width history. Both width checks must pass to clock the trial latch. At least two full 990 ns spacings are needed under the model. The specified 1 µs minimum alone is insufficient here. This is a stricter interface proposal.

The [pinned interlock contract](../protection/inputs.sha256) requires 1 ms uninterrupted health, a fresh edge and no automatic retry. The [R8 source record](../history/inputs.sha256) checks the host implementation’s programmed 20 µs delay. The simulation applies the equivalent inverted request at the output of U24. It does not invoke a driver. With clock periods of 990 and 1,000 ns, simulated eligibility occurs at 1,025.65 µs from the origin. A request at 1,100 µs sets Q at 1,102.65 µs. An actual design needs an independent timing budget from the last real fault release to the request. The earlier [host delay](../protection/reset.patch) cannot prove that budget.

## U474 · Fault injection and counterexamples

The [36 simulations](results.tsv) compare the original and proposed Q. All keep the simulated PERMIT output low. The [test](verify.rs) checks extrema across the observation windows and verifies that each accepted Q stays high until the next declared loss.

| Injected history | Candidate result |
|---|---|
| Recovery from the 400–600 µs fault, or a 40 ns interruption ending 60 ns before reset | No grant |
| Ten phases of a 40 ns interruption, 99 ns apart | No grant in all ten |
| Fault during the pulse, including a request held across full recovery | No grant until a separate, valid request |
| 999 ns, 1 µs, or two 950 ns pulses separated by 50 ns | No grant |
| Power or health loss after Q sets, or declared invalidity with a stopped first clock | Q cleared within the 100 ns simulation check window |
| Early request at 950 µs with either clock alone at 900 ns | Both single-channel cases reject |
| Both clocks at 900 ns with invalidity declared | Reject |
| Both clocks at 900 ns with validity falsely asserted | **Early grant. Common-cause control fails the safety requirement.** |

This is a digital feasibility study. The [ngspice 45.2 manual, section 8.4.12](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf) describes the flip-flop primitives. The deck uses assumed 2 ns logic and clock/reset delays, 1 ns output transitions, ideal input thresholds and initialized storage. Power loss is a logic indication with the model still running. An asserted monitor is an external assumption. R8 has no demonstrated pair of independent clocks or monitor for this function. Two clocks from one oscillator would share its failure.

The 40 ns examples give no guaranteed minimum pulse width. A fault missing at U24.4 can remain invisible to both timers. A physical redesign must preserve independent asynchronous shutdown, bound the added clear delay, verify pulse integrity, metastability, recovery and removal timing, and establish coverage during power transitions and silent clock failures. Confirm fresh-request timing and the host’s refusal behavior separately. The test gives no fuse, thermal, driver-disable or mains assurance.

From the integration checkout run `sh docs/rfq03/resetproof/check.sh /Users/bennet/Desktop/temper` with the Mac source worktrees, KiCad 10.0.4, Rust and ngspice with XSPICE. The [runner](check.sh) checks the archived inputs and fresh pin exports, compares the transcript, then rejects eight altered circuits. The mutations bypass the timers, fault input, pulse-width check, either timer vote, RUN_EN veto, power validity or clock monitor.
