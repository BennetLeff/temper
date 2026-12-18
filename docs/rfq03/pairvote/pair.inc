* Both vetoes store both approvals locally. Keep the old trip inputs.
aMemA one ca NULL trip_a qa NULL mem
aMemAB one cb NULL trip_a qab NULL mem
aMemBA one ca NULL trip_b qba NULL mem
aMemB one cb NULL trip_b qb NULL mem
aDis1 [dis1 trip_a ~qa ~qab] revised1 gate
aDis2 [dis2 trip_a ~qa ~qab] revised2 gate
aMask [req qba qb ~trip_b] masked both
