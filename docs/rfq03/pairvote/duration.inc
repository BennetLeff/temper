* A timer for each clock level. While present the opposite level drains C.
.model bleed SW(Ron=10 Roff=1e12 Vt=1.5 Vh=0.05)
.subckt duration supply clear flag
Rcharge supply age __R__
Ctime age 0 __C__p
Sclear age 0 clear 0 bleed
Sflag supply flag age 0 timing
Rpull flag 0 10k
.ends duration
aLevels [tick_a ~tick_a tick_b ~tick_b] [aclk anclk bclk bnclk] probe
XlowA cc aclk al duration
XhighA cc anclk ah duration
XlowB cc bclk bl duration
XhighB cc bnclk bh duration
aOver [al ah bl bh] [low_a_bad high_a_bad low_b_bad high_b_bad] sense
aLost [low_a_bad high_a_bad low_b_bad high_b_bad] lost gate
aSeen [lost] [stopped] probe
