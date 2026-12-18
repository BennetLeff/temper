* Additional hypothetical mismatch timer. A trip holds until PERMIT drops.
* Use two monitored RCs with deliberately shared mismatch detection.
.model different d_xor(rise_delay=2n fall_delay=2n)
aCompare [qa qb] mismatch different
aPulse [mismatch] [diff] probe
RA diff slope_a __RA__
CA slope_a 0 __CA__p
RB diff slope_b __RB__
CB slope_b 0 __CB__p
SA cc high_a slope_a 0 timing
SB cc high_b slope_b 0 timing
.model timing SW(Ron=1 Roff=1e12 Vt=__MID__ Vh=__HALF__)
RloadA high_a 0 10k
RloadB high_b 0 10k
aTaps [high_a high_b] [ta tb] sense
aLate [ta tb] late gate
aLock one late NULL ~p expired NULL mem
aFault [expired late] timeout gate
aFlag [timeout] [locked] probe
