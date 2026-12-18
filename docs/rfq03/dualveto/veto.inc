* Offline XSPICE model. Ideal levels, no gate-driver output model.
* P, LS/HA/HB, isolated bus and both CT indications are boundary inputs.
aIn [permit ls ha hb iso pos neg valid_a valid_b go_a go_b request cc] [p l h k b x y va vb ca cb req one] sense
.model sense adc_bridge(in_low=1.5 in_high=1.5)
.model gate d_or(rise_delay=2n fall_delay=2n)
.model both d_and(rise_delay=2n fall_delay=2n)
.model mem d_dff(ic=0 clk_delay=2n reset_delay=2n set_delay=2n rise_delay=1n fall_delay=1n)
.model probe dac_bridge(out_low=0 out_high=3 out_undef=1.5 t_rise=1n t_fall=1n)

* Reference paths. Ideal PERMIT inversion. No controller or harness.
aU25 [l h k] raw gate
aU13 [b x y] bus gate
aRaw [raw] [v25] probe
R126 v25 flt 10k
C143 flt 0 1n
S40 cc v40 flt 0 hyst
.model hyst SW(Ron=1 Roff=1e12 Vt=1.56 Vh=0.36)
Rprobe v40 0 10k
aBad [v40] [bad] sense
aU22 [~p bad] dis1 gate
aU23 [~p bad] dis2 gate

* Hypothetical revision. Distinct authorization edges, continuous guards.
* The first veto uses aggregates. The second sees individual fault flags.
* Both invalidate on either lost guard to prevent mixing two attempts.
aTripA [~p ~va ~vb raw bus bad] trip_a gate
aTripB [~p ~va ~vb l h k b x y bad] trip_b gate
aMemA one ca NULL trip_a qa NULL mem
aMemB one cb NULL trip_b qb NULL mem
aDis1 [dis1 trip_a ~qa] revised1 gate
aDis2 [dis2 trip_a ~qa] revised2 gate
aMask [req qb ~trip_b] masked both
* Sentinel request is one input considered in isolation, never an actual PWM.
aPass1 [~revised1 masked] pass1 both
aPass2 [~revised2 masked] pass2 both
aObserve [dis1 dis2 bus revised1 revised2 masked pass1 pass2 qa qb] [orig1 orig2 j410 veto1 veto2 pwm allow1 allow2 armed_a armed_b] probe
