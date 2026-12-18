* Offline digital prototype. A single analog interface uses ideal thresholds.
* all_good, qualified clock monitor, supply validity, U24.6 request, RUN_EN.
aIn [clk refclk good monitor power req run hi] [c b g m p r en one] sense
.model sense adc_bridge(in_low=1.65 in_high=1.65)
.model ff d_dff(clk_delay=2n reset_delay=2n set_delay=2n rise_delay=1n fall_delay=1n ic=0)
.model both d_and(rise_delay=2n fall_delay=2n)
.model either d_or(rise_delay=2n fall_delay=2n)
.model flip d_xor(rise_delay=2n fall_delay=2n)
.model level dac_bridge(out_low=0 out_high=3.3 out_undef=1.65 t_rise=1n t_fall=1n)
* Raw fault has an asynchronous route independent of the counter clock.
aKill [~g ~m ~p] bad either
.subckt qualify c bad one done clear
aSync0 one c NULL bad release0 NULL ff
aSync1 release0 c NULL bad release1 NULL ff
aClear [bad ~release1] clear either
* Stop at 1024. No generated clocks or combinational decode driving a latch.
aD0 [q0 ~done] d0 flip
aB0 d0 c NULL clear q0 NULL ff
aCarry1 [~done q0] carry1 both
aD1 [q1 carry1] d1 flip
aB1 d1 c NULL clear q1 NULL ff
aCarry2 [~done q0 q1] carry2 both
aD2 [q2 carry2] d2 flip
aB2 d2 c NULL clear q2 NULL ff
aCarry3 [~done q0 q1 q2] carry3 both
aD3 [q3 carry3] d3 flip
aB3 d3 c NULL clear q3 NULL ff
aCarry4 [~done q0 q1 q2 q3] carry4 both
aD4 [q4 carry4] d4 flip
aB4 d4 c NULL clear q4 NULL ff
aCarry5 [~done q0 q1 q2 q3 q4] carry5 both
aD5 [q5 carry5] d5 flip
aB5 d5 c NULL clear q5 NULL ff
aCarry6 [~done q0 q1 q2 q3 q4 q5] carry6 both
aD6 [q6 carry6] d6 flip
aB6 d6 c NULL clear q6 NULL ff
aCarry7 [~done q0 q1 q2 q3 q4 q5 q6] carry7 both
aD7 [q7 carry7] d7 flip
aB7 d7 c NULL clear q7 NULL ff
aCarry8 [~done q0 q1 q2 q3 q4 q5 q6 q7] carry8 both
aD8 [q8 carry8] d8 flip
aB8 d8 c NULL clear q8 NULL ff
aCarry9 [~done q0 q1 q2 q3 q4 q5 q6 q7 q8] carry9 both
aD9 [q9 carry9] d9 flip
aB9 d9 c NULL clear q9 NULL ff
aCarry10 [~done q0 q1 q2 q3 q4 q5 q6 q7 q8 q9] carry10 both
aD10 [done carry10] d10 flip
aB10 d10 c NULL clear done NULL ff
.ends qualify
xa c bad one done clear_a qualify
xb b bad one bdone clear_b qualify
aReady [done bdone] armed both
aCombined [clear_a clear_b] clear either
* Capture eligibility at the incoming edge, never at a later poll.
aBlock [clear en] block either
aEdge armed r NULL block pending NULL ff
* Releasing the request between clocks must erase width history.
aCancel [block ~r] cancel either
aLow1 pending c NULL cancel low1 NULL ff
aLow2 low1 c NULL cancel low2 NULL ff
aLow3 low2 c NULL cancel valid_a NULL ff
abLow1 pending b NULL cancel blow1 NULL ff
abLow2 blow1 b NULL cancel blow2 NULL ff
abLow3 blow2 b NULL cancel valid_b NULL ff
aGrant [valid_a valid_b] grant both
* R8 original and trial latches, with independent U37 RUN_EN gating.
aOld one r NULL ~g orig NULL ff
aNew one grant NULL clear q NULL ff
aPermit [q en] permit both
aOut [armed pending grant q orig permit] [ready seen accepted trial baseline output] level
