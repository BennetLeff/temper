* Offline level timers only. Start in steady LOW, with the HIGH timer drained.
Vdd supply 0 3
Rhigh supply h {r}
Rlow supply l {r}
Chigh h 0 {c}
Clow l 0 {c}
Shigh h 0 inv 0 bleed
Slow l 0 clk 0 bleed
Einv inv 0 value={3-v(clk)}
.model bleed SW(Ron=10 Roff=1e12 Vt=1.5 Vh=0.05)
.options reltol=1e-8 abstol=1e-12 vntol=1e-9
